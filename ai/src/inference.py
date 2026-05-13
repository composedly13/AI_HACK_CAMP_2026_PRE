import numpy as np
from pathlib import Path

try:
    from tflite_runtime.interpreter import Interpreter as tflite
except ImportError:
    from tensorflow.lite.python.interpreter import Interpreter as tflite

from utils.preprocessing import CSIPreprocessor


def _softmax(logits: np.ndarray) -> np.ndarray:
    exps = np.exp(logits - np.max(logits, axis=-1, keepdims=True))
    return exps / np.sum(exps, axis=-1, keepdims=True)


def _dequantize(tensor: np.ndarray, details: dict) -> np.ndarray:
    scale, zero_point = details.get("quantization", (1.0, 0))
    if scale and zero_point is not None:
        return scale * (tensor.astype(np.float32) - zero_point)
    return tensor.astype(np.float32)


class CSIActivityEngine:
    LABELS = ["NORMAL", "MOVE", "FALL"]

    def __init__(self, model_path: str, window_size: int = 20):
        self.model_path = Path(model_path)
        if not self.model_path.exists():
            raise FileNotFoundError(f"모델 파일을 찾을 수 없습니다: {self.model_path}")

        self.preprocessor = CSIPreprocessor(window_size=window_size)
        self.interpreter = tflite(model_path=str(self.model_path))
        self.interpreter.allocate_tensors()
        self.input_details = self.interpreter.get_input_details()
        self.output_details = self.interpreter.get_output_details()

    def _prepare_input(self, window_tensor: np.ndarray) -> np.ndarray:
        input_detail = self.input_details[0]
        if input_detail["dtype"] == np.int8:
            scale, zero_point = input_detail.get("quantization", (1.0, 0))
            return np.round(window_tensor.astype(np.float32) / scale + zero_point).astype(np.int8)
        return window_tensor.astype(np.float32)

    def analyze(self, raw_csi_input: list):
        processed = self.preprocessor.process(raw_csi_input)
        if processed is None:
            return None

        window_tensor, energy = processed
        input_tensor = self._prepare_input(window_tensor)
        self.interpreter.set_tensor(self.input_details[0]["index"], input_tensor)
        self.interpreter.invoke()

        raw_output = self.interpreter.get_tensor(self.output_details[0]["index"])
        output = _dequantize(raw_output, self.output_details[0])
        output = np.squeeze(output)

        probabilities = _softmax(output)
        best_index = int(np.argmax(probabilities))

        return {
            "accuracy": float(round(float(probabilities[best_index]), 4)),
            "label": self.LABELS[best_index],
            "energy": float(round(energy, 4)),
        }
