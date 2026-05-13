import os
import json
import redis
from summary_engine import generate_summary, SUMMARY_PROMPT


def run_llm_worker(redis_client: redis.Redis, result_stream: str, llm_model_path: str) -> None:
    print(f"[LLM] sLLM worker 시작. '{result_stream}' 구독 중...")

    last_id = "$"
    while True:
        try:
            messages = redis_client.xread({result_stream: last_id}, count=1, block=5000)
            if not messages:
                continue

            for _, msg_list in messages:
                for msg_id, fields in msg_list:
                    last_id = msg_id

                    if fields.get("is_anomaly") != "true":
                        continue

                    node_id = fields.get("node_id", "unknown")
                    label = fields.get("label", "UNKNOWN")
                    risk_score = fields.get("risk_score", "0")
                    cnn_score = fields.get("cnn_score", "0")
                    energy = fields.get("energy", "0")

                    print(f"[LLM] 이상 감지 — node={node_id} label={label} risk={risk_score} → LLM 추론 시작")

                    prompt = SUMMARY_PROMPT.format(
                        is_anomaly=True,
                        node_id=node_id,
                        label=label,
                        accuracy=cnn_score,
                        risk_score=risk_score,
                        energy=energy,
                    )

                    try:
                        summary = generate_summary(llm_model_path, prompt)
                        redis_client.xadd(
                            result_stream,
                            {
                                "node_id": node_id,
                                "sllm_summary": summary,
                                "trigger_id": msg_id,
                            },
                        )
                        print(f"[LLM] 요약 완료 → {summary[:60]}...")
                    except FileNotFoundError:
                        print(f"[LLM] 모델 파일 없음: {llm_model_path} — LLM 건너뜀")
                    except Exception as e:
                        print(f"[LLM] 추론 실패: {e}")

        except Exception as e:
            print(f"[LLM] 에러: {e}")
