import os
import asyncio
import numpy as np
from kokoro_onnx import Kokoro, SAMPLE_RATE  # SAMPLE_RATE = 24000


class ttsKokoro:
    SAMPLE_RATE: int = SAMPLE_RATE  # 24000

    def __init__(
        self,
        model_path: str = "~/kokoroModels/kokoro-v1.0.onnx",
        voices_path: str = "~/kokoroModels/voices-v1.0.bin",
        voice: str = "af_sarah",
        speed: float = 1.0,
        lang: str = "en-us",
    ):
        self.model_path = os.path.expanduser(model_path)
        self.voices_path = os.path.expanduser(voices_path)
        self.voice = voice
        self.speed = speed
        self.lang = lang

        if not os.path.exists(self.model_path):
            raise FileNotFoundError(
                f"[ttsKokoro 에러] ONNX 모델 파일이 없습니다: {self.model_path}\n"
                f"  다운로드: wget https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx"
            )
        if not os.path.exists(self.voices_path):
            raise FileNotFoundError(
                f"[ttsKokoro 에러] 보이스 파일이 없습니다: {self.voices_path}\n"
                f"  다운로드: wget https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"
            )

        print(f"[TTS] Kokoro ONNX 엔진 로드 중... ({self.model_path})")
        self._engine = Kokoro(self.model_path, self.voices_path)
        print(f"[TTS] Kokoro 엔진 로드 완료. voice={self.voice}, lang={self.lang}, sr={self.SAMPLE_RATE}Hz")

    def synthesize_stream(self, text: str) -> bytes:
        if not text.strip():
            return b""

        try:
            samples_f32, _ = self._engine.create(
                text,
                voice=self.voice,
                speed=self.speed,
                lang=self.lang,
            )

            samples_i16 = (
                np.clip(samples_f32, -1.0, 1.0) * 32767.0
            ).astype(np.int16)

            return samples_i16.tobytes()

        except Exception as e:
            print(f"[ttsKokoro 동기 합성 실패] {e}")
            return b""

    async def synthesize_async(self, text: str) -> bytes:
        if not text.strip():
            return b""

        return await asyncio.to_thread(self.synthesize_stream, text)