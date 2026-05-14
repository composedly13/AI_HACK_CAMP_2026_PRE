# AI Worker

CSI(Channel State Information) 데이터를 실시간으로 분석해 침대 이탈·낙상을 감지하는 AI 추론 서비스입니다.

---

## 모델 구조

### 1. 활동 분류 모델 — CNN + LSTM

```
입력: (1, 20, 64, 2)
       │   │   │  └── 채널: amplitude + Doppler
       │   │   └───── 서브캐리어 수: 64
       │   └───────── 시간 프레임 수: 20
       └───────────── 배치 크기
```

| 레이어 | 출력 형태 | 설명 |
|--------|-----------|------|
| TimeDistributed Conv1D(32, 5) | (20, 64, 32) | 프레임별 공간 특징 추출 |
| TimeDistributed MaxPooling1D(4) | (20, 16, 32) | 다운샘플링 |
| TimeDistributed Conv1D(64, 3) | (20, 16, 64) | 고수준 특징 추출 |
| TimeDistributed GlobalAvgPool | (20, 64) | 프레임별 압축 |
| LSTM(64) | (64) | 20프레임 시계열 패턴 학습 |
| Dense(64) + Dropout(0.4) | (64) | — |
| Dense(3, softmax) | (3) | 클래스 확률 출력 |

**파라미터 수**: 43,939개 (171 KB)  
**배포 포맷**: TFLite INT8 양자화 → `activity_cnn_int8.tflite` (약 254 KB)

#### 전처리 — 2채널 구성

```python
# 채널 0: 진폭 (amplitude)
amp = clip(raw_csi / 20.0, 0.0, 1.0)

# 채널 1: 도플러 (시간 미분)
doppler = clip(diff(raw_csi, axis=time) / 5.0, -1.0, 1.0)

input = stack([amp, doppler], axis=-1)  # (20, 64, 2)
```

#### 분류 클래스

| 클래스 | 설명 | 위험 범위 | 경고 |
|--------|------|----------|------|
| `NORMAL` | 침대에 누워 정지 | 0 ~ 35점 | ❌ |
| `MOVE` | 침대 위 뒤척임·움직임 | 10 ~ 65점 | ❌ |
| `FALL` | 침대 이탈·낙상 | **70 ~ 100점** | ✅ |

위험 점수 = `base + CNN신뢰도 × scale + 에너지보정(최대 10점)`  
임계치 **70점** 이상 시 이상 감지(`is_anomaly=true`), 프론트 경고 표시

#### 오탐 억제 로직

1. **신뢰도 임계값**: FALL 신뢰도 < 70%이면 차순위 비-FALL 클래스로 대체
2. **시간 평활화**: 최근 7프레임 다수결 — FALL은 4/7 이상일 때만 확정
3. **FALL 확정 시 최소 점수**: 70 + 0.70 × 25 = 87.5점 → 프론트 0.875 이상

---

### 2. 요약 생성 모델 — sLLM

이상 감지 시 자연어 설명을 생성합니다.

| 항목 | 내용 |
|------|------|
| 모델 | **EXAONE 3.5 2.4B Instruct** |
| 제조사 | LG AI Research |
| 포맷 | GGUF Q4_K_M (4비트 양자화) |
| 파일명 | `sllm_model.gguf` |
| 용량 | 약 1.7 GB |
| 선택 이유 | 한국어 특화, 라즈베리파이 ARM64에서 가장 빠른 추론 |

**다운로드:**
```bash
# Hugging Face CLI
pip install huggingface_hub
huggingface-cli download \
  bartowski/EXAONE-3.5-2.4B-Instruct-GGUF \
  EXAONE-3.5-2.4B-Instruct-Q4_K_M.gguf \
  --local-dir ~/AI_HACK_CAMP_2026/ai/models/ \
  --local-dir-use-symlinks False

mv ~/AI_HACK_CAMP_2026/ai/models/EXAONE-3.5-2.4B-Instruct-Q4_K_M.gguf \
   ~/AI_HACK_CAMP_2026/ai/models/sllm_model.gguf
```

---

## 추론 파이프라인

```
csi_log_stream
      │
      ▼
 [CNN 루프 — 메인 스레드]
  ① Redis xread (block 5s)
  ② 전처리: raw_csi → (1,20,64,2)
  ③ TFLite INT8 추론
  ④ 위험도 계산 → is_anomaly 판정
  ⑤ csi_analysis_stream xadd
      │
      ▼
 [LLM 스레드 — 데몬]
  ① csi_analysis_stream 모니터링
  ② is_anomaly == true 인 경우만
  ③ EXAONE 추론 (10~30s)
  ④ sllm_summary → csi_analysis_stream xadd
```

CNN 루프와 LLM 추론은 별도 스레드로 분리되어 CNN 실시간성을 보장합니다.

---

## 모델 교체

`ai/models/` 폴더의 파일을 교체하면 컨테이너 재시작만으로 반영됩니다.

```bash
# 새 모델 복사 후
docker compose restart ai-worker
```

---

## 데이터 수집 및 재학습

```bash
# 데이터 수집 (도커 실행 중 상태에서)
python ai/tools/data_collector.py --label NORMAL --duration 120
python ai/tools/data_collector.py --label MOVE   --duration 60
python ai/tools/data_collector.py --label FALL   --duration 8

# 재학습 (Windows / GPU 환경 권장)
python ai/tools/train.py

# 평가
python ai/tools/eval_model.py
```

> 현장 환경이 바뀌면 반드시 해당 환경에서 데이터를 다시 수집하고 재학습하세요.  
> CSI 패턴은 센서 위치·공간 구조에 따라 크게 달라집니다.
