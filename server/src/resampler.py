import numpy as np
from scipy.signal import resample_poly

class Resampler:
    def __new__(cls):
        raise TypeError("Resampler cannot be instantiated")

    @staticmethod
    def convert_48kHz_int16_to_16KHz_float(inpcm:bytes) -> bytes:
        audio_data = np.frombuffer(inpcm, dtype=np.int16)
        audio_float = audio_data.astype(np.float32) / 32768.0
        resampled = resample_poly(audio_float, up=1, down=3)
        return resampled.tobytes()

    @staticmethod
    def convert_24kHz_int16_to_48kHz_int16(inpcm: bytes) -> bytes:
        audio_data = np.frombuffer(inpcm, dtype=np.int16)
        audio_float = audio_data.astype(np.float32) / 32768.0
        resampled_float = resample_poly(audio_float, up=2, down=1)
        int16_data = np.clip(resampled_float, -1.0, 1.0) * 32767.0
        int16_data = int16_data.astype(np.int16)
        
        return int16_data.tobytes()    

    @staticmethod
    def convert_int16_to_float(inpcm:bytes) -> bytes:
        audio_data = np.frombuffer(inpcm, dtype=np.int16)
        float_data = audio_data.astype(np.float32) / 32768.0

        return float_data.tobytes()

    @staticmethod
    def convert_float_to_int16(inpcm:bytes) -> bytes:
        audio_data = np.frombuffer(inpcm, dtype=np.float32)

        int16_data = np.clip(audio_data, -1.0, 1.0) * 32767.0
        int16_data = int16_data.astype(np.int16)

        return int16_data.tobytes()