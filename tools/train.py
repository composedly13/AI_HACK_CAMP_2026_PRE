"""
CNN+LSTM training script for CSI-based activity recognition.
Input shape: (batch, 20, 64, 2)  —  20 time frames × 64 subcarriers × 2 channels
Channels: [0] amplitude  [1] Doppler (temporal frame diff)
Classes: NORMAL=0, MOVE=1, FALL=2
"""

import glob
import json
import os
import numpy as np

# ── Constants ──────────────────────────────────────────────────────────────────
DATASET_DIR   = os.path.join(os.path.dirname(__file__), "..", "dataset")
MODEL_OUT     = os.path.join(os.path.dirname(__file__), "..", "models", "activity_cnn_int8.tflite")
WINDOW_SIZE   = 20
N_SUBCARRIERS = 64
N_CHANNELS    = 2
LABEL_MAP     = {"NORMAL": 0, "MOVE": 1, "FALL": 2}
EPOCHS        = 30
BATCH_SIZE    = 32
VAL_SPLIT     = 0.2
NORM_SCALE    = 20.0       # matches preprocessing.py
DOPPLER_SCALE = 5.0        # matches preprocessing.py
AUG_REPEATS   = 3          # augmented copies per original sample (NORMAL/MOVE)
FALL_AUG_REPEATS = 8       # FALL gets more augmentation to compensate for fewer samples
FALL_SKIP_FRAMES = 108     # skip first ~3s of each FALL clip (person still lying in bed)


# ── Dual-channel conversion (mirrors preprocessing.py) ────────────────────────

def to_dual_channel(windows: np.ndarray) -> np.ndarray:
    """windows: (N, 20, 64) raw amplitude  →  (N, 20, 64, 2) normalized"""
    amp = np.clip(windows / NORM_SCALE, 0.0, 1.0)

    diff = np.diff(windows, axis=1)                                    # (N, 19, 64)
    pad  = np.zeros((len(windows), 1, N_SUBCARRIERS), dtype=np.float32)
    diff = np.concatenate([pad, diff], axis=1)                         # (N, 20, 64)
    doppler = np.clip(diff / DOPPLER_SCALE, -1.0, 1.0)

    return np.stack([amp, doppler], axis=-1).astype(np.float32)        # (N, 20, 64, 2)


# ── Data augmentation ──────────────────────────────────────────────────────────

def _augment_batch(batch: np.ndarray) -> np.ndarray:
    """Apply one round of random augmentation to a batch."""
    batch = batch.copy()
    noise = np.random.normal(0, 0.02, batch[..., 0:1].shape).astype(np.float32)
    batch[..., 0:1] = np.clip(batch[..., 0:1] + noise, 0.0, 1.0)
    shift = np.random.randint(1, 4) * (1 if np.random.rand() < 0.5 else -1)
    batch = np.roll(batch, shift, axis=1)
    mask_cols = np.random.choice(N_SUBCARRIERS, np.random.randint(4, 9), replace=False)
    batch[:, :, mask_cols, :] = 0.0
    return batch


def augment(X: np.ndarray, y: np.ndarray):
    """
    Class-aware augmentation:
    - NORMAL/MOVE: AUG_REPEATS copies
    - FALL: FALL_AUG_REPEATS copies + time-reversal copies
    """
    aug_X, aug_y = [X], [y]
    fall_label = LABEL_MAP["FALL"]

    for label, repeats in [(None, AUG_REPEATS), (fall_label, FALL_AUG_REPEATS - AUG_REPEATS)]:
        if repeats <= 0:
            continue
        mask = (y == fall_label) if label is not None else (y != fall_label)
        Xm, ym = X[mask], y[mask]
        if len(Xm) == 0:
            continue
        for _ in range(repeats):
            aug_X.append(_augment_batch(Xm))
            aug_y.append(ym)

    # Time-reversal for FALL: reversed temporal order captures the motion differently
    fall_mask = y == fall_label
    if fall_mask.any():
        Xf, yf = X[fall_mask], y[fall_mask]
        for _ in range(3):
            reversed_batch = _augment_batch(Xf[:, ::-1, :, :].copy())
            aug_X.append(reversed_batch)
            aug_y.append(yf)

    return np.concatenate(aug_X, axis=0), np.concatenate(aug_y, axis=0)


# ── Data loading ───────────────────────────────────────────────────────────────

def _sliding_windows(frames: np.ndarray, step: int = 1) -> np.ndarray:
    T = len(frames)
    if T < WINDOW_SIZE:
        return np.empty((0, WINDOW_SIZE, N_SUBCARRIERS), dtype=np.float32)
    return np.stack([frames[i:i + WINDOW_SIZE] for i in range(0, T - WINDOW_SIZE + 1, step)])


