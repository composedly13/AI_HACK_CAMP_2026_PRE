from pydantic import BaseModel

class BedCreateRequest(BaseModel):
    bed_id: str
    node_id: str
    nickname: str
    age: int
    disease: str