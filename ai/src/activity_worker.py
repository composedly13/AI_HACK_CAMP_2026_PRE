import redis
import json
import time
import numpy as np

REDIS_HOST = 'redis'
REDIS_PORT = 6379
INPUT_KEY = 'csi_stream'
OUTPUT_KEY = 'ai_activity_result'

def run_worker():
    print("🚀 AI 엔진 가동! 'csi_matrix' 필드 추적 시작...", flush=True)
    
    try:
        r = redis.StrictRedis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
        print(f"✅ Redis 연결 성공. 스트림 감시 중...", flush=True)

        while True:
            try:
                # 1. 최신 데이터 1개 읽기
                stream_data = r.xrevrange(INPUT_KEY, max='+', min='-', count=1)
                
                if stream_data:
                    # stream_data[0][1]은 {'node_id': '...', 'csi_matrix': '[...]'} 형태의 딕셔너리
                    _, entry_dict = stream_data[0]
                    
                    # 2. 'csi_matrix' 필드만 추출
                    raw_matrix_str = entry_dict.get('csi_matrix')
                    
                    if raw_matrix_str:
                        # 문자열 형태의 리스트를 실제 파이썬 리스트로 변환
                        data = json.loads(raw_matrix_str)
                        matrix = np.array(data, dtype=np.float32)
                        
                        # 3. 분석 (변화량 계산)
                        std_dev = np.std(matrix)
                        
                        # 시연 환경에 따라 5.0~10.0 사이로 조정하세요
                        status = "Movement" if std_dev > 10.0 else "Normal"
                        
                        result = {
                            "status": status,
                            "confidence": 0.95,
                            "std_dev": round(float(std_dev), 2),
                            "detected_at": time.time()
                        }
                        
                        # 4. 결과 저장
                        r.set(OUTPUT_KEY, json.dumps(result))
                        print(f"📡 [실시간 분석] {status} | 변동폭: {std_dev:.2f} | 시퀀스: {entry_dict.get('seq_num')}", flush=True)
                
                time.sleep(0.05) # 0.05초 정도로 빠르게 훑기

            except Exception as e:
                print(f"⚠️ 루프 에러: {e}", flush=True)
                time.sleep(0.5)
                
    except Exception as e:
        print(f"❌ 치명적 에러: {e}", flush=True)

if __name__ == "__main__":
    run_worker()