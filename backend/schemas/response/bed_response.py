from pydantic import BaseModel

class BedResponse(BaseModel):
    id: int
    bed_id: str
    nickname: str
    age: int
    disease: str
    
    class Config:
        from_attributes = True

class BedsResponse(BaseModel):
    beds: list[BedResponse]