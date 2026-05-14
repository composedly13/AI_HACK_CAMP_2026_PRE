_LABEL_KO = {
    "FALL":   "낙상",
    "MOVE":   "이상 움직임",
    "NORMAL": "이상 신호",
}

def build_summary_prompt(node_id: str, label: str, risk_score: float, **_) -> str:
    label_ko = _LABEL_KO.get(str(label).upper(), label)
    return (
        f"{node_id}에서 {label_ko} 감지. 위험도 {risk_score:.1f}/100.\n"
        "간호사에게 한 문장으로 지금 당장 해야 할 조치를 알려라."
    )

# 하위 호환 — 기존 SUMMARY_PROMPT.format() 호출부는 build_summary_prompt로 교체할 것
SUMMARY_PROMPT = "{node_id}에서 {label} 감지. 위험도 {risk_score}/100.\n간호사에게 한 문장으로 지금 당장 해야 할 조치를 알려라."
