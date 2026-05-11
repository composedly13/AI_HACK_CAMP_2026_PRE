from backend.schemas.response.csi_response import CsiAlertResponse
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
            "pred_class": fields["pred_class"],
            "is_anomaly": json.dumps(fields["is_anomaly"]),
            "llm_summary": fields["llm_summary"],
            "feature_vector": fields["feature_vector"],
            "detected_at": str(fields["detected_at"]),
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
        raise ValueError("조회할 알림 데이터가 없습니다.")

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