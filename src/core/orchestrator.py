import time
import json
from activity_engine import CSIActivityEngine
from summary_engine import generate_summary, SUMMARY_PROMPT
from .risk_scoring import calculate_risk_score

class Orchestrator:
    def __init__(self, tflite_model_path: str, llm_model_path: str, node_id: str = "BED_001"):
        self.activity_engine = CSIActivityEngine(tflite_model_path)
        self.llm_model_path = llm_model_path
        self.default_node_id = node_id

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

        risk_score, is_anomaly = calculate_risk_score(
            activity_result["accuracy"],
            activity_result["energy"],
            label=activity_result.get("label"),
        )

        # cnn_timestamp: Unix 밀리초 (백엔드 스펙 일치)
        payload = {
            "node_id": str(node_id),
            "seq_num": int(seq_num),
            "is_anomaly": bool(is_anomaly),
            "cnn_score": float(round(activity_result["accuracy"], 4)),
            "risk_score": float(round(risk_score, 4)),
            "label": str(activity_result["label"]),
            "energy": float(round(activity_result["energy"], 4)),
            "cnn_timestamp": int(time.time() * 1000),
            "sllm_summary": None,
        }

        if payload["is_anomaly"]:
            prompt = SUMMARY_PROMPT.format(
                is_anomaly=payload["is_anomaly"],
                node_id=payload["node_id"],
                label=payload["label"],
                accuracy=payload["cnn_score"],
                risk_score=payload["risk_score"],
                energy=payload["energy"],
            )
            payload["sllm_summary"] = generate_summary(self.llm_model_path, prompt)

        return payload
