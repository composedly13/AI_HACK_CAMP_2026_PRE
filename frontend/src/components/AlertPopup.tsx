import { FiAlertOctagon, FiX } from "react-icons/fi";

// 백엔드에서 날아올 알람 데이터 규격
export interface AlertData {
  bed_id: string;
  nickname: string;
  label: string;
  cnn_timestamp: string;
  sllm_summary: string; // "낙상입니다" 같은 문장
  risk_score: number;
}

interface AlertPopupProps {
  data: AlertData;
  onClose: () => void;
}

const AlertPopup = ({ data, onClose }: AlertPopupProps) => {
  return (
    // 화면 전체를 덮는 어두운 배경 (클릭 방지)
    <div className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center animate-in fade-in duration-300">
      {/* 팝업 창 본체 (위험 느낌이 나도록 붉은 테두리와 펄스 효과) */}
      <div className="bg-red-950 border-4 border-red-500 rounded-2xl p-6 md:p-8 max-w-lg w-full shadow-[0_0_50px_rgba(239,68,68,0.6)] relative">
        {/* 닫기 버튼 */}
        <button
          onClick={onClose}
          className="absolute top-4 right-4 text-red-300 hover:text-white transition"
        >
          <FiX size={28} />
        </button>

        {/* 깜빡이는 경고 아이콘 */}
        <div className="flex justify-center mb-4 text-red-500 animate-pulse">
          <FiAlertOctagon size={64} />
        </div>

        {/* 1. 환자 정보 (가장 크게) */}
        <h1 className="text-3xl font-black text-white text-center mb-6">
          <span className="text-red-400">{data.bed_id}침대</span>{" "}
          {data.nickname}환자 위험합니다!
        </h1>

        {/* 2. 상세 상태 및 시간 */}
        <div className="bg-black/40 rounded-lg p-4 mb-6 text-center text-gray-300 text-sm border border-red-500/30">
          <p>
            현재 상태:{" "}
            <span className="text-white font-bold">{data.label}</span>
          </p>
          <p>
            신호 발생 시각:{" "}
            <span className="text-white">{data.cnn_timestamp}</span>
          </p>
        </div>

        {/* 3. 낙상입니다 (AI 분석 요약 내용) */}
        <div className="text-center mb-6">
          <p className="text-2xl font-bold text-yellow-300">
            🚨 {data.sllm_summary || "긴급 상황 발생"} 🚨
          </p>
        </div>

        {/* 4. Risk Score (하단 강조) */}
        <div className="flex justify-between items-center bg-red-900/50 rounded-xl p-4 border border-red-500/50">
          <span className="text-red-200 font-bold text-lg">
            AI 위험도 평가 (Risk Score)
          </span>
          <span className="text-4xl font-black text-white">
            {data.risk_score.toFixed(2)}
          </span>
        </div>
      </div>
    </div>
  );
};

export default AlertPopup;
