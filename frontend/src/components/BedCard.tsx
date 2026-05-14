import { useState, useEffect } from "react";
import { FiActivity, FiAlertTriangle } from "react-icons/fi";
import { FaThermometerHalf, FaTint } from "react-icons/fa";
// 1. 여기서 'type' 키워드를 추가했습니다!
import type { BedData } from "../App";

interface BedCardProps {
  bed: BedData;
}

const BedCard = ({ bed }: BedCardProps) => {
  const [riskScore, setRiskScore] = useState<number>(0);
  const [history, setHistory] = useState<number[]>(Array(20).fill(0));
  const [alertMsg, setAlertMsg] = useState<string | null>(null);

  useEffect(() => {
    // 백엔드 웹소켓 연결
    const socket = new WebSocket(`ws://localhost:8000/ws/csi/${bed.node_id}`);

    socket.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);

        // 백엔드에서 정의한 type별 분기 처리
        switch (data.type) {
          case "RISK_SCORE":
          case "ALERT_RISK_SCORE": {
            // 2. case 안에서 const를 쓰기 위해 중괄호 { } 로 묶어주었습니다!
            const newScore = data.risk_score;
            setRiskScore(newScore);
            setHistory((prev) => [...prev.slice(1), newScore]);
            break;
          }

          case "INIT_ALERT": {
            // 여기도 깔끔하게 중괄호로 묶어줍니다.
            setAlertMsg(data.sllm_summary || "위험 상황이 감지되었습니다!");
            setRiskScore(data.risk_score);
            setHistory((prev) => [...prev.slice(1), data.risk_score]);

            // 5초 후 알람 메시지 자동 숨김
            setTimeout(() => setAlertMsg(null), 5000);
            break;
          }

          default: {
            // type 속성이 없는 기본 응답 처리
            if (data.risk_score !== undefined) {
              setRiskScore(data.risk_score);
              setHistory((prev) => [...prev.slice(1), data.risk_score]);
            }
            break;
          }
        }
      } catch (e) {
        console.error("데이터 수신 에러:", e);
      }
    };

    return () => socket.close();
  }, [bed.node_id]);

  // 위험 임계값 설정 (0.7 이상)
  const isWarning = riskScore >= 0.7;

  return (
    <div
      className={`relative rounded-xl p-5 border-2 transition-all duration-300 ${
        isWarning
          ? "bg-red-950/40 border-red-500 shadow-[0_0_20px_rgba(239,68,68,0.4)]"
          : "bg-[#151821] border-gray-700"
      }`}
    >
      {/* 위험 배경 이펙트 */}
      {isWarning && (
        <div className="absolute inset-0 bg-red-500/5 animate-pulse pointer-events-none rounded-xl" />
      )}

      <div className="flex justify-between items-center mb-4">
        <div
          className={`flex items-center space-x-2 ${isWarning ? "text-red-500" : "text-green-500"}`}
        >
          <span
            className={`w-3 h-3 rounded-full bg-current ${isWarning ? "animate-ping" : ""}`}
          ></span>
          <span className="font-bold text-sm">병상 {bed.bed_id}</span>
        </div>
        {isWarning && (
          <div className="flex items-center text-red-500 font-bold text-xs animate-bounce">
            <FiAlertTriangle className="mr-1" /> 위급 상황
          </div>
        )}
      </div>

      <div className="mb-4">
        <h2 className="text-xl font-bold text-white">
          {bed.nickname}{" "}
          <span className="text-gray-400 text-sm font-normal">
            ({bed.age}세)
          </span>
        </h2>
        <p className="text-gray-400 text-sm truncate">{bed.disease}</p>
      </div>

      {/* AI 알람 메시지 표시 영역 */}
      {alertMsg && (
        <div className="mb-4 bg-red-900/50 text-red-200 text-xs p-2 rounded border border-red-500/50">
          🚨 {alertMsg}
        </div>
      )}

      <div className="bg-black/20 rounded-lg p-3 mb-4">
        <div className="flex justify-between items-end mb-1">
          <span className="text-gray-400 text-xs flex items-center">
            <FiActivity className="mr-1" /> 실시간 위험도
          </span>
          <span
            className={`text-3xl font-black ${isWarning ? "text-red-500" : "text-green-400"}`}
          >
            {riskScore.toFixed(3)}
          </span>
        </div>

        {/* 실시간 SVG 그래프 */}
        <div className="relative h-12 w-full mt-2 overflow-hidden">
          <svg
            viewBox="0 0 100 20"
            className="w-full h-full"
            preserveAspectRatio="none"
          >
            {/* 0.7 가이드라인 (점선) */}
            <line
              x1="0"
              y1="6"
              x2="100"
              y2="6"
              stroke="rgba(239,68,68,0.3)"
              strokeWidth="0.5"
              strokeDasharray="2,2"
            />

            {/* 실제 데이터 선 */}
            <path
              d={history
                .map(
                  (val, i) =>
                    `${i === 0 ? "M" : "L"} ${(i / 19) * 100},${20 - val * 20}`,
                )
                .join(" ")}
              fill="none"
              stroke={isWarning ? "#ef4444" : "#4ade80"}
              strokeWidth="2"
              className="transition-all duration-300"
            />
          </svg>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-2 mt-auto">
        <div className="bg-[#0B0E14] rounded-lg p-2 text-center flex flex-col items-center">
          <FaThermometerHalf className="text-orange-400 mb-1" />
          <span className="font-bold text-sm text-white">
            {isWarning ? "37.8°" : "36.5°"}
          </span>
          <span className="text-[10px] text-gray-500">체온</span>
        </div>
        <div className="bg-[#0B0E14] rounded-lg p-2 text-center flex flex-col items-center">
          <FaTint className="text-blue-400 mb-1" />
          <span className="font-bold text-sm text-white">
            {isWarning ? "92%" : "98%"}
          </span>
          <span className="text-[10px] text-gray-500">산소포화도</span>
        </div>
      </div>
    </div>
  );
};

export default BedCard;
