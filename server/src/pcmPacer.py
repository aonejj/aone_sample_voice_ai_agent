import asyncio
from typing import Any
from abc import ABC, abstractmethod
from src.resampler import Resampler

class pcmPacerListener(ABC):
    @abstractmethod
    async def on_ready_pcm(self, chunk: bytes) -> None:
        pass

class pcmPacer:
    def __init__(self, listener: pcmPacerListener):
        self.pcm_listener = listener
        
        self.sample_rate = 48000
        self.channels = 1
        self.bytes_per_sample = 2  # int16
        
        self.interval_sec = 0.040
        self.chunk_size_48khz = int(self.sample_rate * self.channels * self.bytes_per_sample * self.interval_sec)
        
        self.chunk_size_24khz = self.chunk_size_48khz // 2
        
        self._queue = asyncio.Queue()
        self._worker_task: asyncio.Task | None = None
        self._is_running = False

    def start(self):
        if not self._is_running:
            self._is_running = True
            self._worker_task = asyncio.create_task(self._pacing_loop())
            print(f"[PCMPacer] Started. Standard chunk size: {self.chunk_size_48khz} bytes (40ms)")

    def is_empty_queue(self) -> bool:
        return self._queue.empty()

    async def push_pcm(self, pcm_24khz_bytes: bytes):
        if not self._is_running:
            return

        try:
            total_len = len(pcm_24khz_bytes)
            
            for offset in range(0, total_len, self.chunk_size_24khz):
                chunk_24khz = pcm_24khz_bytes[offset:offset + self.chunk_size_24khz]
                chunk_48khz = Resampler.convert_24kHz_int16_to_48kHz_int16(chunk_24khz)
                
                # 변환된 데이터를 큐에 순서대로 적재
                await self._queue.put(chunk_48khz)
                
        except Exception as e:
            print(f"[PCMPacer Error] Streaming Resampling failed: {e}")

    async def _pacing_loop(self):
        try:
            while self._is_running:
                chunk = await self._queue.get()
                
                try:
                    if self.pcm_listener:
                        await self.pcm_listener.on_ready_pcm(chunk)
                except Exception as e:
                    print(f"[PCMPacer] Network pipeline drop: {e}")
                finally:
                    self._queue.task_done()
                
                await asyncio.sleep(self.interval_sec)
                
        except asyncio.CancelledError:
            pass

    async def stop(self):
        self._is_running = False
        if self._worker_task:
            self._worker_task.cancel()
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass
            self._worker_task = None
            
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
                self._queue.task_done()
            except asyncio.QueueEmpty:
                break
        print("[PCMPacer] Pipeline stopped and queue flushed.")