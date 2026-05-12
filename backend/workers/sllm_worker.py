import time

from backend.config.database import SessionLocal
from backend.config.redis import redis_client
from backend.config.redis_streams import CSI_ANALYSIS_NAME
from backend.services.analysis_result_service import save_analysis_result_db


def create_sllm_summary(fields: dict) -> str:
    label = str(fields["label"])
    risk_score = float(fields["risk_score"])
    energy = float(fields["energy"])
    is_anomaly = fields["is_anomaly"]

    return (
        f"현재 상태는 {label}입니다. "
        f"위험 점수는 {risk_score}이고, "
        f"활동량 수치는 {energy}입니다. "
        f"이상 감지 여부는 {is_anomaly}입니다."
    )


def run_sllm_worker() -> None:
    last_id = "$"

    while True:
        stream_data = redis_client.xread(
            streams={CSI_ANALYSIS_NAME: last_id},
            count=1,
            block=1000,
        )

        if not stream_data:
            continue

        for stream_name, messages in stream_data:
            for message_id, fields in messages:
                sllm_summary = create_sllm_summary(fields)
                fields["sllm_summary"] = sllm_summary
                fields["sllm_timestamp"] = int(time.time())

                db = SessionLocal()

                save_analysis_result_db(db, fields)
                db.commit()
                db.close()

                last_id = message_id

                print(
                    f"saved analysis result "
                    f"message_id={message_id}, "
                    f"node_id={fields.get('node_id')}"
                )


if __name__ == "__main__":
    run_sllm_worker()
