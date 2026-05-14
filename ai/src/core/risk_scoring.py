DEFAULT_ENERGY_SCALE   = 20.0
DEFAULT_RISK_THRESHOLD = 70.0  # 프론트 ALERT_THRESHOLD(0.7) × 100

# 라벨별 (base, scale): risk = base + accuracy * scale + energy_bonus(max 10)
# FALL:   70~100 → 항상 경고 구간
# MOVE:   10~65  → 경고 없음
# NORMAL:  0~35  → 경고 없음
_LABEL_RANGE = {
    "NORMAL": (0.0,  25.0),
    "MOVE":   (10.0, 45.0),
    "FALL":   (70.0, 25.0),
}


def calculate_risk_score(
    accuracy: float,
    energy: float,
    label: str | None = None,
    energy_scale: float = DEFAULT_ENERGY_SCALE,
    threshold: float = DEFAULT_RISK_THRESHOLD,
) -> tuple[float, bool]:
    upper_label = (label or "NORMAL").upper()
    base, scale = _LABEL_RANGE.get(upper_label, _LABEL_RANGE["NORMAL"])

    energy_bonus = min(1.0, energy / energy_scale) * 10.0  # 최대 10점

    risk_score = min(100.0, base + accuracy * scale + energy_bonus)
    is_anomaly = risk_score >= threshold
    return risk_score, is_anomaly
