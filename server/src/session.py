import json
import numpy as np
import asyncio
from src.resampler import Resampler
from src.voiceActiveDetector import VoiceActiveDetector
from src.sttWhisper import sttWhisper
from src.llmOllama import llmOllama
from src.ttsKokoro import ttsKokoro
from src.pcmPacer import pcmPacer, pcmPacerListener
from src.auth import save_chat, get_chat_history

class Session(pcmPacerListener):
    def __init__(self, user_id: str, username: str, websocket):
        self.user_id = user_id
        self.username = username
        self.websocket = websocket
        self.vad = VoiceActiveDetector()
        self.rb_buffer = b""
        self.VAD_CHUNK_SIZE_BYTES = 2048

        self.llm_engine = None
        self.stt_engine = None
        self.tts_engine = None
        self.pcm_pacer = pcmPacer(listener = self)

        self.is_user_speaking = False
        self.speech_audio_frames = []

        self.silence_duration_ms = 0
        self.SILENCE_TIMEOUT_MS = 1000  
        

        self.pre_roll_buffer = []
        self.MAX_PRE_ROLL_CHUNKS = 6 
        self.ws_lock = asyncio.Lock()       
      
 #       self.dump_file = open(f"llm_dump.raw", "wb")

    async def initialize_engines(self):
        print("initialize_engines+++")
        await self._send_text("$preparing")
        self.stt_engine = await asyncio.to_thread(sttWhisper, model_size="base", cpu_threads=2)
        self.tts_engine = await asyncio.to_thread(ttsKokoro)    
        self.llm_engine = await asyncio.to_thread(llmOllama)   
        await self._send_text("$prepared")
        print("initialize_engines---")

    async def send_user_speaking(self):
        self.is_user_speaking = True    
        await self._send_text("$user speaking")

    async def on_ready_pcm(self, chunk: bytes) -> None:
        print(f"on_read_pcm chunk size {len(chunk)}")
        async with self.ws_lock:
            await self.websocket.send_bytes(chunk)

    async def on_recv_pcm(self, pcm_data: bytes):

        if not self.is_user_speaking:
            return

        out16float = Resampler.convert_48kHz_int16_to_16KHz_float(pcm_data)

        self.rb_buffer += out16float
        while len(self.rb_buffer) >= self.VAD_CHUNK_SIZE_BYTES:
            chunk_bytes = self.rb_buffer[:self.VAD_CHUNK_SIZE_BYTES]
            self.rb_buffer = self.rb_buffer[self.VAD_CHUNK_SIZE_BYTES:]
            
            audio_np = np.frombuffer(chunk_bytes, dtype=np.float32).copy()
            
            is_speech = self.vad.is_speech(audio_np)

            if is_speech:
                self.silence_duration_ms = 0
                print(f"[User Speech Detected")
                if len(self.speech_audio_frames) == 0 and len(self.pre_roll_buffer) > 0:
                    self.speech_audio_frames.extend(self.pre_roll_buffer)
                    self.pre_roll_buffer.clear()

                self.speech_audio_frames.append(chunk_bytes)
            else:
                if len(self.speech_audio_frames) > 0:
                    self.speech_audio_frames.append(chunk_bytes)
                    self.silence_duration_ms += 32
                    if self.silence_duration_ms >= self.SILENCE_TIMEOUT_MS:
                        await self._trigger_turn_end()
                else :
                    self.pre_roll_buffer.append(chunk_bytes)
                    if len(self.pre_roll_buffer) > self.MAX_PRE_ROLL_CHUNKS:
                        self.pre_roll_buffer.pop(0)

    async def on_recv_text(self, text: str):
        try:
            msg = json.loads(text)
            if msg.get("type") == "get_history":
                history = get_chat_history(int(self.user_id))
                await self._send_text(json.dumps({"type": "history", "data": history}))
                return
            elif msg.get("type") == "set_model":
                # TODO..
                print(f"unsupport")
                return
        except (json.JSONDecodeError, ValueError):
            pass
        print(f"Received text from user {self.user_id}: {text}")

    async def on_disconnect(self):
        # Handle disconnection logic
        print(f"User {self.user_id} disconnected")
        self.vad.reset_states()
 #      self.dump_file.close()

    async def _trigger_turn_end(self):
        print(f"[User  Silence Timeout! Turn ended.")
        self.is_user_speaking = False
        await self._send_text("$ai speaking")
        complete_audio_bytes = b"".join(self.speech_audio_frames)
