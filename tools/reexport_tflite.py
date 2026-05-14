"""
학습된 Keras 모델(.keras/.h5)을 불러와 unroll=True LSTM으로 가중치를 이식한 뒤
TFLite INT8로 재변환합니다.  재학습 없이 변환 오류만 수정합니다.

사용법:
  python reexport_tflite.py --model <path_to_saved_model_or_h5>
"""

import argparse
import os
import numpy as np

WINDOW_SIZE   = 20
N_SUBCARRIERS = 64
N_CHANNELS    = 2
MODEL_OUT     = os.path.join(os.path.dirname(__file__), "..", "models", "activity_cnn_int8.tflite")


def build_model_unrolled():
    import tensorflow as tf
    inp = tf.keras.Input(shape=(WINDOW_SIZE, N_SUBCARRIERS, N_CHANNELS))

    x = tf.keras.layers.TimeDistributed(
        tf.keras.layers.Conv1D(32, 5, activation="relu", padding="same")
    )(inp)
    x = tf.keras.layers.TimeDistributed(
        tf.keras.layers.MaxPooling1D(4)
    )(x)
    x = tf.keras.layers.TimeDistributed(
        tf.keras.layers.Conv1D(64, 3, activation="relu", padding="same")
    )(x)
    x = tf.keras.layers.TimeDistributed(
        tf.keras.layers.GlobalAveragePooling1D()
    )(x)

    x = tf.keras.layers.LSTM(64, unroll=True)(x)
    x = tf.keras.layers.Dense(64, activation="relu")(x)
    x = tf.keras.layers.Dropout(0.4)(x)
    out = tf.keras.layers.Dense(3, activation="softmax")(x)

    return tf.keras.Model(inp, out)


def convert_to_int8(model, out_path: str):
    import tensorflow as tf

    dummy = np.random.rand(200, WINDOW_SIZE, N_SUBCARRIERS, N_CHANNELS).astype(np.float32)

    def representative_dataset():
        for i in range(200):
            yield [dummy[i:i+1]]

    converter = tf.lite.TFLiteConverter.from_keras_model(model)
    converter.optimizations = [tf.lite.Optimize.DEFAULT]
    converter.representative_dataset = representative_dataset
    converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
    converter.inference_input_type  = tf.int8
    converter.inference_output_type = tf.int8

    tflite_model = converter.convert()
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "wb") as f:
        f.write(tflite_model)
    print(f"[+] TFLite INT8 saved → {out_path}  ({len(tflite_model)/1024:.1f} KB)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, help="저장된 Keras 모델 경로 (.keras 또는 .h5)")
    args = parser.parse_args()

    import tensorflow as tf

    print("[1/3] 저장된 모델 로드...")
    src_model = tf.keras.models.load_model(args.model)
    src_model.summary()

    print("\n[2/3] unroll=True 아키텍처 빌드 및 가중치 이식...")
    dst_model = build_model_unrolled()
    dst_model.set_weights(src_model.get_weights())
    print("  가중치 이식 완료")

    print("\n[3/3] TFLite INT8 변환...")
    convert_to_int8(dst_model, MODEL_OUT)


if __name__ == "__main__":
    main()
