import { useState, useEffect } from "react";
import { FiRefreshCw, FiSearch, FiBell, FiActivity } from "react-icons/fi";
import { FaThermometerHalf, FaTint, FaWind } from "react-icons/fa";

// 백엔드에서 받아오는 데이터 타입 정의
interface BedData {
  id: number;
  bed_id: string;
  nickname: string;
  age: number;
  disease: string;
}

function App() {
  const [beds, setBeds] = useState<BedData[]>([]);
  const [isRefreshing, setIsRefreshing] = useState(false);
  const [lastUpdated, setLastUpdated] = useState<string>("업데이트 전");

  // 백엔드에서 데이터 가져오는 함수
  const fetchBeds = async () => {
    setIsRefreshing(true);
    try {
      const response = await fetch("/api/beds");
      if (response.ok) {
        const data = await response.json();
        setBeds(data.beds || []);

        // 현재 시간을 '오전/오후 HH:MM:SS' 형태로 저장
        const now = new Date();
        setLastUpdated(now.toLocaleTimeString("ko-KR"));
      } else {
        console.error("서버 에러:", response.status);
      }
    } catch (error) {
      console.error("연결 실패:", error);
    } finally {
      // 애니메이션을 위해 0.5초 대기 후 새로고침 상태 해제
      setTimeout(() => setIsRefreshing(false), 500);
    }
  };

  const addBed = async () => {
    // 1. 등록할 침대 데이터 준비 (실제로는 입력창에서 받겠지만, 우선 랜덤하게 생성!)
    const newBed = {
      bed_id: `B-${Math.floor(Math.random() * 1000)}`, // 중복 방지를 위한 랜덤 ID
      patient_name: "신규 환자",
      status: "available",
    };

    try {
      // 2. POST 요청 보내기
      const response = await fetch("/api/beds", {
        method: "POST",
        headers: {
          "Content-Type": "application/json", // "지금 보내는 건 JSON 데이터야!"라고 알려줌
        },
        body: JSON.stringify(newBed), // 자바스크립트 객체를 문자열로 바꿔서 상자에 담기
      });

      if (response.ok) {
        alert("새 침대가 성공적으로 등록되었습니다!");
        await fetchBeds(); // 3. 등록 성공 후 목록을 다시 불러와서 화면 갱신하기
      } else if (response.status === 409) {
        alert("이미 존재하는 침대 ID입니다.");
      }
    } catch (error) {
      console.error("등록 실패:", error);
    }
  };

  // 앱이 처음 켜질 때 자동으로 한 번 데이터 불러오기
  useEffect(() => {
    const loadData = async () => {
      await fetchBeds();
    };

    loadData();
  }, []);

  return (
    <div className="min-h-screen bg-[#0B0E14] text-white p-8 font-sans">
      {/* 🔹 상단 헤더 영역 */}
      <header className="flex justify-between items-center mb-8">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">
            환자 모니터링 대시보드
          </h1>
          <p className="text-gray-400 text-sm mt-1">2026년 5월 8일 금요일</p>
        </div>

        <div className="flex items-center space-x-4">
          <div className="relative">
            <FiSearch className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-500" />
            <input
              type="text"
              placeholder="환자 검색..."
              className="bg-[#151821] border border-gray-700 text-sm rounded-full pl-10 pr-4 py-2 focus:outline-none focus:border-blue-500 transition"
            />
          </div>

          <div className="flex items-center space-x-2 text-sm text-green-400 bg-[#151821] px-4 py-2 rounded-full border border-gray-700">
            <span className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></span>
            <span>최근 업데이트: {lastUpdated}</span>
          </div>

          {/* 상단 버튼 영역 예시 */}
          <div className="flex gap-2">
            <button
              onClick={addBed}
              className="px-4 py-2 bg-green-500 text-white rounded hover:bg-green-600 transition font-bold"
            >
              + 침대 추가
            </button>
          </div>

          {/* ✨ 요청하신 새로고침 버튼 (클릭 시 fetchBeds 실행) */}
          <button
            onClick={fetchBeds}
            className={`p-2 bg-[#151821] rounded-full border border-gray-700 hover:bg-gray-700 transition ${isRefreshing ? "animate-spin" : ""}`}
          >
            <FiRefreshCw className="text-gray-300" />
          </button>

          <button className="p-2 bg-[#151821] rounded-full border border-gray-700 hover:bg-gray-700 transition relative">
            <FiBell className="text-gray-300" />
            <span className="absolute top-0 right-0 w-2 h-2 bg-red-500 rounded-full"></span>
          </button>
        </div>
      </header>

      {/* 🔹 요약 통계 영역 */}
      <div className="flex space-x-4 mb-8">
        <div className="bg-[#151821] border border-gray-700 rounded-lg px-6 py-3 flex items-center justify-between min-w-[120px]">
          <span className="text-gray-400 text-sm">전체 환자</span>
          <span className="text-xl font-bold">{beds.length}명</span>
        </div>
        {/* 임시 하드코딩 통계 */}
        <div className="bg-[#151821] border border-green-900/50 rounded-lg px-6 py-3 flex items-center justify-between min-w-[120px]">
          <span className="text-green-500 text-sm flex items-center gap-2">
            <span className="w-2 h-2 bg-green-500 rounded-full"></span>정상
          </span>
          <span className="text-xl font-bold">
            {beds.length > 0 ? beds.length - 1 : 0}명
          </span>
        </div>
        <div className="bg-[#010101] border border-red-900/50 rounded-lg px-6 py-3 flex items-center justify-between min-w-[120px]">
          <span className="text-red-500 text-sm flex items-center gap-2">
            <span className="w-2 h-2 bg-red-500 rounded-full"></span>위험
          </span>
          <span className="text-xl font-bold">{beds.length > 0 ? 1 : 0}명</span>
        </div>
      </div>

      {/* 🔹 카드 그리드 영역 */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-6">
        {beds.length > 0 ? (
          beds.map((bed, index) => {
            // UI 테스트용 임시 로직: 첫 번째 데이터를 제외하고는 '정상' 처리
            const isWarning = index === 1;
            const statusColor = isWarning ? "text-red-500" : "text-green-500";
            const borderColor = isWarning
              ? "border-red-500/30 shadow-[0_0_15px_rgba(234,179,8,0.1)]"
              : "border-green-500/30 shadow-[0_0_15px_rgba(34,197,94,0.1)]";
            const statusText = isWarning ? "위험" : "정상";

            return (
              <div
                key={bed.id}
                className={`bg-[#151821] rounded-xl p-5 border ${borderColor} flex flex-col`}
              >
                {/* 카드 상단 (병상 번호 및 상태) */}
                <div className="flex justify-between items-center mb-4">
                  <div className={`flex items-center space-x-2 ${statusColor}`}>
                    <span className="w-2 h-2 rounded-full bg-current"></span>
                    <span className="font-semibold tracking-wider text-sm">
                      병상 {bed.bed_id}
                    </span>
                  </div>
                  <span
                    className={`px-3 py-1 rounded-full text-xs border ${isWarning ? "border-yellow-500 text-yellow-500" : "border-green-500 text-green-500"}`}
                  >
                    {statusText}
                  </span>
                </div>

                {/* 환자 기본 정보 */}
                <div className="mb-6">
                  <h2 className="text-xl font-bold mb-1">
                    {bed.nickname}{" "}
                    <span className="text-gray-400 text-sm font-normal">
                      ({bed.age}세)
                    </span>
                  </h2>
                  <p className="text-gray-400 text-sm truncate">
                    {bed.disease}
                  </p>
                </div>

                {/* 심박수 (임시 하드코딩) */}
                <div className="mb-6">
                  <div className="flex items-center text-gray-400 text-xs mb-2">
                    <FiActivity className="mr-1" /> 심박수
                    <span
                      className={`ml-auto font-bold text-lg ${isWarning ? "text-yellow-500" : "text-green-500"}`}
                    >
                      {isWarning ? "106" : "67"}{" "}
                      <span className="text-xs font-normal text-gray-500">
                        bpm
                      </span>
                    </span>
                  </div>
                  {/* 심전도 파형 가짜 이미지/SVG 대체 (CSS 지그재그 라인) */}
                  <div className="h-8 w-full border-b border-gray-700 flex items-end">
                    <svg
                      viewBox="0 0 100 20"
                      className={`w-full h-full stroke-current ${statusColor}`}
                      fill="none"
                      strokeWidth="2"
                      preserveAspectRatio="none"
                    >
                      {isWarning ? (
                        <path d="M0,10 L10,10 L15,0 L20,20 L25,5 L30,15 L35,10 L100,10" />
                      ) : (
                        <path d="M0,10 L20,10 L25,5 L30,15 L35,10 L100,10" />
                      )}
                    </svg>
                  </div>
                </div>

                {/* 하단 바이탈 사인 박스들 (임시 하드코딩) */}
                <div className="grid grid-cols-3 gap-2 mt-auto">
                  <div className="bg-[#0B0E14] rounded-lg p-2 text-center flex flex-col items-center justify-center">
                    <FaThermometerHalf
                      className="text-orange-400 mb-1"
                      size={14}
                    />
                    <span className="font-bold text-sm">
                      {isWarning ? "37.8°" : "36.5°"}
                    </span>
                    <span className="text-[10px] text-gray-500">체온</span>
                  </div>
                  <div className="bg-[#0B0E14] rounded-lg p-2 text-center flex flex-col items-center justify-center">
                    <FaTint className="text-blue-400 mb-1" size={14} />
                    <span className="font-bold text-sm">
                      {isWarning ? "92%" : "98%"}
                    </span>
                    <span className="text-[10px] text-gray-500">
                      산소포화도
                    </span>
                  </div>
                  <div className="bg-[#0B0E14] rounded-lg p-2 text-center flex flex-col items-center justify-center">
                    <FaWind className="text-purple-400 mb-1" size={14} />
                    <span className="font-bold text-sm">
                      {isWarning ? "22" : "16"}
                    </span>
                    <span className="text-[10px] text-gray-500">호흡수</span>
                  </div>
                </div>
              </div>
            );
          })
        ) : (
          <div className="col-span-full flex flex-col items-center justify-center py-20 text-gray-500">
            <FiActivity size={48} className="mb-4 opacity-20" />
            <p>
              등록된 병상 데이터가 없습니다. 백엔드(Swagger)에서 데이터를 추가해
              주세요.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

export default App;
