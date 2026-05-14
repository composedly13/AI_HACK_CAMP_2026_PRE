# Backend README

## 개요

이 디렉터리는 FastAPI 기반 백엔드 애플리케이션입니다. 병상 정보 관리, CSI 원시 데이터 수신, Redis Stream 기반 실시간 위험도 전송, 알림 WebSocket 기능을 제공합니다.

## 주요 기능

- 병상 등록 및 조회 API 제공
- 바이너리 CSI 패킷 수신 및 Redis Stream 적재
- Redis Stream 기반 실시간 위험도 WebSocket 제공
- 이상 징후 발생 시 알림 WebSocket 제공
- 위험도 로그 압축 및 Fernet 암호화 저장

## 디렉터리 구조

```text
backend/
├── config/         # DB, Redis, 보안 키 설정
├── controllers/    # FastAPI 라우터
├── entities/       # SQLAlchemy 엔티티
├── exceptions/     # 커스텀 예외 및 전역 예외 핸들러
├── repositories/   # DB 접근 계층
├── schemas/        # 요청/응답 스키마
├── services/       # 비즈니스 로직
├── tests/          # unittest 기반 테스트
├── utils/          # 암호화, 압축 유틸리티
├── workers/        # 분석/추론 관련 워커
├── main.py         # 앱 엔트리포인트
├── requirements.txt
└── Dockerfile
```

## 요구 사항

- Python 3.11 이상 권장
- PostgreSQL 또는 SQLAlchemy 호환 DB
- Redis
- `FERNET_KEY`

## 환경 변수

`.env` 파일 또는 시스템 환경 변수로 아래 값을 설정해야 합니다.

```env
DATABASE_URL=postgresql://user:password@localhost:5432/app
REDIS_HOST=localhost
REDIS_PORT=6379
FERNET_KEY=your_fernet_key
```

`FERNET_KEY`는 아래 명령으로 생성할 수 있습니다.

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

## 실행 방법

1. AI_HACK_CAMP_2026 경로로 들어가기
2. Docker실행 터미널에 docker compose up -d --build 입력
3. 터미널에 docker compose exec app python -m backend.workers.cnn_worker 입력
4. http://localhost:5173/# 접속
5. Docker 끄기 docker compose down

## API 엔드포인트

### HTTP

- `GET /` : 헬스 체크
- `POST /beds` : 병상 등록
- `GET /beds` : 병상 목록 조회
- `POST /csi/raw` : 280바이트 CSI 원시 패킷 수신

### WebSocket

- `/ws/test` : 연결 테스트
- `/ws/csi/{node_id}` : 특정 노드의 실시간 위험도 수신
- `/ws/alert` : 이상 징후 알림 및 이후 위험도 스트림 수신

## 테스트

현재 테스트는 `unittest` 기반입니다.

```bash
python -m unittest discover -s backend/tests
```

## 주의 사항

- 앱 시작 시 `csi_log_stream` Redis Stream을 비웁니다.
- 앱 시작 시 `Base.metadata.drop_all()` 이후 `create_all()`을 수행합니다.
- 즉, 현재 구현은 서버 시작 시 DB 테이블을 재생성하므로 운영 환경에는 그대로 사용하면 안 됩니다.
- CORS는 현재 `allow_origins=["*"]`로 열려 있어 개발 편의 중심 설정입니다.

## 관련 파일

- 엔트리포인트: [main.py](/Users/yoomac/Desktop/02.Work/01.Repository/AI_HACK_CAMP_2026/backend/main.py)
- Docker 설정: [Dockerfile](/Users/yoomac/Desktop/02.Work/01.Repository/AI_HACK_CAMP_2026/backend/Dockerfile)
- 의존성: [requirements.txt](/Users/yoomac/Desktop/02.Work/01.Repository/AI_HACK_CAMP_2026/backend/requirements.txt)

# Frontend README

## React + TypeScript + Vite

This template provides a minimal setup to get React working in Vite with HMR and some ESLint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Oxc](https://oxc.rs)
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/)

## React Compiler

The React Compiler is not enabled on this template because of its impact on dev & build performances. To add it, see [this documentation](https://react.dev/learn/react-compiler/installation).

## Expanding the ESLint configuration

If you are developing a production application, we recommend updating the configuration to enable type-aware lint rules:

```js
export default defineConfig([
  globalIgnores(['dist']),
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      // Other configs...

      // Remove tseslint.configs.recommended and replace with this
      tseslint.configs.recommendedTypeChecked,
      // Alternatively, use this for stricter rules
      tseslint.configs.strictTypeChecked,
      // Optionally, add this for stylistic rules
      tseslint.configs.stylisticTypeChecked,

      // Other configs...
    ],
    languageOptions: {
      parserOptions: {
        project: ['./tsconfig.node.json', './tsconfig.app.json'],
        tsconfigRootDir: import.meta.dirname,
      },
      // other options...
    },
  },
])
```

You can also install [eslint-plugin-react-x](https://github.com/Rel1cx/eslint-react/tree/main/packages/plugins/eslint-plugin-react-x) and [eslint-plugin-react-dom](https://github.com/Rel1cx/eslint-react/tree/main/packages/plugins/eslint-plugin-react-dom) for React-specific lint rules:

```js
// eslint.config.js
import reactX from 'eslint-plugin-react-x'
import reactDom from 'eslint-plugin-react-dom'

export default defineConfig([
  globalIgnores(['dist']),
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      // Other configs...
      // Enable lint rules for React
      reactX.configs['recommended-typescript'],
      // Enable lint rules for React DOM
      reactDom.configs.recommended,
    ],
    languageOptions: {
      parserOptions: {
        project: ['./tsconfig.node.json', './tsconfig.app.json'],
        tsconfigRootDir: import.meta.dirname,
      },
      // other options...
    },
  },
])
```

