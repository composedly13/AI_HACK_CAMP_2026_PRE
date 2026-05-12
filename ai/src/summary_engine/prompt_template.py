SUMMARY_PROMPT = '''아래 CSI 모니터링 결과를 참고해 한국어로 간결하게 요약하십시오.

- 이상 감지 여부: {is_anomaly}
- 노드 ID: {node_id}
- 예측 라벨: {label}
- 신뢰도: {accuracy}
- 위험 점수: {risk_score}
- 에너지: {energy}

결과를 3문장 이내로 요약하고, 이상이 감지된 경우 경고를 포함하십시오.'''
