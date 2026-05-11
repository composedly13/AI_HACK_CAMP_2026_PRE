/**
 * @file main.cpp
 * @project Tourism Ambient Intelligence Capstone
 * @brief ESP32-S3 CSI Data Collection & 280B Binary Streaming (Final 20Hz Spec)
 */

#include <Arduino.h>
#include <WiFi.h>
#include <HTTPClient.h> 
#include "esp_wifi.h"
#include <math.h>
#include <time.h> // Unix Timestamp 정합성을 위한 라이브러리

// --- [리드 개발자 태연 확정] 280 Bytes 이진 데이터 구조체 ---
typedef struct {
    char header_tag[4];   // "CSI!" (고유 식별자)
    char node_id[8];      // [확장] 기기 식별 ID (char[8]로 확장하여 정렬 최적화)
    uint32_t detected_at; // [핵심] Unix Timestamp (초 단위) - 20Hz 샘플링의 기준점
    uint32_t seq_num;     // 패킷 시퀀스 번호 (누락 확인용)
    int32_t rssi;         // 수신 신호 강도 (로그 및 연결 확인용)
    float csi_matrix[64]; // [이름변경] 진폭 데이터 (64개 float 배열)
} __attribute__((packed)) csi_packet_t;

// --- 네트워크 및 서버 설정 ---
const char* ssid = "TESTAP";          
const char* password = "TESTAP1234";  
const char* server_ip = "192.168.0.3"; 
const uint16_t server_port = 8000;    

csi_packet_t packet;
uint32_t global_seq = 0;
volatile bool data_ready = false; 

/**
 * @brief CSI 원본 복소수 데이터를 진폭으로 변환 (0.0~150.0 Clipping)
 */
void process_csi_payload(int8_t *raw_buf) {
    for (int i = 0; i < 64; i++) {
        float real = (float)raw_buf[i * 2];
        float imag = (float)raw_buf[i * 2 + 1];
        float amp = sqrtf(real * real + imag * imag);
        
        // 명세서 준수: 0.0 ~ 150.0 정규화
        packet.csi_matrix[i] = (amp > 150.0f) ? 150.0f : (amp < 0.0f ? 0.0f : amp);
    }
}

/**
 * @brief CSI 수집 콜백 함수 (0.05초 주기에 맞춰 실행)
 */
void csi_rx_callback(void *ctx, wifi_csi_info_t *info) {
    if (!info || !info->buf || data_ready) return; 

    memcpy(packet.header_tag, "CSI!", 4);
    
    // Node ID 설정 (platformio.ini의 빌드 플래그 대응)
    #ifdef NODE_ID
        snprintf(packet.node_id, sizeof(packet.node_id), "%s", NODE_ID);
    #else
        snprintf(packet.node_id, sizeof(packet.node_id), "N001"); 
    #endif

    // [중요] 샘플링 즉시 Unix 시각 기록
    packet.detected_at = (uint32_t)time(NULL); 
    packet.seq_num = global_seq++;
    packet.rssi = info->rx_ctrl.rssi;
    
    process_csi_payload(info->buf);
    
    data_ready = true; 
}

void setup() {
    Serial.begin(115200);
    delay(2000); 

    // 1. WiFi 연결 (CSI 수집을 위한 STA 모드)
    WiFi.mode(WIFI_STA);
    WiFi.begin(ssid, password);
    while (WiFi.status() != WL_CONNECTED) {
        delay(500); Serial.print(".");
    }
    Serial.printf("\n[WiFi] Connected. IP: %s\n", WiFi.localIP().toString().c_str());

    // 2. [필수] NTP 시간 동기화 (detected_at의 정확도 보장)
    configTime(32400, 0, "pool.ntp.org", "time.nist.gov"); // 한국 시간 GMT+9
    Serial.println("[NTP] Syncing Time...");

    // 3. CSI 엔진 설정
    esp_wifi_set_csi(true);
    wifi_csi_config_t csi_config = {}; 
    *((uint8_t*)&csi_config) = 0xFF; // 모든 서브캐리어 필터 해제
    
    esp_wifi_set_csi_config(&csi_config);
    esp_wifi_set_csi_rx_cb(&csi_rx_callback, NULL);
    esp_wifi_set_promiscuous(true); // 수신 성능 극대화
    
    Serial.println("[CSI] 20Hz Sampling Engine Ready (280B Spec)");
}

void loop() {
    static uint32_t last_trigger = 0;
    static uint32_t last_log = 0;

    // [태연 리드 결정] 0.05초(20Hz) 주기로 틱 송출 및 데이터 수집 유도
    if (millis() - last_trigger >= 50) { 
        uint8_t dummy[128] = {0};
        esp_wifi_80211_tx(WIFI_IF_STA, dummy, sizeof(dummy), false);
        last_trigger = millis();
    }

    // 데이터가 준비되면 즉시 서버로 POST (Binary)
    if (data_ready && WiFi.status() == WL_CONNECTED) {
        HTTPClient http;
        char url[128];
        snprintf(url, sizeof(url), "http://%s:%u/csi/raw", server_ip, server_port);
        
        http.begin(url);
        http.addHeader("Content-Type", "application/octet-stream");
        http.setTimeout(150); // 20Hz를 위해 타임아웃 단축

        // 280바이트 구조체 이진 데이터 송출
        int httpResponseCode = http.POST((uint8_t*)&packet, sizeof(csi_packet_t));
        
        http.end();
        data_ready = false; 
    }

    // 3초 주기 상태 모니터링 로그
    if (millis() - last_log > 3000) {
        if(global_seq > 0) {
            Serial.printf("[SYSTEM] Streaming @ 20Hz | Seq: %u | Timestamp: %u | RSSI: %d\n", 
                          packet.seq_num, packet.detected_at, packet.rssi);
        }
        last_log = millis();
    }
}