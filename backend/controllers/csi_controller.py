from backend.services.csi_service import process_csi_raw_data
from fastapi import Request
from backend.schemas.response.csi_response import CsiCreateResponse
import struct
from fastapi import APIRouter

csi_router = APIRouter()

@csi_router.post(
    "/csi/raw", 
    status_code=200,
    response_model=CsiCreateResponse,
    )
async def create_csi_raw_api(request: Request):
    body = await request.body()
    response = process_csi_raw_data(body)
    
    return response