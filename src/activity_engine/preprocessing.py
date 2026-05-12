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

        # Energy는 원본 CSI 진폭의 절대값 평균으로 계산하며,
        # risk_scoring에서 동일한 energy_scale(기본값 20.0)과 비교됩니다.
        # 따라서 energy는 정규화된 비율이 아니라 실제 진폭 단위로 유지합니다.
        energy = float(np.mean(np.abs(window)))

        # 입력값이 0~1 범위를 초과할 수 있으므로 클립 처리로 안정화
        normalized_window = np.clip(window / 20.0, 0.0, 1.0).astype(np.float32)
        return np.expand_dims(np.expand_dims(normalized_window, axis=0), axis=-1), energy
