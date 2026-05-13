"""
CNN training script for CSI-based activity recognition.
Input shape: (batch, 20, 64, 1)  —  20 time frames × 64 subcarriers
Classes: NORMAL=0, MOVE=1, FALL=2
"""

import glob
import json
import os

import numpy as np

# ── Constants ──────────────────────────────────────────────────────────────────
DATASET_DIR = os.path.join(os.path.dirname(__file__), "..", "dataset")
MODEL_OUT    = os.path.join(os.path.dirname(__file__), "..", "models", "activity_cnn_int8.tflite")
WINDOW_SIZE  = 20
N_SUBCARRIERS = 64
LABEL_MAP    = {"NORMAL": 0, "MOVE": 1, "FALL": 2}
EPOCHS       = 30
BATCH_SIZE   = 32
VAL_SPLIT    = 0.2
NORM_SCALE   = 20.0          # matches preprocessing.py


# ── Data loading ───────────────────────────────────────────────────────────────

def load_dataset(dataset_dir: str):
    """
    Reads every csi_*.json under dataset_dir.
    Returns X: (N, 20, 64, 1) float32, y: (N,) int32
    """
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

        frames = np.stack(frames)                         # (T, 64)
        windows = _sliding_windows(frames)                # (W, 20, 64)
        if windows.shape[0] == 0:
            print("skipped (too few frames)")
            continue

        X_list.append(windows[..., np.newaxis])           # (W, 20, 64, 1)
        y_list.extend([label] * len(windows))
        print(f"{len(windows)} windows")

    X = np.concatenate(X_list, axis=0).astype(np.float32)
    y = np.array(y_list, dtype=np.int32)
    return X, y


def _sliding_windows(frames: np.ndarray, step: int = 1) -> np.ndarray:
    """Slide a window of WINDOW_SIZE over frame axis (no overlap by default)."""
    T = len(frames)
    if T < WINDOW_SIZE:
        return np.empty((0, WINDOW_SIZE, N_SUBCARRIERS), dtype=np.float32)
    indices = range(0, T - WINDOW_SIZE + 1, step)
    return np.stack([frames[i:i + WINDOW_SIZE] for i in indices])


def normalize(X: np.ndarray) -> np.ndarray:
    return np.clip(X / NORM_SCALE, 0.0, 1.0)


# ── Model ──────────────────────────────────────────────────────────────────────

def build_model():
    import tensorflow as tf
    inp = tf.keras.Input(shape=(WINDOW_SIZE, N_SUBCARRIERS, 1))

    x = tf.keras.layers.Conv2D(32, (3, 3), activation="relu", padding="same")(inp)
    x = tf.keras.layers.BatchNormalization()(x)
    x = tf.keras.layers.MaxPooling2D((2, 2))(x)

    x = tf.keras.layers.Conv2D(64, (3, 3), activation="relu", padding="same")(x)
    x = tf.keras.layers.BatchNormalization()(x)
    x = tf.keras.layers.MaxPooling2D((2, 2))(x)

    x = tf.keras.layers.Conv2D(128, (3, 3), activation="relu", padding="same")(x)
    x = tf.keras.layers.GlobalAveragePooling2D()(x)

    x = tf.keras.layers.Dense(128, activation="relu")(x)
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
            sample = rep_data[i:i+1].astype(np.float32)
            yield [sample]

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
    print(f"\n[+] TFLite INT8 model saved → {out_path}  ({len(tflite_model)/1024:.1f} KB)")


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    from sklearn.utils.class_weight import compute_class_weight

    print("\n[1/4] Loading dataset...")
    X, y = load_dataset(DATASET_DIR)
    X = normalize(X)

    classes, counts = np.unique(y, return_counts=True)
    print("\nClass distribution:")
    inv = {v: k for k, v in LABEL_MAP.items()}
    for c, n in zip(classes, counts):
        print(f"  {inv[c]:6s} ({c}): {n:>6d} windows")

    weights_arr = compute_class_weight("balanced", classes=classes, y=y)
    class_weight = {int(c): float(w) for c, w in zip(classes, weights_arr)}
    print(f"\nClass weights: { {inv[k]: round(v,3) for k,v in class_weight.items()} }")

    print("\n[2/4] Building model...")
    import tensorflow as tf
    model = build_model()
    model.summary()

    print("\n[3/4] Training...")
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

    print("\n[4/4] Converting to TFLite INT8...")
    convert_to_int8(model, X, MODEL_OUT)


if __name__ == "__main__":
    main()
