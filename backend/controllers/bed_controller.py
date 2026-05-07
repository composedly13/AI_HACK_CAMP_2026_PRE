from fastapi import APIRouter
from backend.schemas.request.bed_request import BedCreateRequest

bed_router = APIRouter()

@bed_router.post("/beds", status_code=201)
def create_bed(request: BedCreateRequest):
    return