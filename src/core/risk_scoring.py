DEFAULT_ENERGY_SCALE = 20.0
DEFAULT_RISK_THRESHOLD = 65.0
MIN_RISK_THRESHOLD = 60.0
MAX_RISK_THRESHOLD = 70.0
ABNORMAL_LABEL = "anomaly"


def calculate_risk_score(
    accuracy: float,
    energy: float,
    label: str | None = None,
    energy_scale: float = DEFAULT_ENERGY_SCALE,
    threshold: float = DEFAULT_RISK_THRESHOLD,
) -> tuple[float, bool]:
    """Accuracy와 Energy를 결합해 위험도를 계산합니다.

    - accuracy: 모델의 예측 확신도(0~1)
    - energy: CSI 윈도우의 평균 절대 진폭 값
    - label: 'Abnormal'이면 위험 산출에서 가중치를 조정하거나 보너스를 적용
    - threshold: 이상 감지 임계점을 60~70 사이에서 유연하게 조정
    """
    normalized_energy = min(1.0, energy / energy_scale)

    accuracy_weight = 70.0
    energy_weight = 30.0
    bonus_score = 0.0

    if label and label.lower() == ABNORMAL_LABEL.lower():
        # Abnormal로 분류되면 정확도 비중을 다소 높이고 보너스 점수를 부여
        accuracy_weight = 75.0
        energy_weight = 25.0
        bonus_score = 5.0

    risk_score = float((accuracy * accuracy_weight) + (normalized_energy * energy_weight) + bonus_score)
    risk_score = min(100.0, risk_score)
    is_anomaly = risk_score > threshold
    return risk_score, is_anomaly
