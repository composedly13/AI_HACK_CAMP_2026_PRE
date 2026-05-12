import json
import numpy as np

class CSIPreprocessor:
    def __init__(self, window_size=20):
        self.window_size = window_size
        self.buffer = []

    def process(self, raw_csi_input):
        if isinstance(raw_csi_input, str):
            data = json.loads(raw_csi_input)
        else:
            data = list(raw_csi_input)
        if not isinstance(data, list) or len(data) != 64:
            raise ValueError("CSI 입력은 64차원 JSON 배열이어야 합니다.")

        self.buffer.append(np.asarray(data, dtype=np.float32))
        if len(self.buffer) < self.window_size:
            return None

        window = np.stack(self.buffer, axis=0)
        self.buffer.pop(0)

        energy = float(np.mean(np.abs(window)))

        normalized_window = np.clip(window / 20.0, 0.0, 1.0).astype(np.float32)
        return np.expand_dims(np.expand_dims(normalized_window, axis=0), axis=-1), energy
