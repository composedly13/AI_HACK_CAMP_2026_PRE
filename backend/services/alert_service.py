from sqlalchemy.orm import Session
from backend.config.redis import redis_client
from backend.entities import Bed
import json

ALERT_STREAM_KEY = "csi_alert_stream"

def save_csi_alert(fields: dict, bed: Bed) -> None:
    redis_client.xadd(
        ALERT_STREAM_KEY,
        {
            "bed_id": bed.bed_id,
            "nickname": bed.nickname,
            "pred_class": fields.get("pred_class"),
            "is_anomaly": str(fields.get("is_anomaly")),
            "llm_summary": fields.get("llm_summary"),
            "feature_vector": fields.get("feature_vector"),
            "detected_at": fields.get("detected_at"),
        },
        maxlen=100,
    )