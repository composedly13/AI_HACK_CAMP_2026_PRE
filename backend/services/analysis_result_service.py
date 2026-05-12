import json

from backend.config.redis import redis_client
from backend.config.redis_streams import CSI_ANALYSIS_NAME
from backend.entities import Bed
from backend.entities.analysis_result import AnalysisResult
from backend.exceptions.custom_exception import BedNotFoundByNodeException
from sqlalchemy.orm import Session

def save_analysis_result_db(db: Session, fields: dict) -> AnalysisResult:
    node_id = str(fields["node_id"])

    bed = db.query(Bed).filter(Bed.node_id == node_id).first()
    if bed is None:
        raise BedNotFoundByNodeException(node_id)

    sllm_summary = str(fields.get("sllm_summary", "none"))
    sllm_timestamp = int(fields.get("sllm_timestamp", 0))
    secure_log = json.dumps(
        {
            "node_id": node_id,
            "seq_num": int(fields["seq_num"]),
            "label": str(fields["label"]),
            "cnn_score": float(fields["cnn_score"]),
            "energy": float(fields["energy"]),
            "is_anomaly": bool(fields["is_anomaly"]),
            "cnn_timestamp": int(fields["cnn_timestamp"]),
            "risk_score": float(fields["risk_score"]),
        },
        ensure_ascii=False,
    ).encode("utf-8")
    
    analysis_result = AnalysisResult(
        bed_id=bed.id,
        secure_log = secure_log,
        sllm_summary=sllm_summary,
        sllm_timestamp=sllm_timestamp,
    )

    db.add(analysis_result)
    db.flush()

    return analysis_result

def save_analysis_result_redis(fields: dict) -> None:
    node_id = str(fields["node_id"])
    seq_num = int(fields["seq_num"])
    label = str(fields["label"])
    cnn_score = float(fields["cnn_score"])
    energy = float(fields["energy"])
    is_anomaly = bool(fields["is_anomaly"])
    cnn_timestamp = int(fields["cnn_timestamp"])
    risk_score = float(fields["risk_score"])

    redis_client.xadd(
        CSI_ANALYSIS_NAME,{
            "node_id": node_id,
            "seq_num": seq_num,
            "label": label,
            "cnn_score": cnn_score,
            "energy": energy,
            "is_anomaly": json.dumps(is_anomaly),
            "cnn_timestamp": cnn_timestamp,
            "risk_score": risk_score,
        },
        maxlen=600,
        approximate=True,
    )