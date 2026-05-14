DEFAULT_ENERGY_SCALE   = 20.0
DEFAULT_RISK_THRESHOLD = 65.0

# 라벨별 기본 위험 점수 (CNN 신뢰도로 가중)
_LABEL_BASE = {
    "NORMAL": 20.0,
    "MOVE":   65.0,
    "FALL":   85.0,
}


def calculate_risk_score(
    accuracy: float,
    energy: float,
    label: str | None = None,
    energy_scale: float = DEFAULT_ENERGY_SCALE,
    threshold: float = DEFAULT_RISK_THRESHOLD,
) -> tuple[float, bool]:
    upper_label = (label or "NORMAL").upper()
    base = _LABEL_BASE.get(upper_label, 20.0)

    normalized_energy = min(1.0, energy / energy_scale)

    # 라벨 기반 위험도 (신뢰도 높을수록 해당 라벨 위험도에 근접)
    label_risk  = base * accuracy          # 최대: FALL=85, MOVE=65, NORMAL=20
    energy_risk = normalized_energy * 15.0 # 최대 15점

    risk_score = min(100.0, label_risk + energy_risk)
    is_anomaly = risk_score > threshold
    return risk_score, is_anomaly
