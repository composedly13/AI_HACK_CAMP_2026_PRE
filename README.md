# AI Worker — CSI 기반 실시간 이상 감지 엔진

ESP32 센서가 수집한 Wi-Fi CSI 신호를 분석해 침대 이탈·움직임·정상 수면을 분류하고,  
이상 감지 시 sLLM이 자동으로 현황 요약을 생성합니다.

---

## 시스템에서의 역할

```
ESP32 → [백엔드] → csi_log_stream → [AI Worker] → csi_analysis_stream → [sllm-worker] → DB
```

AI Worker는 Redis `csi_log_stream`을 실시간 구독하며, 20개 샘플이 쌓일 때마다 CNN+LSTM 추론을 실행합니다.

---

## 디렉터리 구조

```
ai/
├── Dockerfile                       # 라즈베리파이 ARM64 배포용
├── requirements.txt
├── models/
│   ├── activity_cnn_int8.tflite     # 활동 분류 CNN+LSTM (저장소 포함)
│   └── sllm_model.gguf              # sLLM 모델 ← 별도 다운로드 필요
├── src/
│   ├── worker.py                    # 메인 실행 파일 (Redis 데몬)
│   ├── test_local.py                # 로컬 추론 테스트
│   ├── core/
│   │   ├── orchestrator.py          # 전체 파이프라인 조율
│   │   └── risk_scoring.py          # 위험도 산출 로직
│   ├── activity_engine/
│   │   ├── model_engine.py          # TFLite 추론
│   │   └── preprocessing.py         # 20샘플 슬라이딩 윈도우 전처리
│   └── summary_engine/
│       └── llama_cpp_wrapper.py     # sLLM 호출 래퍼
└── tools/
    ├── data_collector.py            # 현장 학습 데이터 수집기
    ├── train.py                     # CNN+LSTM 학습 및 TFLite 변환
    └── eval_model.py                # 클래스별 정확도 평가
```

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

| 클래스 | 설명 | 위험 기본 점수 |
|--------|------|---------------|
| `NORMAL` | 침대에 누워 정지 | 20점 |
| `MOVE` | 침대 위 뒤척임·움직임 | 65점 |
| `FALL` | 침대 이탈 | 85점 |

위험 점수 = `기본점수 × CNN 신뢰도 + 에너지 보정(최대 15점)`  
임계치 **43점** 초과 시 이상 감지(`is_anomaly=true`)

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
pip install huggingface_hub --break-system-packages
huggingface-cli download \
  bartowski/EXAONE-3.5-2.4B-Instruct-GGUF \
  EXAONE-3.5-2.4B-Instruct-Q4_K_M.gguf \
  --local-dir models/ \
  --local-dir-use-symlinks False

mv models/EXAONE-3.5-2.4B-Instruct-Q4_K_M.gguf models/sllm_model.gguf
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

## 사전 준비

### 환경 변수 (기본값으로 동작, 필요 시 수정)

| 변수 | 기본값 | 설명 |
|------|--------|------|
| `REDIS_HOST` | `localhost` | Redis 서버 주소 |
| `REDIS_PORT` | `6379` | Redis 포트 |
| `CSI_STREAM_NAME` | `csi_log_stream` | 입력 스트림 |
| `CSI_RESULT_STREAM` | `csi_analysis_stream` | 출력 스트림 |

---

## 실행 방법

### Docker (라즈베리파이 배포 권장)

```bash
docker build -t csi-ai-worker .
docker run --network host \
  -v $(pwd)/models:/app/models:ro \
  csi-ai-worker
```

> **배포 환경에서는 `deploy` 브랜치의 `docker-compose`를 사용하세요.**

### 직접 실행 (로컬 테스트)

```bash
pip install -r requirements.txt
python src/worker.py
```

---

## 데이터 수집 및 재학습

```bash
# 데이터 수집 (도커 실행 중 상태에서)
python tools/data_collector.py --label NORMAL --duration 120
python tools/data_collector.py --label MOVE   --duration 60
python tools/data_collector.py --label FALL   --duration 8

# 재학습 (Windows / GPU 환경 권장)
python tools/train.py

# 클래스별 정확도 평가
python tools/eval_model.py
```

> 현장 환경이 바뀌면 반드시 해당 환경에서 데이터를 다시 수집하고 재학습하세요.  
> CSI 패턴은 센서 위치·공간 구조에 따라 크게 달라집니다.

---

## 입출력 데이터 규격

### 입력 — `csi_log_stream`

| 필드 | 타입 | 설명 |
|------|------|------|
| `node_id` | String | ESP32 기기 ID (예: `NODE_001`) |
| `seq_num` | Integer | 패킷 순번 |
| `csi_matrix` | JSON String | 64개 float 배열 (진폭 0~150) |

### 출력 — `csi_analysis_stream`

| 필드 | 타입 | 설명 |
|------|------|------|
| `node_id` | String | 기기 ID |
| `seq_num` | Integer | 패킷 순번 |
| `label` | String | `NORMAL` / `MOVE` / `FALL` |
| `cnn_score` | Float | CNN 신뢰도 (0~1) |
| `energy` | Float | CSI 활동량 수치 |
| `is_anomaly` | String | `"true"` / `"false"` |
| `cnn_timestamp` | Integer | AI 분석 완료 시각 (Unix ms) |
| `risk_score` | Float | 위험 지수 (0~100) |
| `sllm_summary` | String | 상황 요약 (`is_anomaly=true` 시에만 포함) |
