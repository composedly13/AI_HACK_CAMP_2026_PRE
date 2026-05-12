import { useState, useEffect } from "react";
// 부품들(컴포넌트) 불러오기
import Sidebar from "./components/Sidebar";
import Header from "./components/Header";
import StatsOverview from "./components/StatsOverview";
import BedCard from "./components/BedCard";

// 백엔드 데이터 타입 정의
interface BedData {
  id: number;
  bed_id: string;
  node_id: string;
  nickname: string;
  age: number;
  disease: string;
}

function App() {
  // 상태(State) 관리
  const [beds, setBeds] = useState<BedData[]>([]);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [lastUpdated, setLastUpdated] = useState<string>("업데이트 전");

  // 모달(입력창) 관련 상태
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [newBed, setNewBed] = useState({
    bed_id: "",
    node_id: "",
    nickname: "",
    age: 0,
    disease: "",
  });

  // 데이터 불러오기 함수 (fetchBeds)
  const fetchBeds = async () => {
    setIsRefreshing(true);
    try {
      const response = await fetch("/api/beds");
      if (response.ok) {
        const data = await response.json();
        setBeds(data.beds || []);
        const now = new Date();
        setLastUpdated(now.toLocaleTimeString("ko-KR"));
      }
    } catch (error) {
      console.error("연결 실패:", error);
    } finally {
      setTimeout(() => setIsRefreshing(false), 500);
    }
  };

  // 침대 추가 제출 함수
  const handleAddBedSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const response = await fetch("/api/beds", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(newBed),
      });

      if (response.ok) {
        alert("성공적으로 등록되었습니다!");
        setIsModalOpen(false);
        setNewBed({
          bed_id: "",
          node_id: "",
          nickname: "",
          age: 0,
          disease: "",
        });
        await fetchBeds();
      } else {
        alert("등록 실패! 형식을 확인해주세요.");
      }
    } catch (error) {
      console.error("에러:", error);
    }
  };

  // 앱 시작 시 실행
  useEffect(() => {
    const loadData = async () => {
      await fetchBeds();
    };
    loadData();
  }, []);

  // 🚀 환자 통계 계산 (에러 1 해결)
  // 임시로 두 번째 환자(index 1)만 위험하다고 가정
  const warningCount = beds.length > 1 ? 1 : 0;
  const normalCount = beds.length - warningCount;

  // 화면 그리기 (에러 2 해결 - 괄호 및 구조 완벽 정리)
  return (
    <div className="flex h-screen bg-[#0B0E14] text-white font-sans overflow-hidden">
      {/* 왼쪽 사이드바 */}
      <Sidebar />

      {/* 오른쪽 메인 콘텐츠 영역 */}
      <main className="flex-1 p-8 overflow-y-auto">
        <Header
          lastUpdated={lastUpdated}
          isRefreshing={isRefreshing}
          onFetchBeds={fetchBeds}
          onAddBed={() => setIsModalOpen(true)}
        />

        {/* 🚀 StatsOverview에 필요한 데이터 모두 전달 */}
        <StatsOverview
          totalBeds={beds.length}
          normalCount={normalCount}
          warningCount={warningCount}
        />

        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-6">
          {beds.length > 0 ? (
            beds.map((bed, index) => (
              <BedCard key={bed.id} bed={bed} isWarning={index === 1} />
            ))
          ) : (
            <div className="col-span-full py-20 text-center text-gray-500">
              등록된 병상이 없습니다.
            </div>
          )}
        </div>
      </main>

      {/* 입력 모달 UI */}
      {isModalOpen && (
        <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50 p-4">
          <div className="bg-[#151821] border border-gray-700 p-8 rounded-2xl w-full max-w-md">
            <h2 className="text-xl font-bold mb-6 text-green-400">
              새 병상 등록
            </h2>
            <form onSubmit={handleAddBedSubmit} className="space-y-4">
              <input
                placeholder="Bed ID (예: B-101)"
                className="w-full bg-[#0B0E14] border border-gray-700 rounded-lg px-4 py-2"
                onChange={(e) =>
                  setNewBed({ ...newBed, bed_id: e.target.value })
                }
                required
              />
              <input
                placeholder="Node ID (예: N-202)"
                className="w-full bg-[#0B0E14] border border-gray-700 rounded-lg px-4 py-2"
                onChange={(e) =>
                  setNewBed({ ...newBed, node_id: e.target.value })
                }
                required
              />
              <input
                placeholder="환자 닉네임"
                className="w-full bg-[#0B0E14] border border-gray-700 rounded-lg px-4 py-2"
                onChange={(e) =>
                  setNewBed({ ...newBed, nickname: e.target.value })
                }
                required
              />
              <input
                type="number"
                placeholder="나이"
                className="w-full bg-[#0B0E14] border border-gray-700 rounded-lg px-4 py-2"
                onChange={(e) =>
                  setNewBed({ ...newBed, age: parseInt(e.target.value) })
                }
              />
              <input
                placeholder="질환명"
                className="w-full bg-[#0B0E14] border border-gray-700 rounded-lg px-4 py-2"
                onChange={(e) =>
                  setNewBed({ ...newBed, disease: e.target.value })
                }
              />
              <div className="flex gap-3 mt-6">
                <button
                  type="button"
                  onClick={() => setIsModalOpen(false)}
                  className="flex-1 px-4 py-2 bg-gray-800 rounded-lg"
                >
                  취소
                </button>
                <button
                  type="submit"
                  className="flex-1 px-4 py-2 bg-green-500 text-black font-bold rounded-lg"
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
