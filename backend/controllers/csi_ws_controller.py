import asyncio
from fastapi import APIRouter, WebSocket

wb_router = APIRouter()

@wb_router.websocket("/ws/test")
async def ws_test(ws: WebSocket):
    await ws.accept()

    while True:
        await ws.send_json({
            "message": "websocket connected"
        })

        await asyncio.sleep(1)