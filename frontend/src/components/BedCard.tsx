import { useState, useEffect, useRef } from "react";
import { FiSend } from "react-icons/fi";
import { FaThermometerHalf, FaTint } from "react-icons/fa";
import type { BedData } from "../App";

interface BedCardProps {
  bed: BedData;
}

interface RiskScoreMessage {
  risk_score: number | string;
  node_id?: string;
}

const BedCard = ({ bed }: BedCardProps) => {
  const [riskScore, setRiskScore] = useState<number>(0);
  const [history, setHistory] = useState<number[]>(Array(20).fill(0));

  // node_id만 확인
  const activeNodeId = bed.node_id || "NODE01";

  const wsRef = useRef<WebSocket | null>(null);

  const updateGraph = (score: number) => {
    setRiskScore(score);
    setHistory((prev) => [...prev.slice(1), score]);
  };

  // 1. 실시간 데이터 수신용 웹소켓 설정
  useEffect(() => {
    const socket = new WebSocket(`ws://localhost:8000/ws/csi/${activeNodeId}`);
    wsRef.current = socket;

    socket.onopen = () => {
      console.log(`✅ [${bed.bed_id}] 소켓 연결 성공`);
    };

    socket.onmessage = (event) => {
      try {
        const data: RiskScoreMessage = JSON.parse(event.data);
        if (data.risk_score !== undefined) {
          const newScore = Number(data.risk_score);
          updateGraph(newScore);
        }
      } catch (e) {
        console.error("데이터 파싱 에러:", e);
      }
    };

    return () => {
      socket.close();
    };
  }, [activeNodeId, bed.bed_id]); // updateGraph는 상태 변경 함수만 쓰므로 의존성 배열 생략 가능

  // 2. 테스트용 CSI 데이터 전송
  const handleSendTestCSI = async () => {
    try {
      const fileRes = await fetch("/csi_test_packet_280bytes.bin");
      if (!fileRes.ok) return;
      const arrayBuffer = await fileRes.arrayBuffer();

      const apiRes = await fetch("http://localhost:8000/csi/raw", {
        method: "POST",
        headers: { "Content-Type": "application/octet-stream" },
        body: arrayBuffer,
      });

      if (apiRes.ok) {
        console.log("✅ 백엔드 데이터 수신 성공!");

        // 버튼을 누를 때마다 0.1 ~ 0.9 사이의 랜덤 점수로 그래프를 강제 업데이트합니다.
        const mockScore = Number((Math.random() * 0.8 + 0.1).toFixed(2));
        updateGraph(mockScore);
      }
    } catch (err) {
      console.error("CSI 전송 중 오류:", err);
    }
  };

  const isWarning = riskScore >= 0.7;

  return (
    <div
      className={`relative overflow-hidden rounded-2xl border transition-all duration-500 flex flex-col h-full ${
        isWarning
          ? "bg-red-950/20 border-red-500 shadow-[0_0_20px_rgba(239,68,68,0.2)]"
          : "bg-[#151821] border-gray-800"
      }`}
    >
      <div className="p-5 relative z-10">
        <div className="flex justify-between items-start mb-4">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span
                className={`w-2 h-2 rounded-full ${isWarning ? "bg-red-500 animate-ping" : "bg-green-500"}`}
              />
              <h3 className="font-bold text-lg text-white">{bed.bed_id}</h3>
            </div>
            <p className="text-gray-400 text-sm">
              {bed.nickname} ({bed.age}세)
            </p>
          </div>
          <button
            onClick={handleSendTestCSI}
            className="p-2 bg-gray-800 hover:bg-blue-600 rounded-lg transition-colors group"
          >
            <FiSend className="text-gray-400 group-hover:text-white" />
          </button>
        </div>

        <div className="flex items-end justify-between mb-6">
          <div className="flex flex-col">
            <span className="text-gray-500 text-xs font-medium mb-1 uppercase tracking-wider">
              Risk Score
            </span>
            <span
              className={`text-4xl font-black tracking-tighter ${isWarning ? "text-red-500" : "text-green-400"}`}
            >
              {riskScore.toFixed(2)}
            </span>
          </div>
          <div className="w-32 h-12">
            <svg viewBox="0 0 100 20" className="w-full h-full">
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

        <div className="grid grid-cols-2 gap-3">
          <div className="bg-[#0B0E14] rounded-xl p-3 text-center border border-gray-800">
            <FaThermometerHalf className="text-orange-400 mx-auto mb-1" />
            <span className="block font-bold text-sm text-white">
              {isWarning ? "37.8°" : "36.5°"}
            </span>
          </div>
          <div className="bg-[#0B0E14] rounded-xl p-3 text-center border border-gray-800">
            <FaTint className="text-blue-400 mx-auto mb-1" />
            <span className="block font-bold text-sm text-white">98%</span>
          </div>
        </div>
      </div>
    </div>
  );
};

export default BedCard;
