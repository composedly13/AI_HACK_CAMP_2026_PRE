import os
import json
import time
import sys
import redis

sys.path.insert(0, os.path.dirname(__file__))
from inference import CSIActivityEngine
from utils.weight_logic import calculate_risk_score

REDIS_HOST    = os.getenv("REDIS_HOST", "redis")
REDIS_PORT    = int(os.getenv("REDIS_PORT", 6379))
INPUT_STREAM  = os.getenv("CSI_STREAM_NAME", "csi_log_stream")
OUTPUT_STREAM = os.getenv("CSI_RESULT_STREAM", "csi_analysis_stream")
TFLITE_PATH   = os.getenv("TFLITE_PATH", "models/activity_cnn_int8.tflite")


def run_worker():
    print("[*] AI Worker 초기화 중...", flush=True)

    r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
    try:
        r.ping()
        print(f"[+] Redis 연결 성공 ({REDIS_HOST}:{REDIS_PORT})", flush=True)
    except Exception as e:
        print(f"[-] Redis 연결 실패: {e}", flush=True)
        return

    engine = CSIActivityEngine(TFLITE_PATH)
    print(f"[+] CNN 엔진 로드 완료. '{INPUT_STREAM}' 모니터링 시작.", flush=True)

    last_id = "$"
    while True:
        try:
            messages = r.xread({INPUT_STREAM: last_id}, count=1, block=5000)
            if not messages:
                continue

            for stream, msg_list in messages:
                for msg_id, payload in msg_list:
                    last_id = msg_id
                    if "csi_matrix" not in payload:
                        continue

                    node_id = payload.get("node_id", "unknown")
                    seq_num = int(payload.get("seq_num", 0))
                    raw_csi = payload["csi_matrix"]

                    start_time = time.time()
                    activity = engine.analyze(json.loads(raw_csi) if isinstance(raw_csi, str) else raw_csi)

                    if activity is None:
                        continue

                    risk_score, is_anomaly = calculate_risk_score(
                        activity["accuracy"], activity["energy"], label=activity["label"]
                    )
                    elapsed = time.time() - start_time
                    print(f"[+] {activity['label']} | risk={round(risk_score,2)} | {elapsed:.2f}s", flush=True)

                    r.xadd(OUTPUT_STREAM, {
                        "node_id":       node_id,
                        "seq_num":       seq_num,
                        "label":         activity["label"],
                        "cnn_score":     activity["accuracy"],
                        "energy":        activity["energy"],
                        "is_anomaly":    json.dumps(is_anomaly),
                        "cnn_timestamp": int(time.time() * 1000),
                        "risk_score":    round(risk_score, 4),
                    }, maxlen=600, approximate=True)

        except Exception as e:
            print(f"[-] 에러: {e}", flush=True)
            time.sleep(2)


if __name__ == "__main__":
    run_worker()
