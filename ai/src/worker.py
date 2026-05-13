import os
import json
import time
import threading
import redis
from core.orchestrator import Orchestrator
from llm_worker import run_llm_worker

def main():
    print("[*] AI Worker 초기화 중...")

    redis_host = os.getenv("REDIS_HOST", "localhost")
    redis_port = int(os.getenv("REDIS_PORT", 6379))
    stream_name = os.getenv("CSI_STREAM_NAME", "csi_log_stream")
    result_stream = os.getenv("CSI_RESULT_STREAM", "csi_analysis_stream")

    try:
        r = redis.Redis(host=redis_host, port=redis_port, decode_responses=True)
        r.ping()
        print(f"[+] Redis 연결 성공 ({redis_host}:{redis_port})")
    except Exception as e:
        print(f"[-] Redis 연결 실패: {e}")
        return

    tflite_path = "models/activity_cnn_int8.tflite"
    llm_path = "models/sllm_model.gguf"

    orchestrator = Orchestrator(tflite_model_path=tflite_path)
    print(f"[+] CNN Orchestrator 로드 완료. '{stream_name}' 모니터링 시작.")

    # LLM worker — 별도 스레드로 실행 (CNN 루프 블로킹 없음)
    llm_thread = threading.Thread(
        target=run_llm_worker,
        args=(r, result_stream, llm_path),
        daemon=True,
        name="llm-worker",
    )
    llm_thread.start()

    last_id = "$"
    while True:
        try:
            messages = r.xread({stream_name: last_id}, count=1, block=5000)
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
                    analysis_result = orchestrator.run(raw_csi, node_id=node_id, seq_num=seq_num)

                    if analysis_result is None:
                        continue

                    elapsed = time.time() - start_time
                    print(f"[+] {analysis_result['label']} | risk={analysis_result['risk_score']} | {elapsed:.2f}s")

                    result_payload = {
                        "node_id": analysis_result["node_id"],
                        "seq_num": analysis_result["seq_num"],
                        "label": analysis_result["label"],
                        "cnn_score": analysis_result["cnn_score"],
                        "energy": analysis_result["energy"],
                        "is_anomaly": json.dumps(analysis_result["is_anomaly"]),
                        "cnn_timestamp": analysis_result["cnn_timestamp"],
                        "risk_score": analysis_result["risk_score"],
                    }

                    r.xadd(result_stream, result_payload, maxlen=600, approximate=True)

        except Exception as e:
            print(f"[-] 에러 발생: {e}")
            time.sleep(2)

if __name__ == "__main__":
    main()
