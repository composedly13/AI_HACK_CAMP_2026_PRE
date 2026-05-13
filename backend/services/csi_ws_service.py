from fastapi import WebSocket

from backend.config.redis_async import redis_async_client
from backend.config.redis_streams import CSI_ANALYSIS_NAME
from backend.schemas.response.csi_ws_response import RiskScoreResponse


async def stream_risk_score(
        ws: WebSocket,
        node_id: str,
) -> None:
    last_id="$"

    while True:
        messages = await redis_async_client.xread(
            streams={
                CSI_ANALYSIS_NAME: last_id
            },
            count=1,
            block=3000
        )

        if not messages:
            continue
        for _, stream_messages in messages:
            for message_id, fields in stream_messages:
                last_id = message_id

                stream_node_id = fields["node_id"]

                if stream_node_id != node_id:
                    continue
                response = RiskScoreResponse(
                    node_id=stream_node_id,
                    risk_score=float(fields["risk_score"])
                )
                await ws.send_json(response.model_dump())

# async def stream_alert(ws: WebSocket,) -> None:
#
