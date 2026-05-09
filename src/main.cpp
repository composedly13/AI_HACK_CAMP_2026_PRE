/**
 * @file main.cpp
 * @project Tourism Ambient Intelligence Capstone
 * @brief ESP32-S3 CSI Data Collection & Binary Streaming (Refactored)
 */

#include <Arduino.h>
#include <WiFi.h>
#include <HTTPClient.h> 
#include "esp_wifi.h"
#include <math.h>

// --- [명세서 준수] 272 Bytes 이진 데이터 구조체 ---
typedef struct {
    char header_tag[4];  // "CSI!"
    char node_id[4];     
    uint32_t seq_num;    
    int32_t rssi;        
    float csi_data[64];  
} __attribute__((packed)) csi_packet_t;

// --- 네트워크 설정 ---
const char* ssid = "TESTAP";          
const char* password = "TESTAP1234";  
const char* server_ip = "192.168.0.3"; 
const uint16_t server_port = 8000;    

csi_packet_t packet;
uint32_t global_seq = 0;
volatile bool data_ready = false; 

/**
 * @brief CSI 원본 복소수 데이터를 진폭으로 변환 (Clipping 포함)
 */
void process_csi_payload(int8_t *raw_buf) {
    for (int i = 0; i < 64; i++) {
        float real = (float)raw_buf[i * 2];
        float imag = (float)raw_buf[i * 2 + 1];
        float amp = sqrtf(real * real + imag * imag);
        
        // Clipping: 0.0 ~ 150.0 정규화
        packet.csi_data[i] = (amp > 150.0f) ? 150.0f : (amp < 0.0f ? 0.0f : amp);
    }
}

/**
 * @brief CSI 수집 콜백 함수
 */
void csi_rx_callback(void *ctx, wifi_csi_info_t *info) {
    if (!info || !info->buf || data_ready) return; 

    memcpy(packet.header_tag, "CSI!", 4);
    #ifdef NODE_ID
        memcpy(packet.node_id, NODE_ID, 4);
    #else
        memcpy(packet.node_id, "N001", 4); 
    #endif

    packet.seq_num = global_seq++;
    packet.rssi = info->rx_ctrl.rssi;
    process_csi_payload(info->buf);
    
    data_ready = true; 
}

void setup() {
    Serial.begin(115200);
    delay(2000); 

    // 1. WiFi 연결
    WiFi.mode(WIFI_STA);
    WiFi.begin(ssid, password);
    while (WiFi.status() != WL_CONNECTED) {
        delay(500); Serial.print(".");
    }
    Serial.printf("\n[WiFi] Connected. IP: %s\n", WiFi.localIP().toString().c_str());

    // 2. CSI 엔진 설정 (버전 파편화 대응 빌드 최적화)
    esp_wifi_set_csi(true);
    
    wifi_csi_config_t csi_config = {}; 
    // 구조체 멤버명을 직접 참조하지 않고 메모리 헤드에 필터값(0xFF) 직접 주입
    // 이 방식은 모든 ESP32 아두이노 버전에서 빌드 에러를 방지합니다.
    *((uint8_t*)&csi_config) = 0xFF; 
    
    esp_wifi_set_csi_config(&csi_config);
    esp_wifi_set_csi_rx_cb(&csi_rx_callback, NULL);
    
    // 신호 수집 극대화를 위한 프로미스큐어스 모드 활성화
    esp_wifi_set_promiscuous(true);
    
    Serial.println("[CSI] Engine initialized (Promiscuous Mode)");
}

void loop() {
    static uint32_t last_trigger = 0;
    static uint32_t last_log = 0;

    // 1. 트래픽 유도: 0.1초마다 로우레벨 패킷 송출 (CSI 발생 트리거)
    if (millis() - last_trigger > 100) {
        uint8_t dummy[128] = {0};
        esp_wifi_80211_tx(WIFI_IF_STA, dummy, sizeof(dummy), false);
        last_trigger = millis();
    }

    // 2. 데이터 서버 전송 (바이너리 HTTP POST)
    if (data_ready && WiFi.status() == WL_CONNECTED) {
        HTTPClient http;
        char url[64];
        snprintf(url, sizeof(url), "http://%s:%u/csi/raw", server_ip, server_port);
        
        http.begin(url);
        http.addHeader("Content-Type", "application/octet-stream");
        http.setTimeout(200); 

        int httpResponseCode = http.POST((uint8_t*)&packet, sizeof(csi_packet_t));
        http.end();
        data_ready = false; 
    }

    // 3. 3초 주기 상태 모니터링
    if (millis() - last_log > 3000) {
        if(global_seq == 0) Serial.println("[STBY] Waiting for signals...");
        else Serial.printf("[LIVE] Streaming... Seq: %u, RSSI: %d\n", global_seq, packet.rssi);
        last_log = millis();
    }
}