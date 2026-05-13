DEFAULT_ENERGY_SCALE = 20.0
DEFAULT_RISK_THRESHOLD = 65.0
MIN_RISK_THRESHOLD = 60.0
MAX_RISK_THRESHOLD = 70.0
HIGH_RISK_LABELS  = {"FALL"}          # 즉시 위험 — 가중치 최대
MEDIUM_RISK_LABELS = {"MOVE"}          # 움직임 감지 — 소폭 가중


def calculate_risk_score(
    accuracy: float,
    energy: float,
    label: str | None = None,
    energy_scale: float = DEFAULT_ENERGY_SCALE,
    threshold: float = DEFAULT_RISK_THRESHOLD,
) -> tuple[float, bool]:
    normalized_energy = min(1.0, energy / energy_scale)

    accuracy_weight = 70.0
    energy_weight = 30.0
    bonus_score = 0.0

    upper_label = (label or "").upper()
    if upper_label in HIGH_RISK_LABELS:
        accuracy_weight = 75.0
        energy_weight = 25.0
        bonus_score = 10.0
    elif upper_label in MEDIUM_RISK_LABELS:
        accuracy_weight = 72.0
        energy_weight = 28.0
        bonus_score = 3.0

    risk_score = float((accuracy * accuracy_weight) + (normalized_energy * energy_weight) + bonus_score)
    risk_score = min(100.0, risk_score)
    is_anomaly = risk_score > threshold
    return risk_score, is_anomaly
