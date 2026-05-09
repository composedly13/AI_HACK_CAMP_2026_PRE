# 📡 AI HACK CAMP 2026 - FIRMWARE (ESP32-S3)

비접촉식 앰비언트 모니터링 시스템의 센서 노드 펌웨어 저장소입니다. ESP32-S3를 사용하여 고해상도 CSI 데이터를 수집하고 바이너리 형태로 서버에 스트리밍합니다.

## 📂 Project Structure
- `src/main.cpp`: [핵심] CSI 데이터 추출 및 272B 바이너리 스트리밍 로직
- `platformio.ini`: 멀티 센서 노드(N001~N003) 빌드 및 환경 설정
- `test/README.md`: 데이터 패킷 규격 및 백엔드 통합 명세서
- `include/`, `lib/`: 프로젝트 헤더 및 전용 라이브러리 가이드

## 🚀 Quick Start
1. VS Code + PlatformIO 환경에서 프로젝트 로드
2. 하단 Status Bar에서 대상 노드 선택 (예: `env:sensor_1`)
3. `Build & Upload` 진행