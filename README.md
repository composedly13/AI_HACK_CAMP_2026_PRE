# AI Worker — CSI 기반 실시간 이상 감지 엔진

ESP32 센서가 수집한 Wi-Fi CSI 신호를 분석해 낙상·움직임·정상 수면을 분류하고,  
이상 감지 시 sLLM이 자동으로 현황 요약을 생성합니다.

---

## 시스템에서의 역할

```
ESP32 → [백엔드] → csi_log_stream → [AI Worker] → csi_analysis_stream → [sllm-worker] → DB
```

AI Worker는 Redis `csi_log_stream`을 실시간 구독하며, 20개 샘플(1초치)이 쌓일 때마다 추론을 실행합니다.

---

## 디렉터리 구조

```
ai/
├── Dockerfile                       # 라즈베리파이 ARM64 배포용
├── requirements.txt
├── models/
│   ├── activity_cnn_int8.tflite     # 활동 분류 CNN (저장소 포함)
│   ├── vital_apnea_int8.tflite      # 무호흡 감지 CNN (저장소 포함)
│   └── sllm_model.gguf              # sLLM 모델 ← 별도 다운로드 필요
├── src/
│   ├── worker.py                    # 메인 실행 파일 (Redis 데몬)
│   ├── test_local.py                # 로컬 추론 테스트
│   ├── core/
│   │   ├── orchestrator.py          # 전체 파이프라인 조율
│   │   └── risk_scoring.py          # 위험도 산출 로직
│   ├── activity_engine/
│   │   ├── model_engine.py          # TFLite 추론
│   │   └── preprocessing.py         # 20샘플 윈도우 전처리
│   └── summary_engine/
│       └── llama_cpp_wrapper.py     # sLLM 호출 래퍼
└── tools/
    └── data_collector.py            # 현장 학습 데이터 수집기
```

---

## 사전 준비

### 1. sLLM 모델 다운로드

저장소에 포함되지 않으므로 직접 다운로드 후 `models/` 에 배치해야 합니다.

| 환경 | 권장 모델 | 용량 |
|------|-----------|------|
| RAM 4GB | Bllossom-3B Q4_K_M | ~2GB |
| RAM 8GB | Bllossom-8B Q4_K_M | ~5GB |

```bash
# 다운로드 후 복사
cp <다운로드_경로>/bllossom.gguf models/sllm_model.gguf

# 확인
ls models/
# activity_cnn_int8.tflite  vital_apnea_int8.tflite  sllm_model.gguf
```

### 2. 환경 변수 (기본값으로 동작, 필요 시 수정)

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
> 위 명령은 단독 테스트용입니다.

### 직접 실행 (로컬 테스트)

```bash
# 의존성 설치 (Linux/Mac 권장, Windows는 tflite-runtime 미지원)
pip install -r requirements.txt

# Redis가 실행 중인 상태에서
python src/worker.py
```

---

## 로컬 추론 테스트

연결 없이 모델 출력만 확인하고 싶을 때 사용합니다.

```bash
python src/test_local.py
```

---

## 현장 데이터 수집

대회장 설치 후 환경에 맞는 학습 데이터를 수집할 때 사용합니다.

```bash
# 정상 수면 300초 수집
python tools/data_collector.py --label NORMAL --duration 300

# 움직임 데이터 60초 수집
python tools/data_collector.py --label MOVE --duration 60

# 낙상 데이터 10초 수집 (팀원 시연)
python tools/data_collector.py --label FALL --duration 10
```

수집된 데이터는 JSON 파일로 저장되어 모델 재학습에 사용할 수 있습니다.

---

## 추론 파이프라인 상세

```
Redis 수신 → JSON 파싱 → 전처리 → CNN 추론 → 위험도 계산 → Redis 저장
```

### 전처리 (`activity_engine/preprocessing.py`)
- 64차원 CSI 진폭 벡터를 버퍼에 누적
- **20개 샘플(1초치)** 이 모이면 윈도우 생성
- 에너지 = `mean(abs(window))` (진폭 원본 기준, 스케일 20.0)
- 정규화 = `clip(window / 20.0, 0.0, 1.0)` → 모델 입력 shape: `(1, 20, 64, 1)`

### CNN 추론 (`activity_engine/model_engine.py`)
- INT8 양자화 TFLite 모델 사용 (엣지 최적화)
- 출력 3개 클래스: `NORMAL` / `MOVE` / `FALL`
- Softmax 후 최고 확률 클래스 선택

### 위험도 계산 (`core/risk_scoring.py`)

| 라벨 | 확신도 가중치 | 에너지 가중치 | 보너스 |
|------|:---:|:---:|:---:|
| NORMAL | 70% | 30% | 0 |
| MOVE | 72% | 28% | +3 |
| FALL | 75% | 25% | +10 |

- `risk_score = (accuracy × 가중치) + (정규화_에너지 × 가중치) + 보너스`
- `is_anomaly = risk_score > 65.0`

---

## 입출력 데이터 규격

### 입력 — `csi_log_stream`

| 필드 | 타입 | 설명 |
|------|------|------|
| `node_id` | String | ESP32 기기 ID (예: `NODE_001`) |
| `seq_num` | Integer | 패킷 순번 |
| `csi_matrix` | JSON String | 64개 float 배열 (진폭 0~150) |
| `rssi` | Integer | 수신 신호 강도 (dBm) |
| `detected_at` | Integer | 센서 측 Unix timestamp (초) |

### 출력 — `csi_analysis_stream`

| 필드 | 타입 | 설명 |
|------|------|------|
| `node_id` | String | 기기 ID |
| `seq_num` | Integer | 패킷 순번 |
| `label` | String | `NORMAL` / `MOVE` / `FALL` |
| `cnn_score` | Float | CNN 확신도 (0~1) |
| `energy` | Float | CSI 활동량 수치 |
| `is_anomaly` | String | `"true"` / `"false"` |
| `cnn_timestamp` | Integer | AI 분석 완료 시각 (Unix ms) |
| `risk_score` | Float | 위험 지수 (0~100) |
| `sllm_summary` | String | 상황 요약 (`is_anomaly=true` 시에만 포함) |
