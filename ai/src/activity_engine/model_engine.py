import numpy as np
from pathlib import Path

try:
    from tflite_runtime.interpreter import Interpreter as tflite
except ImportError:
    from tensorflow.lite.python.interpreter import Interpreter as tflite

from .preprocessing import CSIPreprocessor

LABELS = ["NORMAL", "MOVE", "FALL"]

# INT8 양자화 시 softmax 최대값이 ~0.576에서 포화되므로 0.45로 설정
# FALL 확신도가 이 값 미만이면 차선 클래스로 강등
FALL_MIN_PROB = 0.45


def _softmax(logits: np.ndarray) -> np.ndarray:
    exps = np.exp(logits - np.max(logits, axis=-1, keepdims=True))
    return exps / np.sum(exps, axis=-1, keepdims=True)


def _dequantize(tensor: np.ndarray, details: dict) -> np.ndarray:
    scale, zero_point = details.get("quantization", (1.0, 0))
    if scale and zero_point is not None:
        return scale * (tensor.astype(np.float32) - zero_point)
    return tensor.astype(np.float32)


class CSIActivityEngine:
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

    def _decode_output(self, raw_output: np.ndarray):
        output_detail = self.output_details[0]
        output = _dequantize(raw_output, output_detail)
        output = np.squeeze(output)

        if np.isscalar(output) or output.size == 1:
            prob = float(output)
            if prob < 0.0 or prob > 1.0:
                prob = 1.0 / (1.0 + np.exp(-prob))
            label = "anomaly" if prob >= 0.5 else "normal"
            return prob, label

        if output.ndim == 1 and output.shape[0] == len(LABELS):
            probabilities = _softmax(output)
            sorted_idx = np.argsort(probabilities)[::-1]
            best_index = int(sorted_idx[0])

            # FALL 확신도 부족 시 차선 클래스로 강등
            if LABELS[best_index] == "FALL" and float(probabilities[best_index]) < FALL_MIN_PROB:
                best_index = int(sorted_idx[1])

            probs = {LABELS[i]: float(probabilities[i]) for i in range(len(LABELS))}
            return float(probabilities[best_index]), LABELS[best_index], probs

        raise ValueError("예상치 못한 모델 출력 형식입니다.")

    def analyze(self, raw_csi_input: list):
        processed = self.preprocessor.process(raw_csi_input)
        if processed is None:
            return None

        window_tensor, energy = processed
        input_tensor = self._prepare_input(window_tensor)
        self.interpreter.set_tensor(self.input_details[0]["index"], input_tensor)
        self.interpreter.invoke()

        raw_output = self.interpreter.get_tensor(self.output_details[0]["index"])
        decoded = self._decode_output(raw_output)

        if len(decoded) == 3:
            accuracy, label, probs = decoded
        else:
            accuracy, label = decoded
            probs = {}

        return {
            "accuracy": float(round(accuracy, 4)),
            "label": label,
            "probs": probs,
            "energy": float(round(energy, 4)),
        }