def load_dataset(dataset_dir: str):
    """Returns X: (N, 20, 64, 2) float32, y: (N,) int32"""
    X_list, y_list = [], []
    files = sorted(glob.glob(os.path.join(dataset_dir, "csi_*.json")))
    if not files:
        raise FileNotFoundError(f"No csi_*.json files found in {dataset_dir}")

    for path in files:
        print(f"  Loading {os.path.basename(path)} ...", end=" ", flush=True)
        with open(path, "r") as f:
            records = json.load(f)

        frames, label = [], None
        for rec in records:
            label = LABEL_MAP[rec["label"]]
            csi   = json.loads(rec["csi_matrix"]) if isinstance(rec["csi_matrix"], str) else rec["csi_matrix"]
            frames.append(np.asarray(csi, dtype=np.float32))

        frames = np.stack(frames)           # (T, 64)

        # FALL 클립 앞부분(누워있는 구간) 제거 - 실제 이탈 동작만 학습
        if label == LABEL_MAP["FALL"] and len(frames) > FALL_SKIP_FRAMES + WINDOW_SIZE:
            frames = frames[FALL_SKIP_FRAMES:]

        windows = _sliding_windows(frames)  # (W, 20, 64)
        if windows.shape[0] == 0:
            print("skipped (too few frames)")
            continue

        dual = to_dual_channel(windows)     # (W, 20, 64, 2)
        X_list.append(dual)
        y_list.extend([label] * len(dual))
        print(f"{len(dual)} windows")

    X = np.concatenate(X_list, axis=0).astype(np.float32)
    y = np.array(y_list, dtype=np.int32)
    return X, y


# ── Model: CNN per-frame + LSTM across time ────────────────────────────────────

def build_model():
    import tensorflow as tf
    inp = tf.keras.Input(shape=(WINDOW_SIZE, N_SUBCARRIERS, N_CHANNELS))

    # TimeDistributed Conv1D: treat each of the 20 time frames as a (64, 2) sequence
    x = tf.keras.layers.TimeDistributed(
        tf.keras.layers.Conv1D(32, 5, activation="relu", padding="same")
    )(inp)   # (batch, 20, 64, 32)
    x = tf.keras.layers.TimeDistributed(
        tf.keras.layers.MaxPooling1D(4)
    )(x)     # (batch, 20, 16, 32)
    x = tf.keras.layers.TimeDistributed(
        tf.keras.layers.Conv1D(64, 3, activation="relu", padding="same")
    )(x)     # (batch, 20, 16, 64)
    x = tf.keras.layers.TimeDistributed(
        tf.keras.layers.GlobalAveragePooling1D()
    )(x)     # (batch, 20, 64)

    # LSTM: capture temporal evolution across the 20-frame window
    # unroll=True avoids TensorListReserve, enabling pure INT8 TFLite export
    x = tf.keras.layers.LSTM(64, unroll=True)(x)
    x = tf.keras.layers.Dense(64, activation="relu")(x)
    x = tf.keras.layers.Dropout(0.4)(x)
    out = tf.keras.layers.Dense(3, activation="softmax")(x)

    model = tf.keras.Model(inp, out)
    model.compile(
        optimizer=tf.keras.optimizers.Adam(1e-3),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


# ── TFLite INT8 export ─────────────────────────────────────────────────────────

def convert_to_int8(model, rep_data: np.ndarray, out_path: str):
    import tensorflow as tf

    def representative_dataset():
        for i in range(min(200, len(rep_data))):
            yield [rep_data[i:i+1].astype(np.float32)]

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
    print(f"\n[+] TFLite INT8 saved → {out_path}  ({len(tflite_model)/1024:.1f} KB)")


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    from sklearn.utils.class_weight import compute_class_weight

    print("\n[1/5] Loading dataset...")
    X, y = load_dataset(DATASET_DIR)

    inv = {v: k for k, v in LABEL_MAP.items()}
    classes, counts = np.unique(y, return_counts=True)
    print("\nClass distribution (before augmentation):")
    for c, n in zip(classes, counts):
        print(f"  {inv[c]:6s} ({c}): {n:>6d} windows")

    print(f"\n[2/5] Augmenting (×{AUG_REPEATS + 1} total)...")
    X, y = augment(X, y)
    idx  = np.random.permutation(len(X))
    X, y = X[idx], y[idx]
    print(f"  → {len(X)} total samples after augmentation and shuffle")

    weights_arr  = compute_class_weight("balanced", classes=np.unique(y), y=y)
    class_weight = {int(c): float(w) for c, w in zip(np.unique(y), weights_arr)}
    print(f"  Class weights: { {inv[k]: round(v, 3) for k, v in class_weight.items()} }")

    print("\n[3/5] Building model...")
    import tensorflow as tf
    model = build_model()
    model.summary()

    print("\n[4/5] Training...")
    callbacks = [
        tf.keras.callbacks.EarlyStopping(patience=5, restore_best_weights=True),
        tf.keras.callbacks.ReduceLROnPlateau(patience=3, factor=0.5, verbose=1),
    ]
    model.fit(
        X, y,
        epochs=EPOCHS,
        batch_size=BATCH_SIZE,
        validation_split=VAL_SPLIT,
        class_weight=class_weight,
        callbacks=callbacks,
        verbose=1,
    )

    keras_out = MODEL_OUT.replace("activity_cnn_int8.tflite", "activity_cnn.keras")
    model.save(keras_out)
    print(f"  Keras 모델 저장 → {keras_out}")

    print("\n[5/5] Converting to TFLite INT8...")
    convert_to_int8(model, X[:200], MODEL_OUT)


if __name__ == "__main__":
    main()
