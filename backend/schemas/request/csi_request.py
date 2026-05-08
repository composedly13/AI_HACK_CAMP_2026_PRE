from typing import Optional
from pydantic import BaseModel

class CsiLog(BaseModel):
    node_id: str
    seq_num: int
    rssi: int
    csi_matrix: list[list[float]]
    clean_csi: Optional[list[float]] = None
    pred_class: Optional[str] = None
    pred_prob: float
    is_anomaly: bool
    llm_summary: Optional[str] = None
    feature_vector: list[float] 
    detected_at: int
    received_at: int