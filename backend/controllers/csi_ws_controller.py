import asyncio
from fastapi import APIRouter, WebSocket, Depends, WebSocketDisconnect
from sqlalchemy.orm import Session

from backend.config.database import get_db
from backend.services.csi_ws_service import stream_risk_score, stream_alert

wb_router = APIRouter()

@wb_router.websocket("/ws/test")
async def ws_test(ws: WebSocket):
    await ws.accept()

    while True:
        await ws.send_json({
            "message": "websocket connected"
        })

        await asyncio.sleep(1)

@wb_router.websocket("/ws/csi/{node_id}")
async def ws_csi_risk_score_api(
        ws: WebSocket,
        node_id: str,
):
    await ws.accept()

    try:
        await stream_risk_score(ws, node_id)
    except WebSocketDisconnect:
        print(f"websocket disconnected: node_id={node_id}")

@wb_router.websocket("/ws/alert")
async def ws_alert_api(
        ws: WebSocket,
        db: Session = Depends(get_db),
):
    await ws.accept()

    try:
        await stream_alert(ws, db)
    except WebSocketDisconnect:
        print(f"websocket disconnected: /ws/alert")