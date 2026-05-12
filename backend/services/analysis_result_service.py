import json

from backend.entities import Bed
from backend.entities.analysis_result import AnalysisResult
from backend.exceptions.custom_exception import BedNotFoundByNodeException
from backend.utils import compress_float64_sequence
from sqlalchemy.orm import Session

def save_analysis_result(db: Session, fields: dict) -> AnalysisResult:
    node_id = fields["node_id"]

    bed = db.query(Bed).filter(Bed.node_id == node_id).first()
    if bed is None:
        raise BedNotFoundByNodeException(node_id)

    sllm_summary = str(fields.get("sllm_summary", "none"))
    sllm_timestamp = int(fields.get("sllm_timestamp", "0")) == "1"
    secure_log = json.dumps(
        {
            "node_id": node_id,
            "seq_num": int(fields["seq_num"]),
            "label": str(fields["label"]),
            "cnn_score": float(fields["cnn_score"]),
            "energy": float(fields["energy"]),
            "is_anomaly": fields["is_anomaly"],
            "cnn_timestamp": int(fields["cnn_timestamp"]),
            "risk_score": float(fields["risk_score"]),
        },
        ensure_ascii=False,
    )
    
    analysis_result = AnalysisResult(
        bed_id=bed.id,
        secure_log = secure_log,
        sllm_summary=sllm_summary,
        sllm_timestamp=sllm_timestamp,
    )

    db.add(analysis_result)
    db.flush()

    return analysis_result
