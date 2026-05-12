AI_HACK_CAMP_2026-Project (Edge AI Module)
📌 프로젝트 개요
본 프로젝트는 CSI(Channel State Information) 신호 기반의 비접촉식 환자 모니터링 시스템을 위한 AI 추론 및 요약 엔진입니다. 라즈베리 파이 5 엣지 환경에서 실시간으로 이상 징후를 감지하고, 국산 sLLM을 활용해 현장 상황을 요약하여 관리자에게 전달합니다.

📂 최종 디렉터리 구조
리팩토링을 통해 실전 배포(worker.py)와 현장 데이터 수집(tools/)에 최적화된 구조로 재편되었습니다.

AI_HACK_CAMP_2026-ai/
├── Dockerfile                  # 라즈베리 파이 5(ARM64) 배포용 도커 설정
├── requirements.txt            # tflite-runtime, llama-cpp-python, redis 등 의존성
├── models/                     # 양자화 모델 저장소
│   ├── activity_cnn_int8.tflite # CSI 이상 탐지용 CNN 모델
│   ├── vital_apnea_int8.tflite  # 무호흡 감지용 CNN 모델
│   └── sllm_model.gguf          # 국산 sLLM (EXAONE 3.0 또는 Bllossom) - 별도 다운로드 필요
├── tools/                      # 현장 운영 도구
│   └── data_collector.py        # 실시간 Redis Stream 데이터 수집 및 학습셋 저장 도구
└── src/                        # 핵심 서비스 로직
    ├── worker.py               # 24시간 실시간 분석 실행 엔진 (Redis 연동 데몬)
    ├── test_local.py           # 1회성 로컬 모델 추론 테스트 스크립트
    ├── activity_engine/        # CSI 추론 모듈 (Preprocessing & TFLite)
    ├── summary_engine/         # sLLM 요약 모듈 (llama-cpp-python)
    └── core/                   # 통합 제어 모듈
        ├── orchestrator.py     # 전체 파이프라인 연결자
        └── risk_scoring.py     # CNN 확신도 & Energy 기반 위험 지수 산출

🚀 주요 기능 및 수정 사항
실시간 워커 시스템 (src/worker.py): Redis Stream(csi_log_stream)을 구독하여 데이터가 들어오는 즉시 분석하고 결과를 csi_analysis_stream으로 쏴주는 비동기 파이프라인 구축.

현장 데이터 수집기 (tools/data_collector.py): 해커톤 현장에서 침대 설치 후 라벨별(NORMAL, MOVE, FALL) 실제 데이터를 즉시 수집하여 JSON으로 저장하는 기능 추가.

Orchestrator 최적화: 이상 징후(is_anomaly) 발생 시에만 sLLM을 호출하여 엣지 디바이스의 리소스 소모를 최소화하며, cnn_score, energy, risk_score를 포함한 상세 페이로드를 생성합니다.

국산 sLLM 지원: 국내 모델(EXAONE, Bllossom 등)을 llama-cpp-python을 통해 오프라인 환경에서 구동합니다.

🛠 실행 및 배포 방법
1. 의존성 설치 (Docker 권장)
라즈베리 파이에서 도커를 사용하여 환경을 일관되게 유지합니다.

docker build -t csi-ai-worker .
docker run --network host csi-ai-worker

2. 현장 데이터 수집 (학습용)
현장에서 팀원들이 연기하는 동안 데이터를 수집합니다.

# 300초 동안 정상 수면 데이터 수집
python tools/data_collector.py --label NORMAL --duration 300

3. 로컬 모델 테스트
수집된 샘플 데이터를 사용하여 추론 결과를 확인합니다.

python src/test_local.py models/activity_cnn_int8.tflite models/sllm_model.gguf '{"csi_matrix": [...]}'

4. 📊 입출력 데이터 예시
Input (csi_log_stream): 백엔드가 ESP32로부터 수신한 64차원 CSI 진폭 데이터 (20Hz 샘플링).

Output (csi_analysis_stream):

{
  "node_id": "NODE_001",
  "seq_num": 42,
  "label": "anomaly",
  "cnn_score": 0.87,
  "energy": 15.34,
  "is_anomaly": "true",
  "cnn_timestamp": 1715512205123,
  "risk_score": 72.5,
  "sllm_summary": "현재 상태는 anomaly입니다. 위험 점수는 72.5이고 즉각적인 확인이 필요합니다."
}

