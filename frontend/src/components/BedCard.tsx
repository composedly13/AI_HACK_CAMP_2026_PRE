import { useState, useEffect, useRef } from "react";
import { FiSend } from "react-icons/fi";
import { FaThermometerHalf, FaTint } from "react-icons/fa";
import type { BedData } from "../App";
import { API_BASE, WS_BASE } from "../config";

interface BedCardProps {
  bed: BedData;
}

// 백엔드 WebSocket 응답 형식
// 예: {"type":"RISK_SCORE","node_id":"NODE01","risk_score":0.51}
interface RiskScoreMessage {
  type?: "RISK_SCORE";
  node_id?: string;
  risk_score: number | string;
}

const BedCard = ({ bed }: BedCardProps) => {
  const [riskScore, setRiskScore] = useState<number>(0);
  const [history, setHistory] = useState<number[]>(Array(20).fill(0));

  // 침대 등록 시 입력한 node_id 사용
  // csi_test_packet_280bytes.bin 안의 node_id가 NODE01이면
  // 침대 등록 node_id도 반드시 NODE01이어야 함
  const activeNodeId = bed.node_id;

  const wsRef = useRef<WebSocket | null>(null);

  // 그래프 데이터를 업데이트하는 함수
  const updateGraph = (score: number) => {
    // risk_score는 0~1 사이 값으로 제한
    const safeScore = Math.max(0, Math.min(1, score));

    setRiskScore(safeScore);

    // 기존 20개 중 맨 앞 1개 제거 + 새 점수 추가
    setHistory((prev) => [...prev.slice(1), safeScore]);
  };

  // 실시간 risk_score 수신용 WebSocket
  useEffect(() => {
    if (!activeNodeId) {
      console.warn(
        `[${bed.bed_id}] node_id가 없어 웹소켓을 연결하지 않습니다.`,
      );
      return;
    }

    const socket = new WebSocket(`${WS_BASE}/ws/csi/${activeNodeId}`);
    wsRef.current = socket;

    socket.onopen = () => {
      console.log(`✅ [${bed.bed_id}] 소켓 연결 성공 (Node: ${activeNodeId})`);
      console.log(`연결 주소: ${WS_BASE}/ws/csi/${activeNodeId}`);
    };

    socket.onmessage = (event) => {
      try {
        console.log(`📩 [${activeNodeId}] 원본 메시지:`, event.data);

        const data: RiskScoreMessage = JSON.parse(event.data);

        // 백엔드가 여러 타입의 메시지를 보낼 경우 RISK_SCORE만 처리
        if (data.type && data.type !== "RISK_SCORE") {
          console.warn("RISK_SCORE 메시지가 아닙니다:", data);
          return;
        }

        // 현재 카드의 node_id와 수신된 node_id가 다르면 무시
        if (data.node_id && data.node_id !== activeNodeId) {
          console.warn(
            `현재 카드 node_id와 수신 node_id가 다릅니다. 카드=${activeNodeId}, 수신=${data.node_id}`,
          );
          return;
        }

        // risk_score가 없으면 무시
        if (data.risk_score === undefined || data.risk_score === null) {
          console.warn("risk_score가 없는 메시지입니다:", data);
          return;
        }

        const newScore = Number(data.risk_score);

        // 숫자로 변환 불가능하면 무시
        if (Number.isNaN(newScore)) {
          console.warn("risk_score가 숫자가 아닙니다:", data.risk_score);
          return;
        }

        console.log(`📈 [${activeNodeId}] 그래프 업데이트:`, newScore);
        updateGraph(newScore);
      } catch (e) {
        console.error("데이터 파싱 에러:", e);
        console.error("문제가 된 원본 데이터:", event.data);
      }
    };

    socket.onerror = (error) => {
      console.error(`❌ [${activeNodeId}] 웹소켓 에러:`, error);
    };

    socket.onclose = (event) => {
      console.warn(
        `⚠️ [${activeNodeId}] 웹소켓 종료`,
        "code:",
        event.code,
        "reason:",
        event.reason,
      );
    };

    return () => {
      socket.close();
    };
  }, [activeNodeId, bed.bed_id]);

  // 테스트용 CSI 바이너리 파일을 백엔드 /csi/raw로 전송
  const handleSendTestCSI = async () => {
    try {
      const fileRes = await fetch("/csi_test_packet_280bytes.bin");

      if (!fileRes.ok) {
        console.error("테스트 CSI 파일을 찾지 못했습니다.");
        alert(
          "public 폴더에 csi_test_packet_280bytes.bin 파일이 있는지 확인하세요.",
        );
        return;
      }

      const arrayBuffer = await fileRes.arrayBuffer();

      console.log(`🚀 [${bed.bed_id}] 백엔드로 데이터 전송 중...`);
      console.log("현재 카드 node_id:", activeNodeId);
      console.log("전송 파일 크기:", arrayBuffer.byteLength);

      const apiRes = await fetch(`${API_BASE}/csi/raw`, {
        method: "POST",
        headers: { "Content-Type": "application/octet-stream" },
        body: arrayBuffer,
      });

      const resultText = await apiRes.text();

      if (!apiRes.ok) {
        console.error("CSI 전송 실패:", apiRes.status, resultText);
        alert(`CSI 전송 실패: ${apiRes.status}`);
        return;
      }

      console.log("✅ 백엔드 전송 성공:", resultText);
      console.log(
        "cnn_worker가 실행 중이면 곧 WebSocket으로 risk_score가 들어와야 합니다.",
      );
    } catch (err) {
      console.error("CSI 전송 중 오류:", err);
    }
  };

  const isWarning = riskScore >= 0.7;

  const graphPath = history
    .map((val, i) => {
      const x = (i / (history.length - 1)) * 100;
      const y = 20 - val * 20;

      return `${i === 0 ? "M" : "L"} ${x},${y}`;
    })
    .join(" ");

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
                className={`w-2 h-2 rounded-full ${
                  isWarning ? "bg-red-500 animate-ping" : "bg-green-500"
                }`}
              />
              <h3 className="font-bold text-lg text-white">{bed.bed_id}</h3>
            </div>

            <p className="text-gray-400 text-sm">
              {bed.nickname} ({bed.age}세)
            </p>

            <p className="text-[10px] text-gray-500 mt-1 uppercase tracking-widest">
              ID: {activeNodeId || "node_id 없음"}
            </p>
          </div>

          <button
            onClick={handleSendTestCSI}
            className="p-2 bg-gray-800 hover:bg-blue-600 rounded-lg transition-colors group"
            title="테스트 CSI 전송"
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
              className={`text-4xl font-black tracking-tighter ${
                isWarning ? "text-red-500" : "text-green-400"
              }`}
            >
              {riskScore.toFixed(2)}
            </span>
          </div>

          <div className="w-32 h-12">
            <svg
              viewBox="0 0 100 20"
              className="w-full h-full"
              preserveAspectRatio="none"
            >
              <path
                d={graphPath}
                fill="none"
                stroke={isWarning ? "#ef4444" : "#4ade80"}
                strokeWidth="2"
                className="transition-all duration-300"
              />
            </svg>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3 mt-auto">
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
