# Firmware — ESP32-S3 CSI 센서 노드

Wi-Fi CSI(Channel State Information) 신호를 수집해 280바이트 이진 패킷으로 서버에 전송하는 ESP32-S3 펌웨어입니다.  
20Hz(50ms 간격)로 샘플링하며, NTP로 시각을 동기화해 정확한 타임스탬프를 기록합니다.

---

## 시스템에서의 역할

```
[ESP32-S3] --POST /csi/raw (280B binary)--> [백엔드 FastAPI] --> Redis --> AI Worker
```

---

## 디렉터리 구조

```
firmware/
├── platformio.ini    # 빌드 환경 설정 (노드 ID, COM 포트)
└── src/
    └── main.cpp      # 전체 펌웨어 로직 (CSI 수집 → 패킷 생성 → HTTP 전송)
```

---

## 개발 환경 준비

### 1. VS Code + PlatformIO 설치

1. [VS Code](https://code.visualstudio.com) 설치
2. VS Code 확장 마켓플레이스에서 **PlatformIO IDE** 설치
3. VS Code 재시작 후 좌측 PlatformIO 아이콘 확인

### 2. 프로젝트 열기

VS Code에서 `firmware/` 폴더를 열면 PlatformIO가 자동으로 ESP32 툴체인을 설치합니다.  
최초 설치는 수 분이 소요될 수 있습니다.

---

## 플래싱 전 필수 설정

### 네트워크 정보 수정 (`src/main.cpp` 25~27번째 줄)

```cpp
const char* ssid       = "TESTAP";        // ← 대회장 Wi-Fi SSID로 변경
const char* password   = "TESTAP1234";    // ← 대회장 Wi-Fi 비밀번호로 변경
const char* server_ip  = "192.168.0.3";   // ← 라즈베리파이 IP로 변경
```

> 라즈베리파이 IP는 `hostname -I` 명령으로 확인할 수 있습니다.

### COM 포트 설정 (`platformio.ini`)

USB 케이블로 ESP32를 PC에 연결한 뒤 장치 관리자에서 COM 포트 번호를 확인하고 입력합니다.

```ini
[env:sensor_1]
upload_port = COM2   ; ← 실제 COM 번호로 변경

[env:sensor_2]
upload_port = COM4   ; ← 실제 COM 번호로 변경

[env:sensor_3]
upload_port = COM7   ; ← 실제 COM 번호로 변경
```

---

## 빌드 및 플래싱

PlatformIO의 빌드 환경(`env:`)에 따라 노드 ID가 자동으로 구분됩니다.

| 환경 이름 | 노드 ID | 기본 COM 포트 |
|-----------|---------|---------------|
| `sensor_1` | `NODE_001` | COM2 |
| `sensor_2` | `NODE_002` | COM4 |
| `sensor_3` | `NODE_003` | COM7 |

### VS Code에서 플래싱

1. VS Code 하단 상태바에서 환경 선택 (예: `env:sensor_1`)
2. 하단 상태바의 **→ (Upload)** 버튼 클릭
3. 업로드 완료 후 시리얼 모니터로 동작 확인

### 터미널에서 플래싱

```bash
# sensor_1 빌드 및 업로드
pio run -e sensor_1 --target upload

# sensor_2
pio run -e sensor_2 --target upload
```

---

## 동작 확인 (시리얼 모니터)

플래싱 후 115200 baud로 시리얼 모니터를 열면 아래와 같은 로그가 출력됩니다.

```
[WiFi] Connected. IP: 192.168.0.10
[NTP] Syncing Time...
[CSI] 20Hz Sampling Engine Ready (280B Spec)
[SYSTEM] Streaming @ 20Hz | Seq: 42 | Timestamp: 1747234800 | RSSI: -45
```

- **WiFi 연결 실패 시**: SSID/비밀번호 확인
- **NTP 동기화**: 연결 직후 수 초 소요, 이후 `detected_at` 타임스탬프 정확도 보장
- **3초마다** 스트리밍 상태 로그 출력

---

## 패킷 구조 (280 bytes)

백엔드와 합의된 이진 데이터 규격입니다. 수정 시 반드시 백엔드 팀과 협의가 필요합니다.

```
┌──────────────┬──────────────────────────────────────┐
│ 필드         │ 크기 / 설명                           │
├──────────────┼──────────────────────────────────────┤
│ header_tag   │ 4 bytes  / 고정값 "CSI!"              │
│ node_id      │ 8 bytes  / "NODE_001" 등              │
│ detected_at  │ 4 bytes  / Unix timestamp (초, GMT+9) │
│ seq_num      │ 4 bytes  / 패킷 순번 (누락 확인용)    │
│ rssi         │ 4 bytes  / 신호 강도 (dBm, 음수)      │
│ csi_matrix   │ 256 bytes / float × 64 (진폭 0~150)  │
└──────────────┴──────────────────────────────────────┘
                          합계: 280 bytes (little-endian)
```

---

## 자주 발생하는 문제

| 증상 | 원인 | 해결 방법 |
|------|------|-----------|
| WiFi 연결 안 됨 | SSID/비밀번호 오류 | `main.cpp` 25~26번째 줄 확인 |
| 업로드 실패 | COM 포트 불일치 | 장치 관리자에서 포트 번호 재확인 |
| HTTP 응답 없음 | 서버 IP 오류 또는 백엔드 미실행 | `server_ip` 확인, 백엔드 먼저 실행 |
| `seq_num` 이 0에서 안 올라감 | CSI 콜백 미동작 | Wi-Fi AP가 정상 동작 중인지 확인 |
