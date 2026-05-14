import { useState, useEffect, useRef } from "react";
import { FiActivity, FiSend } from "react-icons/fi";
import { FaThermometerHalf, FaTint } from "react-icons/fa";
import type { BedData } from "../App"; // App.tsx의 위치에 맞게 경로 수정

interface BedCardProps {
  bed: BedData;
}

const BedCard = ({ bed }: BedCardProps) => {
  const [riskScore, setRiskScore] = useState<number>(0);
  const [history, setHistory] = useState<number[]>(Array(20).fill(0));
  const [alertMsg, setAlertMsg] = useState<string | null>(null);

  // 파이프 보관용 Ref
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    // 1. 개별 병상용 웹소켓 파이프 연결
    const socket = new WebSocket(`ws://localhost:8000/ws/csi/${bed.node_id}`);
    wsRef.current = socket;

    socket.onopen = () => {
      console.log(`[병상 ${bed.bed_id}] 웹소켓 연결 성공!`);
    };

    // 2. 백엔드에서 분석 결과(risk_score) 수신
    socket.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        // console.log(`[병상 ${bed.bed_id}] 수신:`, data); // 로그가 너무 많으면 주석 처리

        switch (data.type) {
          case "INIT_ALERT": {
            setAlertMsg(data.sllm_summary || "위험 상황이 감지되었습니다!");
            setRiskScore(data.risk_score || 0);
            setHistory((prev) => [...prev.slice(1), data.risk_score || 0]);
            setTimeout(() => setAlertMsg(null), 5000); // 5초 뒤 메시지 제거
            break;
          }
          default: {
            if (data.risk_score !== undefined) {
              setRiskScore(data.risk_score);
              setHistory((prev) => [...prev.slice(1), data.risk_score]);
            }
            break;
          }
        }
      } catch (e) {
        console.error("데이터 수신 에러 (바이너리일 수 있음):", e);
      }
    };

    // 언마운트 시 파이프 해제
    return () => socket.close();
  }, [bed.node_id]);

  // 🚀 3. 테스트용 CSI 파일(.bin) 발사 함수
  const handleSendTestCSI = async () => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
      alert("웹소켓이 아직 연결되지 않았습니다. 잠시 후 다시 시도해주세요.");
      return;
    }

    try {
      // public 폴더의 파일을 가져와서 ArrayBuffer로 변환 후 전송
      const response = await fetch("/csi_test_packet_280bytes.bin");
      if (!response.ok) throw new Error("bin 파일을 찾을 수 없습니다.");

      const arrayBuffer = await response.arrayBuffer();
      wsRef.current.send(arrayBuffer);
      console.log(`[병상 ${bed.bed_id}] 280bytes CSI 데이터 발사 완료! 🚀`);
    } catch (error) {
      console.error("CSI 전송 실패:", error);
      alert(
        "데이터 전송에 실패했습니다. public 폴더에 bin 파일이 있는지 확인해주세요.",
      );
    }
  };

  const isWarning = riskScore >= 0.7;

  return (
    <div
      className={`relative rounded-xl p-5 border-2 transition-all duration-300 flex flex-col h-full ${
        isWarning
          ? "bg-red-950/40 border-red-500 shadow-[0_0_20px_rgba(239,68,68,0.4)]"
          : "bg-[#151821] border-gray-700"
      }`}
    >
      {/* 위험 시 깜빡이는 배경 효과 */}
      {isWarning && (
        <div className="absolute inset-0 bg-red-500/5 animate-pulse pointer-events-none rounded-xl" />
      )}

      {/* 헤더 부분 */}
      <div className="flex justify-between items-center mb-4 relative z-10">
        <div
          className={`flex items-center space-x-2 ${isWarning ? "text-red-500" : "text-green-500"}`}
        >
          <span
            className={`w-3 h-3 rounded-full bg-current ${isWarning ? "animate-ping" : ""}`}
          ></span>
          <span className="font-bold text-sm">병상 {bed.bed_id}</span>
        </div>

        <button
          onClick={handleSendTestCSI}
          className="flex items-center text-xs bg-gray-800 hover:bg-gray-700 text-white px-2 py-1 rounded transition"
        >
          <FiSend className="mr-1" /> CSI 쏘기
        </button>
      </div>

      {/* 환자 정보 */}
      <div className="mb-4 relative z-10">
        <h2 className="text-xl font-bold text-white">
          {bed.nickname}{" "}
          <span className="text-gray-400 text-sm font-normal">
            ({bed.age}세)
          </span>
        </h2>
        <p className="text-gray-400 text-sm truncate">{bed.disease}</p>
      </div>

      {/* 텍스트 알람 */}
      {alertMsg && (
        <div className="mb-4 bg-red-900/50 text-red-200 text-xs p-2 rounded border border-red-500/50 relative z-10">
          🚨 {alertMsg}
        </div>
      )}

      {/* 차트 영역 */}
      <div className="bg-black/20 rounded-lg p-3 mb-4 relative z-10">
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

        <div className="relative h-12 w-full mt-2 overflow-hidden">
          <svg
            viewBox="0 0 100 20"
            className="w-full h-full"
            preserveAspectRatio="none"
          >
            {/* 기준선 (0.7 근처) */}
            <line
              x1="0"
              y1="6"
              x2="100"
              y2="6"
              stroke="rgba(239,68,68,0.3)"
              strokeWidth="0.5"
              strokeDasharray="2,2"
            />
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

      {/* 하단 더미 데이터 (체온, 산소포화도) */}
      <div className="grid grid-cols-2 gap-2 mt-auto relative z-10">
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
