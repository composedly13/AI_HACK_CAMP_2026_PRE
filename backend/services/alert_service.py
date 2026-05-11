import json

from backend.entities import Bed
from backend.exceptions.custom_exception import AlertNotFoundException
from backend.config.redis import redis_client
from backend.schemas.response.csi_response import CsiAlertResponse

ALERT_STREAM_KEY = "csi_alert_stream"


def _normalize_feature_vector(feature_vector: object) -> list[float]:
    if feature_vector is None:
        return []

    if isinstance(feature_vector, str):
        return json.loads(feature_vector)

    return feature_vector


def save_csi_alert(fields: dict, bed: Bed) -> None:
    feature_vector = _normalize_feature_vector(fields.get("feature_vector"))

    redis_client.xadd(
        ALERT_STREAM_KEY,
        {
            "bed_id": bed.bed_id,
            "nickname": bed.nickname,
            "pred_class": fields.get("pred_class", "Normal"),
            "is_anomaly": json.dumps(bool(fields.get("is_anomaly", False))),
            "llm_summary": fields.get("llm_summary", "이상 징후가 감지되었습니다."),
            "feature_vector": json.dumps(feature_vector),
            "detected_at": str(fields.get("detected_at", fields.get("received_at", 0))),
        },
        maxlen=100,
    )

def send_csi_alert() -> CsiAlertResponse:
    stream_data = redis_client.xrevrange(
        ALERT_STREAM_KEY,
        max="+",
        min="-",
        count=1,
    )

    if not stream_data:
        raise AlertNotFoundException()

    message_id, fields = stream_data[0]

    response = CsiAlertResponse(
        bed_id=fields["bed_id"],
        nickname=fields["nickname"],
        pred_class=fields["pred_class"],
        is_anomaly=json.loads(fields["is_anomaly"]),
        llm_summary=fields["llm_summary"],
        feature_vector=json.loads(fields["feature_vector"]),
        detected_at=int(fields["detected_at"]),
    )

    redis_client.xdel(ALERT_STREAM_KEY, message_id)

    return response
