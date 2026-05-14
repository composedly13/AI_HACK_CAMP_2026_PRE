"""
기존 dataset으로 모델 성능 평가 (confusion matrix + per-class accuracy)
Usage: python tools/eval_model.py
"""

import glob
import json
import os
import sys
import numpy as np

DATASET_DIR = os.path.join(os.path.dirname(__file__), "..", "dataset")
MODEL_PATH  = os.path.join(os.path.dirname(__file__), "..", "models", "activity_cnn_int8.tflite")
WINDOW_SIZE   = 20
N_SUBCARRIERS = 64
NORM_SCALE    = 20.0
DOPPLER_SCALE = 5.0
LABELS      = ["NORMAL", "MOVE", "FALL"]
LABEL_MAP   = {l: i for i, l in enumerate(LABELS)}


def load_interpreter():
    try:
        from tflite_runtime.interpreter import Interpreter
    except ImportError:
        from tensorflow.lite.python.interpreter import Interpreter
    interp = Interpreter(model_path=MODEL_PATH)
    interp.allocate_tensors()
    return interp


def softmax(x):
    e = np.exp(x - np.max(x))
    return e / e.sum()


def dequantize(tensor, details):
    scale, zp = details.get("quantization", (1.0, 0))
    if scale:
        return scale * (tensor.astype(np.float32) - zp)
    return tensor.astype(np.float32)


def predict(interp, window: np.ndarray) -> tuple[int, float]:
    in_det  = interp.get_input_details()[0]
    out_det = interp.get_output_details()[0]

    amp     = np.clip(window / NORM_SCALE, 0.0, 1.0)
    diff    = np.diff(window, axis=0)
    doppler = np.vstack([np.zeros((1, N_SUBCARRIERS), dtype=np.float32), diff])
    doppler = np.clip(doppler / DOPPLER_SCALE, -1.0, 1.0)
    tensor  = np.stack([amp, doppler], axis=-1).astype(np.float32)  # (20, 64, 2)
    inp     = np.expand_dims(tensor, axis=0)                         # (1, 20, 64, 2)

    if in_det["dtype"] == np.int8:
        sc, zp = in_det.get("quantization", (1.0, 0))
        inp = np.round(inp / sc + zp).astype(np.int8)

    interp.set_tensor(in_det["index"], inp)
    interp.invoke()

    raw = interp.get_tensor(out_det["index"])
    out = softmax(dequantize(np.squeeze(raw), out_det))
    idx = int(np.argmax(out))
    return idx, float(out[idx])


def main():
    print(f"모델: {MODEL_PATH}")
    print(f"데이터셋: {DATASET_DIR}\n")

    interp = load_interpreter()

    y_true, y_pred, confidences = [], [], []

    files = sorted(glob.glob(os.path.join(DATASET_DIR, "csi_*.json")))
    for path in files:
        with open(path) as f:
            records = json.load(f)

        frames = []
        file_label = None
        for rec in records:
            file_label = LABEL_MAP[rec["label"]]
            csi = json.loads(rec["csi_matrix"]) if isinstance(rec["csi_matrix"], str) else rec["csi_matrix"]
            frames.append(np.asarray(csi, dtype=np.float32))

        frames = np.stack(frames)
        # 슬라이딩 윈도우 (step=5 — 속도용)
        for i in range(0, len(frames) - WINDOW_SIZE + 1, 5):
            window = frames[i:i + WINDOW_SIZE]
            pred_idx, conf = predict(interp, window)
            y_true.append(file_label)
            y_pred.append(pred_idx)
            confidences.append(conf)

        correct = sum(p == file_label for p in y_pred[-len(range(0, len(frames) - WINDOW_SIZE + 1, 5)):])
        total   = len(range(0, len(frames) - WINDOW_SIZE + 1, 5))
        print(f"{os.path.basename(path):45s}  windows={total:4d}  acc={correct/total*100:.1f}%")

    y_true = np.array(y_true)
    y_pred = np.array(y_pred)

    print("\n" + "=" * 55)
    print(f"전체 정확도: {(y_true == y_pred).mean() * 100:.1f}%  (windows={len(y_true)})")
    print(f"평균 confidence: {np.mean(confidences):.3f}")

    # Confusion matrix
    cm = np.zeros((3, 3), dtype=int)
    for t, p in zip(y_true, y_pred):
        cm[t][p] += 1

    print("\nConfusion Matrix (행=실제, 열=예측)")
    print(f"{'':8s}", end="")
    for l in LABELS:
        print(f"{l:>8s}", end="")
    print()
    for i, row in enumerate(cm):
        print(f"{LABELS[i]:8s}", end="")
        for v in row:
            print(f"{v:8d}", end="")
        recall = cm[i][i] / cm[i].sum() if cm[i].sum() else 0
        print(f"  recall={recall*100:.1f}%")

    print()
    for j, label in enumerate(LABELS):
        precision = cm[j][j] / cm[:, j].sum() if cm[:, j].sum() else 0
        print(f"{label} precision: {precision*100:.1f}%")


if __name__ == "__main__":
    main()
