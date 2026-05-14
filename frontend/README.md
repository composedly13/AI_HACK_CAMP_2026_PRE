# Frontend — CSI 모니터링 대시보드

React + TypeScript + Vite로 구성된 실시간 모니터링 웹 인터페이스입니다.  
라즈베리파이에서 Docker로 실행되며, 같은 Wi-Fi의 노트북 브라우저로 접속합니다.

---

## 접속

```
http://<라즈베리파이 IP>:5173
```

---

## 주요 기능

| 기능 | 설명 |
|------|------|
| 침대 등록 | node_id·닉네임·나이·질환 입력 |
| 실시간 Risk Score | WebSocket `/ws/csi/<node_id>` 수신, 0.00~1.00 표시 |
| 위험 경고 | Risk Score ≥ 0.70 → 카드 빨간색 강조 + 애니메이션 |
| 이력 그래프 | 최근 20개 값 SVG 라인 차트 |

---

## API / WebSocket 연결

`src/config.ts`에서 호스트를 자동 감지합니다.

```typescript
const HOST = window.location.hostname;
export const API_BASE = `http://${HOST}:8000`;
export const WS_BASE  = `ws://${HOST}:8000`;
```

`localhost`를 하드코딩하지 않으므로 라즈베리파이 IP로 접속해도 정상 동작합니다.

---

## WebSocket 메시지 형식

```json
{
  "type": "RISK_SCORE",
  "node_id": "NODE_00",
  "risk_score": 0.875
}
```

`risk_score`는 0~1 범위. 백엔드에서 AI 점수(0~100)를 /100 정규화하여 전송합니다.

---

## Risk Score 해석

| 범위 | 라벨 | 경고 |
|------|------|------|
| 0.00 ~ 0.35 | NORMAL | ❌ |
| 0.10 ~ 0.65 | MOVE | ❌ |
| **0.70 ~ 1.00** | **FALL** | ✅ |
