from backend.schemas.response.csi_response import CsiAlertResponse
from backend.services.alert_service import send_csi_alert
from fastapi import APIRouter

alert_router = APIRouter()

@alert_router.get(
    "/alerts",
    status_code=200,
    response_model=CsiAlertResponse
)
def send_csi_alert_api():
    return send_csi_alert()