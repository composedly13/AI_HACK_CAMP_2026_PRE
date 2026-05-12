import json
import time

from backend.config.redis import redis_client
from backend.config.redis_streams import CSI_STREAM_NAME
from backend.services.analysis_result_service import save_analysis_result_redis


def analyze_csi_with_cnn(csi_matrix: list[float]) -> dict:
    """
    TODO: 실제 CNN 모델 연결 전 임시 함수
    """
    return {
        "label": "NORMAL",
        "cnn_score": 0.0,
        "energy": 0.0,
        "is_anomaly": False,
        "cnn_timestamp": int(time.time() * 1000),
        "risk_score": 0.0,
    }


def run_cnn_worker() -> None:
    last_id = "0-0"

    while True:
        stream_data = redis_client.xread(
            {
                CSI_STREAM_NAME: last_id,
            },
            count=1,
            block=1000,
        )

        if not stream_data:
            continue

        _, messages = stream_data[0]

        for message_id, fields in messages:
            node_id = str(fields["node_id"])
            seq_num = int(fields["seq_num"])

            csi_matrix = json.loads(fields["csi_matrix"])

            cnn_result = analyze_csi_with_cnn(csi_matrix)

            analysis_fields = {
                "node_id": node_id,
                "seq_num": seq_num,
                **cnn_result,
            }

            save_analysis_result_redis(analysis_fields)

            print(
                f"[CNN WORKER] node={node_id} seq={seq_num} processed"
            )

            last_id = message_id


if __name__ == "__main__":
    run_cnn_worker()