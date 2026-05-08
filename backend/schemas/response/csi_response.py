from pydantic import BaseModel

class CsiCreateResponse(BaseModel):
    message: str
    node_id: str
    seq_num: int