# CSI 모니터링 시스템 — 라즈베리파이 배포 가이드

## 전체 구조

```
D:\csi\
├── AI_HACK_CAMP_2026-backend\   ← FastAPI + sllm_worker (백엔드 담당자)
├── AI_HACK_CAMP_2026-ai\        ← CNN 추론 + sLLM 요약 (AI 담당)
└── AI_HACK_CAMP_2026-deploy\    ← 여기 (라즈베리파이 배포용 docker-compose)
```

### 서비스 파이프라인

```
ESP32 → POST /csi/raw
  → [backend]         FastAPI: 파싱 후 csi_log_stream 기록
  → [ai-worker]       TFLite CNN: 이상 탐지 → (이상시) sLLM 요약 → csi_analysis_stream
  → [sllm-worker]     결과 수신 → PostgreSQL 저장
```

> `cnn_worker.py`(백엔드 스텁)는 **실행하지 않습니다** — ai-worker가 대체합니다.

---

## 라즈베리파이 배포 절차

### Step 0. 사전 준비 (라즈베리파이에서 실행)

```bash
# Docker 설치 확인
docker --version
docker compose version

# 프로젝트 디렉터리 구조 확인
ls ~/csi/
# AI_HACK_CAMP_2026-backend/  AI_HACK_CAMP_2026-ai/  AI_HACK_CAMP_2026-deploy/
```

### Step 1. sLLM 모델 다운로드 (필수)

```bash
# Bllossom-3B Q4_K_M 권장 (약 2GB, 라즈베리파이 4GB RAM 환경)
# HuggingFace CLI 또는 wget 으로 다운로드 후 아래 경로에 배치
cp <다운로드된_gguf_파일> ~/csi/AI_HACK_CAMP_2026-ai/models/sllm_model.gguf

# 배치 후 확인
ls ~/csi/AI_HACK_CAMP_2026-ai/models/
# activity_cnn_int8.tflite  vital_apnea_int8.tflite  sllm_model.gguf
```

> **Bllossom-8B Q4_K_M** (~5GB): RAM 8GB 모델에서 사용  
> **Bllossom-3B Q4_K_M** (~2GB): RAM 4GB 모델에서 사용

### Step 2. 환경변수 설정

```bash
cd ~/csi/AI_HACK_CAMP_2026-deploy
cp .env.example .env
# 필요시 DB 비밀번호 변경
nano .env
```

### Step 3. 빌드 및 실행

```bash
cd ~/csi/AI_HACK_CAMP_2026-deploy

# 최초 실행 (이미지 빌드 포함, ai-worker 빌드는 10~20분 소요)
docker compose up --build -d

# 상태 확인
docker compose ps

# 로그 확인
docker compose logs -f ai-worker
docker compose logs -f backend
```

### Step 4. 현장 데이터 수집 (CNN 학습용)

침대에 센서를 설치한 후, 라즈베리파이에서 직접 실행:

```bash
cd ~/csi/AI_HACK_CAMP_2026-ai

# 정상 수면 데이터 300초 수집
python tools/data_collector.py --label NORMAL --duration 300

# 낙상 데이터 10초 수집 (팀원이 시연)
python tools/data_collector.py --label FALL --duration 10

# 움직임 데이터 수집
python tools/data_collector.py --label MOVE --duration 60
```

---

## 자주 쓰는 명령어

```bash
# 전체 재시작
docker compose restart

# 서비스 중단
docker compose down

# 데이터 포함 완전 초기화 (DB 삭제)
docker compose down -v

# ai-worker 만 재빌드
docker compose up --build -d ai-worker

# Redis Stream 실시간 확인
docker compose exec redis redis-cli xread count 1 streams csi_log_stream 0
docker compose exec redis redis-cli xread count 1 streams csi_analysis_stream 0
```

---

## 주의사항

- 백엔드 `main.py`가 시작 시 **DB 테이블을 재생성** (`drop_all → create_all`)합니다. 재시작 시 기존 데이터가 삭제됩니다.
- `ai-worker`는 Redis 연결 후 즉시 `csi_log_stream`을 대기합니다. 백엔드보다 먼저 시작해도 문제없습니다.
- `deploy/` 안의 구형 `ai/`, `backend/` 폴더는 이전 버전이므로 무시하세요. 현재 docker-compose는 상위 디렉터리(`../AI_HACK_CAMP_2026-*`)를 직접 참조합니다.
