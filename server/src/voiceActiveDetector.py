import torch
import numpy as np
from silero_vad import load_silero_vad

class VoiceActiveDetector:
    def __init__(self, threshold: float = 0.7):
        self.threshold = threshold
        self.sample_rate = 16000
        
        self.model = load_silero_vad(onnx=False)
        self.model.to('cpu')
        self.model.eval()
        
        
        self.reset_states()

    def reset_states(self):
        if hasattr(self.model, 'reset_states'):
            self.model.reset_states()

    def is_speech(self, audio_frame) -> bool:
        if isinstance(audio_frame, np.ndarray):
            tensor_input = torch.from_numpy(audio_frame.copy() if not audio_frame.flags.writeable else audio_frame)
        elif isinstance(audio_frame, torch.Tensor):
            tensor_input = audio_frame
        else:
            raise TypeError("입력 데이터는 반드시 numpy.ndarray 또는 torch.Tensor 타입이어야 합니다.")

        if tensor_input.ndim == 1:
            tensor_input = tensor_input.unsqueeze(0)

        if tensor_input.shape[1] != 512:
            raise ValueError(f"512 샘플이 필요하지만 {tensor_input.shape[1]} 샘플이 입력되었습니다.")

        with torch.no_grad():
            out = self.model(tensor_input, self.sample_rate)

        return out.item() >= self.threshold