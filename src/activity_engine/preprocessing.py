import json
import numpy as np

NORM_SCALE   = 20.0
DOPPLER_SCALE = 5.0   # 프레임 간 차분 정규화 기준값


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

        window = np.stack(self.buffer, axis=0)   # (20, 64)
        self.buffer.pop(0)

        energy = float(np.mean(np.abs(window)))

        # ── 채널 1: 진폭 (amplitude) ──────────────────────────────────────
        amp = np.clip(window / NORM_SCALE, 0.0, 1.0)          # (20, 64)

        # ── 채널 2: Doppler (시간축 차분 = 움직임 속도) ─────────────────────
        diff = np.diff(window, axis=0)                         # (19, 64)
        diff = np.vstack([np.zeros((1, 64), dtype=np.float32), diff])  # (20, 64)
        doppler = np.clip(diff / DOPPLER_SCALE, -1.0, 1.0)    # (20, 64)

        # ── 두 채널 합성: (20, 64, 2) ─────────────────────────────────────
        tensor = np.stack([amp, doppler], axis=-1).astype(np.float32)

        return np.expand_dims(tensor, axis=0), energy          # (1, 20, 64, 2)
