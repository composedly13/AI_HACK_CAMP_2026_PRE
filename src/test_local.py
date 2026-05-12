import json
import sys
from core.orchestrator import Orchestrator

def test_local(model_path: str, llm_path: str, raw_csi_json: str):
    print(f"[*] 로컬 테스트 실행 중...")
    # 현재 폴더의 Orchestrator 클래스 활용
    orchestrator = Orchestrator(tflite_model_path=model_path, llm_model_path=llm_path)
    result = orchestrator.run(raw_csi_json)
    
    if result is None:
        print("[-] 분석 결과가 없습니다 (데이터 부족).")
        return
        
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    if len(sys.argv) != 4:
        print("Usage: python test_local.py <tflite_path> <llm_path> <raw_json>")
        sys.exit(1)
    _, tflite, llm, raw = sys.argv
    test_local(tflite, llm, raw)