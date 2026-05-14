from fastapi import WebSocket
from sqlalchemy.orm import Session

from backend.config.redis_async import redis_async_client
from backend.config.redis_streams import CSI_ANALYSIS_NAME
from backend.entities import Bed, AnalysisResult
from backend.schemas.response.csi_ws_response import (
    AlertRiskScoreResponse,
    InitAlertResponse,
    RiskScoreResponse,
)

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

async def stream_alert(
        ws: WebSocket,
        db: Session
) -> None:
    last_id = "$"
    alert_started = False

    while True:
        messages = await redis_async_client.xread(
            streams={CSI_ANALYSIS_NAME: last_id},
            count=1,
            block=3000,
        )

        if not messages:
            continue

        for _, stream_messages in messages:
            for message_id, fields in stream_messages:
                last_id = message_id

                risk_score = float(fields["risk_score"])
                is_anomaly = str(fields["is_anomaly"]).lower() == "true"

                if not alert_started and not is_anomaly:
                    continue

                if not alert_started and is_anomaly:
                    bed = db.query(Bed).filter(
                        Bed.node_id == fields["node_id"]
                    ).first()

                    if bed is None:
                        continue

                    latest_result = (
                        db.query(AnalysisResult)
                        .filter(AnalysisResult.bed_id == bed.id)
                        .order_by(AnalysisResult.id.desc())
                        .first()
                    )

                    await ws.send_json(
                        InitAlertResponse(
                            bed_id=bed.bed_id,
                            nickname=bed.nickname,
                            label=fields["label"],
                            cnn_timestamp=int(fields["cnn_timestamp"]),
                            sllm_summary=(
                                latest_result.sllm_summary
                                if latest_result is not None
                                else "none"
                            ),
                            risk_score=risk_score,
                        ).model_dump()
                    )

                    alert_started = True
                    continue

                await ws.send_json(
                    AlertRiskScoreResponse(
                        risk_score=risk_score,
                    ).model_dump()
                )