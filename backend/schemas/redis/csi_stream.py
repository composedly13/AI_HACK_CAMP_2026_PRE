from typing import Optional
from pydantic import BaseModel

class CsiLogStream(BaseModel):
    node_id: str
    seq_num: int
    rssi: int
    csi_matrix: list[float]
    detected_at: int
    received_at: int

class CsiAnalysisStream(BaseModel):
    node_id: str
    seq_num: int
    clean_csi: list[float]
    pred_class: str
    pred_prob: float
    is_anomaly: bool
    llm_summary: str
    feature_vector: list[float] 

class CsiAlertStream(BaseModel):
    bed_id: str
    nickname: str
    pred_class: str
    is_anomaly: bool
    llm_summary: str
    feature_vector: list[float]
    detected_at: int
    