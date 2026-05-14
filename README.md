# Deploy — 라즈베리파이 통합 배포

전체 CSI 모니터링 시스템을 라즈베리파이 한 대에서 실행하는 Docker Compose 구성입니다.  
명령어 한 줄로 백엔드·AI·DB·Redis 5개 서비스를 한 번에 올립니다.

---

## 시스템 구성

```
ESP32 --POST /csi/raw--> ┌─────────────────────────────────────────┐
                         │           docker-compose                │
                         │                                         │
                         │  [backend]  FastAPI :8000               │
                         │      ↓ csi_log_stream (Redis)           │
                         │  [ai-worker] TFLite CNN 추론            │
                         │      ↓ csi_analysis_stream (Redis)      │
                         │  [sllm-worker] 이상 감지 시 요약 생성   │
                         │      ↓ WebSocket /ws/csi/<node_id>      │
                         │  [frontend] React 대시보드 :5173        │
                         │                                         │
                         │  [db] PostgreSQL   [redis] Redis 7      │
                         └─────────────────────────────────────────┘
                                           ↑
                              노트북 브라우저 → http://192.168.0.3:5173
```

| 서비스 | 역할 | 포트 |
|--------|------|------|
| `backend` | ESP32 패킷 수신, Redis 저장, REST API | 8000 |
| `ai-worker` | TFLite CNN 추론, 위험도 계산 | — |
| `sllm-worker` | 이상 감지 시 자연어 요약 생성, DB 저장 | — |
| `frontend` | 모니터링 대시보드 (React + Vite) | 5173 |
| `db` | PostgreSQL 16 | 5432 (내부) |
| `redis` | Redis 7 (스트림 버스) | 6379 (localhost) |

---

## 배포 전 준비

### 1. Docker 설치 확인

```bash
docker --version        # Docker version 20.x 이상
docker compose version  # Docker Compose version v2.x 이상
```

Docker가 없다면:
```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
# 재로그인 후 적용
```

### 2. 저장소 클론

```bash
git clone -b deploy https://github.com/Yoo0635/AI_HACK_CAMP_2026.git ~/csi
cd ~/csi
```

### 3. sLLM 모델 다운로드 (필수)

AI 요약 기능에 필요합니다. 저장소에 포함되지 않으므로 직접 다운로드해야 합니다.

| 모델 | 제조사 | 용량 | 비고 |
|------|--------|------|------|
| EXAONE 3.5 2.4B Q4_K_M | LG AI Research | ~1.7GB | **권장** — 한국어 특화, 라즈베리파이 최적화 |

```bash
# Hugging Face CLI로 다운로드
pip install huggingface_hub --break-system-packages
huggingface-cli download \
  bartowski/EXAONE-3.5-2.4B-Instruct-GGUF \
  EXAONE-3.5-2.4B-Instruct-Q4_K_M.gguf \
  --local-dir ~/AI_HACK_CAMP_2026/ai/models/ \
  --local-dir-use-symlinks False

mv ~/AI_HACK_CAMP_2026/ai/models/EXAONE-3.5-2.4B-Instruct-Q4_K_M.gguf \
   ~/AI_HACK_CAMP_2026/ai/models/sllm_model.gguf

# 확인 (2개 파일이 모두 있어야 합니다)
ls ~/AI_HACK_CAMP_2026/ai/models/
# activity_cnn_int8.tflite  sllm_model.gguf
```

### 4. 환경 변수 설정

```bash
cp .env.example .env
```

기본값으로도 동작합니다. DB 비밀번호를 바꾸고 싶을 때만 수정하세요.

```bash
# .env 내용 (필요 시 수정)
DB_USER=user
DB_PASSWORD=1234
DB_NAME=csi_db
```

---

## 실행

### 최초 실행 (이미지 빌드 포함)

```bash
docker compose up --build -d
```

> ai-worker 빌드 시 C++ 컴파일(llama-cpp-python)로 **10~20분** 소요됩니다. 기다려주세요.

### 상태 확인

```bash
docker compose ps
```

모든 서비스가 `running` 상태여야 합니다.

```
NAME           STATUS
backend        running
ai-worker      running
sllm-worker    running
db             running (healthy)
redis          running (healthy)
```

### 로그 확인

```bash
# AI 추론 실시간 로그
docker compose logs -f ai-worker

# 백엔드 수신 로그
docker compose logs -f backend

# 전체 로그
docker compose logs -f
```

정상 동작 시 아래와 같은 로그가 출력됩니다:

```
ai-worker  | [+] Redis 연결 성공 (redis:6379)
ai-worker  | [+] CNN 엔진 로드 완료. 'csi_log_stream' 모니터링 시작.
backend    | INFO:     Application startup complete.
```

---

## ESP32 연결 확인

라즈베리파이 IP를 확인하고 ESP32 펌웨어에 설정합니다.

```bash
hostname -I
# 예: 192.168.0.3
```

ESP32가 정상적으로 데이터를 보내고 있는지 확인:

```bash
# csi_log_stream 최신 1개 조회
docker compose exec redis redis-cli xrevrange csi_log_stream + - count 1

# AI 분석 결과 최신 1개 조회
docker compose exec redis redis-cli xrevrange csi_analysis_stream + - count 1
```

---

## 자주 쓰는 명령어

```bash
# 서비스 재시작
docker compose restart

# 중단
docker compose down

# 완전 초기화 (DB 데이터까지 삭제)
docker compose down -v

# ai-worker만 재빌드 후 재시작
docker compose up --build -d ai-worker

# 특정 서비스만 재시작
docker compose restart backend
```

---

## 모니터링 접속

라즈베리파이와 같은 Wi-Fi에 연결된 노트북 브라우저에서:

```
http://192.168.0.3:5173
```

> IP는 `hostname -I`로 확인. 포트 5173, 8000이 방화벽에서 열려있어야 합니다.

```bash
sudo ufw allow 8000
sudo ufw allow 5173
```

---

## 주의사항

- **Redis 포트**: 보안을 위해 6379 포트는 `127.0.0.1`에만 바인딩되어 있습니다. 외부에서 직접 접근할 수 없습니다.
- **모델 파일 교체**: `ai/models/` 폴더의 파일을 교체하면 컨테이너 재시작만으로 반영됩니다 (볼륨 마운트).
- **sLLM 모델 비공개**: `sllm_model.gguf` 는 저장소에 포함되지 않습니다. 위 다운로드 절차를 따르세요. 절대 git push 하지 마세요.