#       self.dump_file.write(complete_audio_bytes)

        self.speech_audio_frames.clear()
        self.silence_duration_ms = 0
        self.pre_roll_buffer.clear()
        self.vad.reset_states()        
        asyncio.create_task(self._process_stt(complete_audio_bytes))

    async def _process_stt(self, audio_bytes: bytes):
        try:
            if len(audio_bytes) < 16000 * 4 * 0.5:
                raise ValueError("Audio chunk too short")
        
            sample_count = len(audio_bytes) // 4
            print(f"[User Starting Whisper Inference... (Size: {sample_count} samples)")

            text = await self.stt_engine.transcribe_async(audio_bytes) 
            print(f"[User STT Result: {text}  <<<<")

            if not text or not text.strip():
                self.is_user_speaking = True
                await self._send_text("$user speaking")
                return

            save_chat(int(self.user_id), "user", text.strip())
            await self._send_text(f"U:{text}")
            await self._process_llm(text)
            
        except Exception as e:
            print(f"[User Empty text recognized. Reverting to user speaking.")
            self.is_user_speaking = True            
            await self._send_text("$user speaking")

    async def _process_llm(self, whisper_text: str):
        sentence_buffer = ""
        terminators = [".", "?", "!", "\n"]
        self.pcm_pacer.start()
        
        async for token in self.llm_engine.generate_stream(whisper_text):
            sentence_buffer += token
            print(token, end="", flush=True)

            if any(char in token for char in terminators):
                lowest_idx = len(sentence_buffer)
                found = False
                
                for t in terminators:
                    idx = sentence_buffer.find(t)
                    if idx != -1 and idx < lowest_idx:
                        lowest_idx = idx
                        found = True
                
                if found:
                    cut_pos = lowest_idx + 1
                    clean_sentence = sentence_buffer[:cut_pos].strip()
                    
                    if clean_sentence:
                        print(f"\n[Finalized Sentence to TTS Queue]: {clean_sentence}\n")
                        llm_pcm = await self.tts_engine.synthesize_async(clean_sentence)
                        
                        if llm_pcm:
                            print(f"--> [TTS Output Success] llm_pcm size: {len(llm_pcm)} bytes")
                            await self.pcm_pacer.push_pcm(llm_pcm)
#                           self.dump_file.write(llm_pcm)

                            while not self.pcm_pacer.is_empty_queue():
                                await asyncio.sleep(0.020)
                        save_chat(int(self.user_id), "assistant", clean_sentence)
                        await self._send_text(f"A:{clean_sentence}")
                    
                    sentence_buffer = sentence_buffer[cut_pos:]
    
        final_clean_sentence = sentence_buffer.strip()
        if final_clean_sentence:
            print(f"\n[Finalized Residual Sentence to TTS Queue]: {final_clean_sentence}\n")
            llm_pcm = await self.tts_engine.synthesize_async(final_clean_sentence)
            
            if llm_pcm:
                print(f"--> [TTS Output Success (Residual)] llm_pcm size: {len(llm_pcm)} bytes")
                await self.pcm_pacer.push_pcm(llm_pcm)
#               self.dump_file.write(llm_pcm)

            save_chat(int(self.user_id), "assistant", final_clean_sentence)
            await self._send_text(f"A:{final_clean_sentence}")

        while not self.pcm_pacer.is_empty_queue():
                await asyncio.sleep(0.020)

        print(">>>> turn change user speaking again.\n")
        self.is_user_speaking = True        
        await self.websocket.send_text("$user speaking")
        await self.pcm_pacer.stop()

    async def _send_text(self, text:str):
        async with self.ws_lock:
            await self.websocket.send_text(text)
