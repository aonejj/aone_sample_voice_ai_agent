import os
import asyncio
import logging
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from faster_whisper import WhisperModel

logger = logging.getLogger("uvicorn.error")

class sttWhisper:
    def __init__(self, model_size: str = "tiny", cpu_threads: int = 2):
        logger.info(f"Initializing sttWhisper with model: [{model_size}]...")

        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        
        if model_size == "tiny":
            model_path = os.path.join(base_dir, "whisper_model_tiny")
            compute_type = "int8"
        elif model_size == "base":
            model_path = os.path.join(base_dir, "whisper_model_base")
            compute_type = "int8"
        else:
            raise ValueError(f"지원하지 않는 모델 사이즈입니다: {model_size} (tiny, base 중 선택)")        
        
        self.model = WhisperModel(
            model_size_or_path=model_path,
            device="cpu",
            compute_type="int8",
            cpu_threads=cpu_threads
        )
        
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="whisper_worker")
        logger.info("sttWhisper initialization complete. Ready for inference.")

    async def transcribe_async(self, audio_bytes: bytes) -> str:
        if not audio_bytes:
            return ""

        audio_data = np.frombuffer(audio_bytes, dtype=np.float32).copy()

        print(f"STT input — max: {np.max(np.abs(audio_data)):.4f}, mean: {np.mean(np.abs(audio_data)):.4f}")

        loop = asyncio.get_running_loop()
        try:
            text = await loop.run_in_executor(
                self.executor, 
                self._execute_inference, 
                audio_data
            )
            return text
        except Exception as e:
            logger.error(f"Error during Whisper inference executor: {e}")
            return ""

    def _execute_inference(self, audio_data: np.ndarray) -> str:
        segments, info = self.model.transcribe(
            audio_data,
            beam_size=3,
            language="en",
            temperature=0.0,
            vad_filter=False,
            condition_on_previous_text=False,
            without_timestamps=True
        )

        recognized_text = "".join([segment.text for segment in segments]).strip()
        return recognized_text