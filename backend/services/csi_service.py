from backend.schemas.redis.csi_log import CsiLog
from backend.config.redis import redis_client
import json

def push_csi_log(
    request: CsiLog,
) -> None:

    redis_client.xadd(
        "csi_stream",{
            "node_id": request.node_id,
            "seq_num": request.seq_num,
            "rssi": request.rssi,
            "csi_matrix": json.dumps(request.csi_matrix),
            "clean_csi": json.dumps(request.clean_csi),
            "pred_class": request.pred_class,
            "pred_prob": request.pred_prob,
            "is_anomaly": int(request.is_anomaly),
            "llm_summary": request.llm_summary,
            "feature_vector": json.dumps(request.feature_vector),
            "detected_at": request.detected_at,
            "received_at": request.received_at,
        }
    )
