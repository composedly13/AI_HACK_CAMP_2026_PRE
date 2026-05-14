"""
ESP32가 보내는 280byte 패킷을 1분간 연속으로 생성하고
백엔드 파싱 → AI 전처리 → CNN 추론 → 위험도 계산 → sLLM 요약까지 전체 파이프라인을 실행합니다.

시나리오: 정상수면 / 뒤척임 / 낙상의심 — 3~12초 간격으로 랜덤 전환
데이터:   dataset/csi_*.json 실제 샘플 사용 (없으면 가우시안 폴백)
"""

import glob
import struct
import json
import sys
import os
import time
import random
import statistics

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from activity_engine.model_engine import CSIActivityEngine
from core.risk_scoring import calculate_risk_score
from summary_engine.llama_cpp_wrapper import generate_summary
from summary_engine.prompt_template import build_summary_prompt

# ── 설정 ──────────────────────────────────────────────────────────────────────
TFLITE_PATH   = os.path.join(os.path.dirname(__file__), "models", "activity_cnn_int8.tflite")
SLLM_PATH     = os.path.join(os.path.dirname(__file__), "models", "sllm_model.gguf")
PACKET_FORMAT = "<4s8sIIi64f"
PACKET_SIZE   = 280
SAMPLE_RATE   = 20        # Hz
RUN_DURATION  = 60        # 초
TOTAL_PACKETS = SAMPLE_RATE * RUN_DURATION   # 1200
NODE_ID       = "NODE_001"
BASE_TS       = int(time.time())
SLLM_COOLDOWN = 5.0       # 초 — sLLM 호출 최소 간격

# ── 실제 데이터셋 로드 (학습 데이터 재사용) ──────────────────────────────────
_DATASET_DIR = os.path.join(os.path.dirname(__file__), "dataset")

def _load_label_frames(label: str) -> list:
    frames = []
    for path in glob.glob(os.path.join(_DATASET_DIR, f"csi_{label}_*.json")):
        with open(path) as f:
            records = json.load(f)
        for rec in records:
            csi = rec["csi_matrix"]
            frames.append(json.loads(csi) if isinstance(csi, str) else csi)
    return frames

_REAL_FRAMES = {
    "정상수면": _load_label_frames("NORMAL"),
    "뒤척임":   _load_label_frames("MOVE"),
    "낙상의심": _load_label_frames("FALL"),
}

# ── 시나리오별 CSI 생성기 (실제 샘플 우선, 없으면 가우시안 폴백) ─────────────
def csi_normal():
    return [max(0.0, min(150.0, random.gauss(5.2, 0.8))) for _ in range(64)]

def csi_movement():
    return [max(0.0, min(150.0, random.gauss(18.0, 6.0))) for _ in range(64)]

def csi_fall():
    return [max(0.0, min(150.0, random.gauss(55.0, 22.0))) for _ in range(64)]

_FALLBACK = {"정상수면": csi_normal, "뒤척임": csi_movement, "낙상의심": csi_fall}

def csi_sample(scenario_name: str) -> list:
    frames = _REAL_FRAMES.get(scenario_name, [])
    if frames:
        return random.choice(frames)
    return _FALLBACK[scenario_name]()

SCENARIOS = [
    ("정상수면", csi_normal),
    ("뒤척임",   csi_movement),
    ("낙상의심", csi_fall),
]
SCENARIO_MIN_S = 3    # 시나리오 최소 유지 시간(초)
SCENARIO_MAX_S = 12   # 시나리오 최대 유지 시간(초)

# ── 엔진 초기화 ──────────────────────────────────────────────────────────────
print("=" * 68)
print("  CSI 1분 연속 파이프라인 시뮬레이션")
print(f"  총 패킷: {TOTAL_PACKETS}개  ({RUN_DURATION}초 @ {SAMPLE_RATE}Hz)")
print(f"  모델:    {os.path.basename(TFLITE_PATH)}")
print("=" * 68)

engine = CSIActivityEngine(TFLITE_PATH)
print("  모델 로드 완료")
for name, frames in _REAL_FRAMES.items():
    print(f"  데이터셋 [{name}]: {len(frames)}프레임 로드됨" if frames else f"  데이터셋 [{name}]: 없음 → 가우시안 폴백")
print()

# ── 헤더 ─────────────────────────────────────────────────────────────────────
print(f"  {'시각':>5}  {'시나리오':<10}  {'라벨':<6}  {'CNN':>6}  {'에너지':>7}  {'위험도':>7}  {'판정'}")
print("  " + "-" * 60)

# ── 메인 루프 ─────────────────────────────────────────────────────────────────
results        = []
anomaly_count  = 0
start_time     = time.time()
next_tick      = start_time
prev_scenario  = None
last_sllm_time = 0.0

# ── 랜덤 시나리오 초기화 ──────────────────────────────────────────────────────
_cur_idx       = random.randrange(len(SCENARIOS))
_next_switch   = random.uniform(SCENARIO_MIN_S, SCENARIO_MAX_S)

