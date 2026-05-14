import { useState, useEffect, useCallback } from "react";
import Sidebar from "./components/Sidebar";
import Header from "./components/Header";
import StatsOverview from "./components/StatsOverview";
import BedCard from "./components/BedCard";

export interface BedData {
  id?: number;
  bed_id: string;
  node_id: string;
  nickname: string;
  age: number;
  disease: string;
}

function App() {
  const [beds, setBeds] = useState<BedData[]>([]);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [lastUpdated, setLastUpdated] = useState<string>("업데이트 전");

  const [isModalOpen, setIsModalOpen] = useState(false);
  const [newBed, setNewBed] = useState<BedData>({
    bed_id: "",
    node_id: "",
    nickname: "",
    age: 0,
    disease: "",
  });

  // 침대 목록 불러오기
  const fetchBeds = useCallback(async () => {
    setIsRefreshing(true);
    try {
      const response = await fetch("http://localhost:8000/api/beds");
      if (response.ok) {
        const data = await response.json();
        const bedList = Array.isArray(data) ? data : data.beds || [];
        setBeds(bedList);
        setLastUpdated(new Date().toLocaleTimeString());
      } else {
        console.warn(
          "목록을 불러오는 데 실패했습니다. 상태 코드:",
          response.status,
        );
      }
    } catch (error) {
      console.error("데이터 로드 실패 (서버가 꺼져있거나 CORS 문제):", error);
    } finally {
      setIsRefreshing(false);
    }
  }, []);

  // 렌더링 충돌 방지용 setTimeout 적용
  useEffect(() => {
    const timer = setTimeout(() => {
      fetchBeds();
    }, 0);
    return () => clearTimeout(timer);
  }, [fetchBeds]);

  // 🚀 침대 등록 처리 (에러 원인 파악 기능 추가!)
  const handleAddBedSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      console.log("백엔드로 보내는 데이터:", newBed); // 디버깅용

      const response = await fetch("http://localhost:8000/api/beds", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(newBed),
      });

      if (response.ok) {
        alert("🎉 성공적으로 등록되었습니다!");
        setIsModalOpen(false);
        fetchBeds(); // 등록 후 최신화
        setNewBed({
          bed_id: "",
          node_id: "",
          nickname: "",
          age: 0,
          disease: "",
        });
      } else {
        // 🚨 백엔드가 거절했을 때 (예: 422 에러, 500 에러)
        const errorData = await response.json().catch(() => ({}));
        console.error("백엔드 거절 응답:", errorData);
        alert(
          `❌ 등록 실패! (상태 코드: ${response.status})\n\n백엔드 콘솔 창을 확인하거나 F12를 눌러 상세 에러를 확인하세요.\n이유: ${JSON.stringify(errorData)}`,
        );
      }
    } catch (error) {
      // 🚨 서버와 아예 연결이 안 될 때 (CORS 에러 등)
      console.error("네트워크/CORS 에러:", error);
      alert(
        "❌ 서버와 연결할 수 없습니다!\n\n1. 백엔드 서버가 켜져 있는지 확인\n2. 백엔드 팀원에게 '혹시 CORS 설정 열어뒀어?' 라고 물어보세요!",
      );
    }
  };

  return (
    <div className="flex min-h-screen bg-[#0B0E14] text-white font-sans">
      <Sidebar />

      <div className="flex-1 flex flex-col overflow-hidden">
        <Header
          lastUpdated={lastUpdated}
          isRefreshing={isRefreshing}
          onFetchBeds={fetchBeds}
          onAddBed={() => setIsModalOpen(true)}
        />

        <main className="flex-1 p-8 overflow-y-auto">
          <StatsOverview
            totalBeds={beds.length}
            normalCount={beds.length}
            warningCount={0}
          />

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {beds.length > 0 ? (
              beds.map((bed, index) => (
                <BedCard key={bed.id || bed.node_id || index} bed={bed} />
              ))
            ) : (
              <div className="col-span-full text-center py-20 text-gray-500 border-2 border-dashed border-gray-800 rounded-xl">
                등록된 병상이 없습니다. 상단 '+ 침대 추가' 버튼을 눌러주세요.
              </div>
            )}
          </div>
        </main>
      </div>

      {isModalOpen && (
        <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50 p-4">
          <div className="bg-[#151821] border border-gray-700 rounded-2xl w-full max-w-md p-6 shadow-2xl">
            <h2 className="text-xl font-bold mb-6">신규 병상 등록</h2>
            <form onSubmit={handleAddBedSubmit} className="space-y-4">
              <div>
                <label className="block text-xs text-gray-500 mb-1">
                  병상 번호 (예: B-101)
                </label>
                <input
                  value={newBed.bed_id}
                  className="w-full bg-[#0B0E14] border border-gray-700 rounded-lg px-4 py-2 focus:border-green-500 outline-none"
                  onChange={(e) =>
                    setNewBed({ ...newBed, bed_id: e.target.value })
                  }
                  required
                />
              </div>
              <div>
                <label className="block text-xs text-gray-500 mb-1">
                  노드 ID (백엔드와 약속된 값)
                </label>
                <input
                  value={newBed.node_id}
                  className="w-full bg-[#0B0E14] border border-gray-700 rounded-lg px-4 py-2 focus:border-green-500 outline-none"
                  onChange={(e) =>
                    setNewBed({ ...newBed, node_id: e.target.value })
                  }
                  required
                />
              </div>
              <div>
                <label className="block text-xs text-gray-500 mb-1">
                  환자명
                </label>
                <input
                  value={newBed.nickname}
                  className="w-full bg-[#0B0E14] border border-gray-700 rounded-lg px-4 py-2 focus:border-green-500 outline-none"
                  onChange={(e) =>
                    setNewBed({ ...newBed, nickname: e.target.value })
                  }
                  required
                />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs text-gray-500 mb-1">
                    나이
                  </label>
                  <input
                    type="number"
                    value={newBed.age || ""}
                    className="w-full bg-[#0B0E14] border border-gray-700 rounded-lg px-4 py-2 focus:border-green-500 outline-none"
                    onChange={(e) =>
                      setNewBed({
                        ...newBed,
                        age: parseInt(e.target.value) || 0,
                      })
                    }
                  />
                </div>
                <div>
                  <label className="block text-xs text-gray-500 mb-1">
                    질환명
                  </label>
                  <input
                    value={newBed.disease}
                    className="w-full bg-[#0B0E14] border border-gray-700 rounded-lg px-4 py-2 focus:border-green-500 outline-none"
                    onChange={(e) =>
                      setNewBed({ ...newBed, disease: e.target.value })
                    }
                  />
                </div>
              </div>
              <div className="flex gap-3 mt-8">
                <button
                  type="button"
                  onClick={() => setIsModalOpen(false)}
                  className="flex-1 px-4 py-2 bg-gray-800 rounded-lg font-bold hover:bg-gray-700 transition"
                >
                  취소
                </button>
                <button
                  type="submit"
                  className="flex-1 px-4 py-2 bg-green-500 text-black font-bold rounded-lg hover:bg-green-400 transition"
                >
                  등록하기
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
