"""
EXAONE sLLM 모델 재양자화 스크립트
Q4_K_M (현재 1.57GB) → Q3_K_M / Q2_K

사용법:
  python requantize.py --target q3    # Q3_K_M (~1.1GB, 권장)
  python requantize.py --target q2    # Q2_K   (~0.8GB, 최경량)
"""

import argparse
import ctypes
import os
import time
import llama_cpp.llama_cpp as lib

SRC = os.path.join(os.path.dirname(__file__), "..", "models", "sllm_model.gguf")

TARGETS = {
    "q3": (lib.LLAMA_FTYPE_MOSTLY_Q3_K_M, "Q3_K_M", "sllm_model_q3km.gguf"),
    "q2": (lib.LLAMA_FTYPE_MOSTLY_Q2_K,   "Q2_K",   "sllm_model_q2k.gguf"),
}

def quantize(target: str):
    ftype, name, out_filename = TARGETS[target]
    dst = os.path.join(os.path.dirname(SRC), out_filename)

    src_mb = os.path.getsize(SRC) / 1024 / 1024
    print(f"입력:  {os.path.basename(SRC)} ({src_mb:.0f} MB)")
    print(f"출력:  {out_filename}  ({name})")
    print("양자화 시작... (수 분 소요)")

    params = lib.llama_model_quantize_default_params()
    params.ftype = ftype
    params.nthread = 0       # 0 = 자동(코어 수)
    params.allow_requantize = True

    t0 = time.time()
    ret = lib.llama_model_quantize(
        SRC.encode(),
        dst.encode(),
        ctypes.byref(params),
    )
    elapsed = time.time() - t0

    if ret != 0:
        print(f"실패 (코드 {ret})")
        return

    dst_mb = os.path.getsize(dst) / 1024 / 1024
    reduction = (1 - dst_mb / src_mb) * 100
    print(f"\n완료 ({elapsed:.0f}초)")
    print(f"  {src_mb:.0f} MB → {dst_mb:.0f} MB  ({reduction:.0f}% 감소)")
    print(f"  저장 위치: {dst}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--target", choices=["q3", "q2"], default="q3",
                        help="q3=Q3_K_M (권장), q2=Q2_K (최경량)")
    args = parser.parse_args()
    quantize(args.target)
