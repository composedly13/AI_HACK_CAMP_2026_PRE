import redis
import json
import time
import argparse
import os

def collect_data(label, duration, redis_host, stream_name):
    r = redis.Redis(host=redis_host, port=6379, decode_responses=True)
    print(f"[*] '{label}' 상태 데이터 수집 시작 ({duration}초 동안)")
    time.sleep(3)

    collected = []
    start = time.time()
    last_id = '$'

    while time.time() - start < duration:
        messages = r.xread({stream_name: last_id}, count=20, block=1000)
        if messages:
            for stream, msg_list in messages:
                for msg_id, payload in msg_list:
                    last_id = msg_id
                    if "csi_matrix" in payload:
                        collected.append({
                            "label": label,
                            "timestamp": time.time(),
                            "csi_matrix": payload["csi_matrix"]
                        })

    if collected:
        os.makedirs("dataset", exist_ok=True)
        path = f"dataset/csi_{label}_{int(time.time())}.json"
        with open(path, 'w') as f: json.dump(collected, f)
        print(f"[+] {len(collected)}개 샘플 저장 완료: {path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--label", required=True, help="NORMAL, MOVE, FALL 중 하나")
    parser.add_argument("--duration", type=int, default=10)
    parser.add_argument("--redis-host", default=os.getenv("REDIS_HOST", "localhost"))
    parser.add_argument("--stream", default="csi_log_stream")
    args = parser.parse_args()
    collect_data(args.label, args.duration, args.redis_host, args.stream)
