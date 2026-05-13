import sys
import io
from pathlib import Path

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

_llm_instance = None
_llm_model_path = None


def _get_llm(model_path: str):
    global _llm_instance, _llm_model_path
    try:
        from llama_cpp import Llama
    except ImportError as exc:
        raise ImportError(
            "llama_cpp 패키지를 찾을 수 없습니다. pip install llama-cpp-python 을 실행하세요."
        ) from exc

    if _llm_instance is None or _llm_model_path != model_path:
        path = Path(model_path)
        if not path.exists():
            raise FileNotFoundError(f"sLLM 모델 파일을 찾을 수 없습니다: {path}")
        _llm_instance = Llama(
            model_path=str(path),
            n_threads=4,
            n_ctx=1024,
            verbose=False,
        )
        _llm_model_path = model_path

    return _llm_instance


def generate_summary(model_path: str, prompt: str) -> str:
    llm = _get_llm(model_path)
    response = llm.create_chat_completion(
        messages=[
            {
                "role": "system",
                "content": (
                    "당신은 병원 환자 모니터링 시스템의 AI 분석 보조입니다. "
                    "CSI 센서 데이터를 기반으로 환자 상태를 한국어로 간결하게 요약합니다."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        max_tokens=200,
        temperature=0.2,
    )
    try:
        return response["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError):
        return "요약 생성에 실패했습니다."
