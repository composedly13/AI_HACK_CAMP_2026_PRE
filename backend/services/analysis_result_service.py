from backend.services.alert_service import save_csi_alert
from backend.entities import Bed
from backend.entities.analysis_result import AnalysisResult
from backend.exceptions.custom_exception import BedNotFoundByNodeException
from sqlalchemy.orm import Session
import json

def save_analysis_result(db: Session, fields: dict) -> AnalysisResult:
    node_id = fields["node_id"]

    bed = db.query(Bed).filter(Bed.node_id == node_id).first()
    if bed is None:
        raise BedNotFoundByNodeException(node_id)

    pred_class = fields.get("pred_class") or "Normal"
    pred_prob = float(fields.get("pred_prob", 0.92))
    is_anomaly = str(fields.get("is_anomaly", "0")) == "1"

    risk_level = convert_to_analysis_level(
        pred_class = pred_class,
        pred_prob = pred_prob,
        is_anomaly = is_anomaly,
    )

    if risk_level == "DANGER":
        save_csi_alert(fields=fields, bed=bed)

    raw_output = json.dumps(
        {
            "node_id": node_id,
            "seq_num": int(fields["seq_num"]),
            "pred_class": pred_class,
            "pred_prob": pred_prob,
            "is_anomaly": is_anomaly,
            "llm_summary": fields.get("llm_summary", "임시 분석 결과입니다."),
            "feature_vector": json.loads(fields.get("feature_vector", "[]")),
        },
        ensure_ascii=False,
    )
    
    analysis_result = AnalysisResult(
        bed_id=bed.id,
        raw_output=raw_output,
        risk_level=risk_level,
        secure_log=raw_output.encode("utf-8"),  # MVP용 임시 암호화 로그
    )

    db.add(analysis_result)
    db.flush()

    return analysis_result
    
def convert_to_analysis_level(
    pred_class: str,
    pred_prob: float,
    is_anomaly: bool,
) -> str:
    if is_anomaly or pred_class == "Fall":
        return "DANGER"

    if pred_prob < 0.7:
        return "CAUTION"

    return "NORMAL"
