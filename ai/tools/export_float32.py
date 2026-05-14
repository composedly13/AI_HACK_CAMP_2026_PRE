"""
학습된 Keras 모델을 float32 TFLite로 변환합니다.
INT8 대비 추론 속도와 신뢰도 분포를 비교하는 데 사용합니다.
"""
import os, sys, time
import numpy as np

KERAS_PATH   = os.path.join(os.path.dirname(__file__), "..", "models", "activity_cnn.keras")
INT8_PATH    = os.path.join(os.path.dirname(__file__), "..", "models", "activity_cnn_int8.tflite")
FLOAT32_PATH = os.path.join(os.path.dirname(__file__), "..", "models", "activity_cnn_f32.tflite")
N_BENCH      = 200   # 벤치마크 반복 횟수

def export_float32():
    import tensorflow as tf
    print(f"[1/2] Keras 모델 로드: {KERAS_PATH}")
    model = tf.keras.models.load_model(KERAS_PATH)

    converter = tf.lite.TFLiteConverter.from_keras_model(model)
    # 최적화 없음 → float32 그대로 유지
    tflite_model = converter.convert()
    with open(FLOAT32_PATH, "wb") as f:
        f.write(tflite_model)
    print(f"[+] float32 TFLite 저장 → {FLOAT32_PATH}  ({len(tflite_model)/1024:.1f} KB)")


def benchmark(tflite_path: str, label: str):
    try:
        from tflite_runtime.interpreter import Interpreter
    except ImportError:
        from tensorflow.lite.python.interpreter import Interpreter

    interp = Interpreter(model_path=tflite_path)
    interp.allocate_tensors()
    inp  = interp.get_input_details()[0]
    out  = interp.get_output_details()[0]

    # 더미 입력 (정상수면 에너지 수준)
    dummy = np.random.rand(1, 20, 64, 2).astype(np.float32) * 0.5

    if inp["dtype"] == np.int8:
        scale, zp = inp.get("quantization", (1.0, 0))
        dummy_in = (dummy / scale + zp).astype(np.int8)
    else:
        dummy_in = dummy

    # 워밍업
    for _ in range(5):
        interp.set_tensor(inp["index"], dummy_in)
        interp.invoke()

    # 벤치마크
    t0 = time.perf_counter()
    for _ in range(N_BENCH):
        interp.set_tensor(inp["index"], dummy_in)
        interp.invoke()
    elapsed = (time.perf_counter() - t0) * 1000 / N_BENCH

    # 신뢰도 분포 확인 (100개 무작위 입력)
    scores = []
    for _ in range(100):
        x = np.random.rand(1, 20, 64, 2).astype(np.float32)
        if inp["dtype"] == np.int8:
            x_in = (x / scale + zp).astype(np.int8)
        else:
            x_in = x
        interp.set_tensor(inp["index"], x_in)
        interp.invoke()
        raw = interp.get_tensor(out["index"])
        if out["dtype"] == np.int8:
            s, z = out.get("quantization", (1.0, 0))
            raw = s * (raw.astype(np.float32) - z)
        probs = raw.squeeze()
        # softmax (INT8는 이미 적용됨, float32는 logit일 수 있음)
        exps = np.exp(probs - np.max(probs))
        probs = exps / exps.sum()
        scores.append(float(probs.max()))

    print(f"\n[{label}]")
    print(f"  평균 추론 시간:  {elapsed:.2f} ms")
    print(f"  최대 신뢰도 범위: {min(scores):.4f} ~ {max(scores):.4f}")
    print(f"  신뢰도 표준편차: {np.std(scores):.4f}")


if __name__ == "__main__":
    export_float32()
    print("\n[2/2] 속도·신뢰도 비교 벤치마크")
    benchmark(INT8_PATH,    "INT8")
    benchmark(FLOAT32_PATH, "Float32")
