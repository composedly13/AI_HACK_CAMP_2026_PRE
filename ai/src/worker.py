import os
import json
import time
import redis
from core.orchestrator import Orchestrator

def main():
    print("[*] AI Worker 초기화 중...")

    redis_host = os.getenv("REDIS_HOST", "localhost")
    redis_port = int(os.getenv("REDIS_PORT", 6379))
    # 백엔드 redis_streams.py 기준: csi_log_stream / csi_analysis_stream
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

    orchestrator = Orchestrator(tflite_model_path=tflite_path, llm_model_path=llm_path)
    print(f"[+] AI Orchestrator 로드 완료. '{stream_name}' 모니터링 시작.")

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
                    # csi_matrix는 JSON 문자열 그대로 전달 (preprocessing에서 파싱)
                    raw_csi = payload["csi_matrix"]

                    print(f"\n[>] 분석 시작 (ID: {msg_id}, node: {node_id}, seq: {seq_num})")
                    start_time = time.time()

                    analysis_result = orchestrator.run(raw_csi, node_id=node_id, seq_num=seq_num)

                    if analysis_result is None:
                        continue

                    elapsed = time.time() - start_time
                    print(f"[+] 분석 완료 ({elapsed:.2f}초): {analysis_result['label']}")

                    # 백엔드 save_analysis_result_redis 스펙에 맞춘 flat dict
                    result_payload = {
                        "node_id": analysis_result["node_id"],
                        "seq_num": analysis_result["seq_num"],
                        "label": analysis_result["label"],
                        "cnn_score": analysis_result["cnn_score"],
                        "energy": analysis_result["energy"],
                        # Redis는 문자열만 저장 → bool을 JSON 직렬화
                        "is_anomaly": json.dumps(analysis_result["is_anomaly"]),
                        "cnn_timestamp": analysis_result["cnn_timestamp"],
                        "risk_score": analysis_result["risk_score"],
                    }

                    # sllm_summary가 있을 때만 포함 (백엔드 sllm_worker가 fields.get으로 읽음)
                    if analysis_result.get("sllm_summary"):
                        result_payload["sllm_summary"] = analysis_result["sllm_summary"]

                    r.xadd(result_stream, result_payload, maxlen=600, approximate=True)

        except Exception as e:
            print(f"[-] 에러 발생: {e}")
            time.sleep(2)

if __name__ == "__main__":
    main()