for seq in range(1, TOTAL_PACKETS + 1):
    elapsed_s = (seq - 1) / SAMPLE_RATE

    # 전환 시각 도달 시 다른 시나리오로 무작위 전환
    if elapsed_s >= _next_switch:
        choices  = [i for i in range(len(SCENARIOS)) if i != _cur_idx]
        _cur_idx = random.choice(choices)
        _next_switch = elapsed_s + random.uniform(SCENARIO_MIN_S, SCENARIO_MAX_S)

    scenario_name, csi_gen = SCENARIOS[_cur_idx]

    # 시나리오 전환 알림 + 버퍼 초기화 (② 버그 수정)
    if scenario_name != prev_scenario:
        if prev_scenario is not None:
            print()
        engine.preprocessor.buffer.clear()
        src = "실제데이터" if _REAL_FRAMES.get(scenario_name) else "가우시안"
        print(f"  >>> [{elapsed_s:.0f}s] 시나리오 전환: {scenario_name} ({src})")
        prev_scenario = scenario_name

    # ── STEP 1: 패킷 생성 (실제 데이터셋 샘플링) ────────────────────────────
    csi = csi_sample(scenario_name)
    packet = struct.pack(
        PACKET_FORMAT,
        b"CSI!",
        NODE_ID.encode().ljust(8, b"\x00"),
        BASE_TS + int(elapsed_s),
        seq,
        -45,
        *csi,
    )

    # ── STEP 2: 백엔드 파싱 ───────────────────────────────────────────────────
    assert len(packet) == PACKET_SIZE
    header_b, node_b, detected_at, seq_num, rssi, *csi_data = struct.unpack(PACKET_FORMAT, packet)
    assert header_b == b"CSI!"

    # ── STEP 3~5: AI 전처리 + CNN 추론 + 위험도 계산 ──────────────────────────
    t0       = time.perf_counter()
    activity = engine.analyze(csi_data)
    infer_ms = (time.perf_counter() - t0) * 1000

    if activity is not None:
        risk_score, is_anomaly = calculate_risk_score(
            activity["accuracy"], activity["energy"], label=activity["label"]
        )
        if is_anomaly:
            anomaly_count += 1

        results.append({
            "elapsed_s": elapsed_s,
            "scenario":  scenario_name,
            "label":     activity["label"],
            "cnn_score": activity["accuracy"],
            "energy":    activity["energy"],
            "risk_score": round(risk_score, 2),
            "is_anomaly": is_anomaly,
            "infer_ms":  round(infer_ms, 2),
        })

        flag = "⚠ 이상" if is_anomaly else "정상  "
        print(
            f"  {elapsed_s:5.1f}s  {scenario_name:<10}  {activity['label']:<6}  "
            f"{activity['accuracy']:6.4f}  {activity['energy']:7.3f}  {risk_score:7.2f}  {flag}"
        )

        # ── STEP 6: sLLM 요약 (이상 감지 + 쿨다운 초과 시) ──────────────────
        if is_anomaly and (time.time() - last_sllm_time) >= SLLM_COOLDOWN:
            print(f"\n  [sLLM] 이상 감지 → 요약 생성 중... (node={NODE_ID}, label={activity['label']})")
            prompt = build_summary_prompt(
                node_id=NODE_ID,
                label=activity["label"],
                risk_score=round(risk_score, 2),
            )
            try:
                t_llm = time.perf_counter()
                summary = generate_summary(SLLM_PATH, prompt)
                llm_ms  = (time.perf_counter() - t_llm) * 1000
                print(f"  [sLLM] ({llm_ms/1000:.1f}s)\n  {summary}\n")
            except Exception as e:
                print(f"  [sLLM] 오류: {e}\n")
            finally:
                last_sllm_time = time.time()  # 완료 후 갱신 — 이전처럼 호출 시작 전에 두면 sLLM 소요 시간만큼 쿨다운이 먹히지 않음

    # ── 실제 20Hz 타이밍 유지 ─────────────────────────────────────────────────
    next_tick += 1.0 / SAMPLE_RATE
    sleep_for = next_tick - time.time()
    if sleep_for > 0:
        time.sleep(sleep_for)

# ── STEP 6: 최종 요약 ─────────────────────────────────────────────────────────
actual_time = time.time() - start_time
print()
print("=" * 68)
print("  시뮬레이션 종료 — 최종 요약")
print("=" * 68)
print(f"  실제 실행 시간:   {actual_time:.1f}초")
print(f"  총 추론 횟수:     {len(results)}회")
print(f"  이상 감지 횟수:   {anomaly_count}회")

if results:
    scores = [r["risk_score"] for r in results]
    times  = [r["infer_ms"]   for r in results]
    print(f"  평균 위험도:      {statistics.mean(scores):.2f}")
    print(f"  최대 위험도:      {max(scores):.2f}")
    print(f"  평균 추론 시간:   {statistics.mean(times):.2f}ms")
    print()
    print("  [시나리오별 평균 위험도]")
    for name, _ in SCENARIOS:
        sub = [r["risk_score"] for r in results if r["scenario"] == name]
        if sub:
            anomalies = sum(1 for r in results if r["scenario"] == name and r["is_anomaly"])
            print(f"    {name:<10}: 위험도 {statistics.mean(sub):.2f}  이상 {anomalies}회 / {len(sub)}회")

print()
