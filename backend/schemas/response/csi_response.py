from pydantic import BaseModel

class CsiRawResponse(BaseModel):
    message: str
    node_id: str
    seq_num: int

class CsiAlertResponse(BaseModel):
    bed_id: str
    nickname: str
    pred_class: str
    is_anomaly: bool
    llm_summary: str
    feature_vector: list[float]
    detected_at: int