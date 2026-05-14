import time
import json
from collections import deque, Counter
from activity_engine import CSIActivityEngine
from .risk_scoring import calculate_risk_score

SMOOTH_WINDOW = 7     # 최근 N개 예측으로 다수결
FALL_THRESHOLD = 4    # N개 중 몇 개 이상이어야 FALL 확정
FALL_MIN_CONF = 0.70  # 이 신뢰도 미만이면 FALL 무시, 차순위 클래스로 대체


class Orchestrator:
    def __init__(self, tflite_model_path: str, node_id: str = "BED_001"):
        self.activity_engine = CSIActivityEngine(tflite_model_path)
        self.default_node_id = node_id
        self._history: deque = deque(maxlen=SMOOTH_WINDOW)

    def _smooth(self, label: str, accuracy: float) -> tuple[str, float]:
        self._history.append((label, accuracy))
        labels = [l for l, _ in self._history]
        counts = Counter(labels)

        # FALL은 FALL_THRESHOLD개 이상일 때만 확정, 아니면 FALL 제외 다수결
        fall_count = counts.get("FALL", 0)
        if fall_count >= FALL_THRESHOLD:
            smoothed = "FALL"
        else:
            non_fall = {k: v for k, v in counts.items() if k != "FALL"}
            smoothed = max(non_fall, key=non_fall.get) if non_fall else label

        avg_acc = sum(a for l, a in self._history if l == smoothed) / max(
            1, sum(1 for l, _ in self._history if l == smoothed)
        )
        return smoothed, avg_acc

    def run(self, raw_csi_input, node_id: str = None, seq_num: int = 0) -> dict:
        if node_id is None:
            node_id = self.default_node_id

        if isinstance(raw_csi_input, str):
            try:
                raw_csi_input = json.loads(raw_csi_input)
            except json.JSONDecodeError:
                return {"error": "Invalid JSON format"}

        activity_result = self.activity_engine.analyze(raw_csi_input)

        if activity_result is None:
            return None

        label = activity_result["label"]
        accuracy = activity_result["accuracy"]
        probs = activity_result.get("probs", {})

        # FALL 신뢰도가 임계값 미만이면 차순위 비-FALL 클래스로 대체
        if label == "FALL" and accuracy < FALL_MIN_CONF and probs:
            non_fall = {k: v for k, v in probs.items() if k != "FALL"}
            if non_fall:
                label = max(non_fall, key=non_fall.get)
                accuracy = non_fall[label]

        smoothed_label, smoothed_acc = self._smooth(label, accuracy)

        risk_score, is_anomaly = calculate_risk_score(
            smoothed_acc,
            activity_result["energy"],
            label=smoothed_label,
        )

        return {
            "node_id": str(node_id),
            "seq_num": int(seq_num),
            "is_anomaly": bool(is_anomaly),
            "cnn_score": float(round(smoothed_acc, 4)),
            "risk_score": float(round(risk_score, 4)),
            "label": str(smoothed_label),
            "energy": float(round(activity_result["energy"], 4)),
            "cnn_timestamp": int(time.time() * 1000),
        }
