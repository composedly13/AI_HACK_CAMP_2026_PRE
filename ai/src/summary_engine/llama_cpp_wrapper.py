from pathlib import Path


def generate_summary(model_path: str, prompt: str) -> str:
    try:
        from llama_cpp import Llama
    except ImportError as exc:
        raise ImportError(
            "llama_cpp 패키지를 찾을 수 없습니다. deployment/install_deps.sh을 실행하거나 llama-cpp-python을 설치하세요."
        ) from exc

    path = Path(model_path)
    if not path.exists():
        raise FileNotFoundError(f"sLLM 모델 파일을 찾을 수 없습니다: {path}")

    llm = Llama(model_path=str(path), n_threads=2, n_ctx=512)
    response = llm.create_completion(prompt=prompt, max_tokens=256, temperature=0.2)
    if "choices" not in response or not response["choices"]:
        return "요약 생성에 실패했습니다."

    return response["choices"][0]["text"].strip()