※ sllm_summary는 is_anomaly가 true일 때만 포함됩니다.

📂 5. 상세 디렉터리 및 파일 설명

📁 src/ (핵심 서비스 로직)
worker.py: 시스템의 메인 실행 엔진입니다. Redis csi_log_stream을 실시간으로 모니터링하며 데이터 유입 시 분석 파이프라인을 가동하고, 결과를 csi_analysis_stream에 씁니다.

test_local.py: 현장에서 센서 연결 없이 특정 JSON 데이터를 입력하여 모델의 추론 결과를 즉시 확인하는 테스트 도구입니다.

core/orchestrator.py: CSI 분석 결과에 위험 점수를 결합하고, 이상 징후 시에만 sLLM 요약을 호출하는 통합 제어 모듈입니다.

activity_engine/: 64차원 CSI 신호의 전처리(preprocessing.py) 및 TFLite 기반 추론(model_engine.py)을 담당합니다.

summary_engine/: llama-cpp-python을 사용하여 로컬 환경에서 국산 sLLM 요약을 생성합니다.

📁 tools/ (운영 및 학습 도구)
data_collector.py: 현장 환경에 최적화된 모델 학습을 위해 실시간 데이터를 라벨링하여 저장하는 데이터 수집기입니다.

📁 models/ (AI 모델 저장소)
activity_cnn_int8.tflite: 엣지 환경에 최적화된 양자화된 CNN 추론 모델입니다.

vital_apnea_int8.tflite: 무호흡 감지용 양자화 CNN 모델입니다.

sllm_model.gguf: 로컬에서 구동되는 국산 소형 언어 모델(EXAONE 또는 Bllossom) 파일입니다. 별도로 다운로드하여 models/ 디렉터리에 배치해야 합니다.

6. 🍓 라즈베리 파이 배포 가이드

현장 배포 시에는 아래의 핵심 항목만 라즈베리 파이에 복사합니다.

필수 폴더: src/, models/, tools/

설정 파일: Dockerfile, requirements.txt

7. 🛠️ 상세 설치 및 실행 절차

Step 1: 시스템 의존성 및 패키지 설치
도커를 사용하는 것이 가장 권장되나, 직접 설치 시 아래 과정을 따릅니다.

# 시스템 라이브러리 설치 (TFLite 및 llama-cpp 빌드용)
sudo apt-get update && sudo apt-get install -y build-essential cmake libgomp1

# 파이썬 의존성 설치
pip install -r requirements.txt

Step 2: 현장 데이터 수집 (시연 전 필수)
현장 환경(침대 배치 등)에 맞춘 데이터 수집이 필요합니다.

# FALL(낙상) 데이터를 10초 동안 수집하여 저장
python tools/data_collector.py --label FALL --duration 10

Step 3: 실시간 서비스 구동
모든 컨테이너가 준비되면 AI 워커를 실행합니다.

# Redis 서버가 구동 중인 상태에서 실행
python src/worker.py

8. 입출력 데이터 규격 및 흐름

전체 흐름:
ESP32 → POST /csi/raw → 백엔드(FastAPI) → csi_log_stream → [AI 워커] → csi_analysis_stream → sllm_worker → PostgreSQL DB

입력(Input): Redis csi_log_stream을 통한 64차원 CSI 진폭 데이터 리스트 (0.0~150.0 범위, 20Hz 샘플링).

| 필드 | 타입 | 설명 |
|------|------|------|
| node_id | String | ESP32 기기 식별자 |
| seq_num | Integer | 패킷 순서 번호 |
| csi_matrix | JSON String | 64차원 float 배열 |
| rssi | Integer | 신호 세기 |
| detected_at | Integer | ESP32 측 Unix timestamp (초) |

출력(Output): csi_analysis_stream에 저장되는 분석 결과.

| 필드 | 타입 | 설명 |
|------|------|------|
| node_id | String | 기기 식별자 |
| seq_num | Integer | 패킷 순서 번호 |
| label | String | CNN 예측 라벨 |
| cnn_score | Float | CNN 판단 확신도 (0~1) |
| energy | Float | CSI 활동량 수치 |
| is_anomaly | String | "true"/"false" (JSON 직렬화) |
| cnn_timestamp | Integer | AI 분석 완료 시각 (Unix ms) |
| risk_score | Float | 실제 위험 지수 (0~100) |
| sllm_summary | String | AI 요약 (is_anomaly=true 시에만 포함) |
