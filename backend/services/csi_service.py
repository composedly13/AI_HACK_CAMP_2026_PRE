import json
import struct
import time

from redis.exceptions import RedisError

from backend.config.redis import redis_client
from backend.exceptions.custom_exception import (
    CsiLogSaveException,
    InvalidCsiPacketHeaderException,
    InvalidCsiPacketSizeException,
)
from backend.schemas.response.csi_response import CsiCreateResponse


PACKET_SIZE = 272
PACKET_FORMAT = "4s4sIi64f"
STREAM_NAME = "csi_stream"


def process_csi_raw_data(body: bytes) -> CsiCreateResponse:
    header_tag, node_id, seq_num, rssi, csi_data = parse_csi_packet(body)

    received_at = int(time.time() * 1000)

    save_csi_log_to_redis(
        node_id=node_id,
        seq_num=seq_num,
        rssi=rssi,
        csi_data=csi_data,
        received_at=received_at,
    )

    return CsiCreateResponse(
        message="CSI 데이터 수신이 완료되었습니다.",
        node_id=node_id,
        seq_num=seq_num,
    )


def parse_csi_packet(body: bytes):
    if len(body) != PACKET_SIZE:
        raise InvalidCsiPacketSizeException()

    header_tag_bytes, node_id_bytes, seq_num, rssi, *csi_data = struct.unpack(
        PACKET_FORMAT,
        body,
    )

    header_tag = header_tag_bytes.decode().strip("\x00")
    node_id = node_id_bytes.decode().strip("\x00")

    if header_tag != "CSI!":
        raise InvalidCsiPacketHeaderException()

    return header_tag, node_id, seq_num, rssi, list(csi_data)


def save_csi_log_to_redis(
    node_id: str,
    seq_num: int,
    rssi: int,
    csi_data: list[float],
    received_at: int,
) -> None:
    try:
        redis_client.xadd(
            STREAM_NAME,
            {
                "node_id": node_id,
                "seq_num": seq_num,
                "rssi": rssi,
                "csi_matrix": json.dumps([csi_data]),
                "clean_csi": json.dumps([]),
                "pred_class": "",
                "pred_prob": 0.0,
                "is_anomaly": 0,
                "llm_summary": "",
                "feature_vector": json.dumps(csi_data),
                "detected_at": received_at,
                "received_at": received_at,
            },
        )
    except RedisError as exc:
        raise CsiLogSaveException() from exc
