// src/components/Sidebar.tsx
import {
  FiGrid,
  FiActivity,
  FiClipboard,
  FiFileText,
  FiUsers,
  FiPlus,
} from "react-icons/fi";
import { FaPills } from "react-icons/fa";

const Sidebar = () => {
  return (
    // w-64: 너비 고정, h-screen: 화면 꽉 차는 높이, sticky: 스크롤해도 제자리
    <aside className="w-64 bg-[#0B0E14] border-r border-gray-800 flex flex-col h-screen sticky top-0 shrink-0">
      {/* 1. 병원 로고 영역 */}
      <div className="p-6 border-b border-gray-800 flex items-center gap-3">
        <div className="w-8 h-8 bg-blue-500/20 text-blue-400 rounded-lg flex items-center justify-center">
          <FiPlus size={18} />
        </div>
        <div>
          <h1 className="font-bold text-sm">서울중앙병원</h1>
          <p className="text-xs text-gray-500">간호 모니터링 시스템</p>
        </div>
      </div>

      {/* 2. 사용자 프로필 영역 */}
      <div className="p-6 border-b border-gray-800 flex items-center gap-3">
        <div className="w-10 h-10 bg-indigo-500 rounded-full flex items-center justify-center font-bold text-white">
          김
        </div>
        <div>
          <h2 className="font-bold text-sm">김지수 수간호사</h2>
          <p className="text-xs text-gray-500">내과 병동</p>
        </div>
      </div>

      {/* 3. 메뉴 목록 영역 */}
      <div className="p-4 flex-1">
        <p className="text-xs text-gray-600 font-bold mb-4 px-2">메뉴</p>

        <ul className="space-y-1">
          {/* 활성화된 메뉴 (대시보드) */}
          <li>
            <a
              href="#"
              className="flex items-center gap-3 px-3 py-3 bg-blue-500/10 text-blue-400 rounded-xl font-medium transition"
            >
              <FiGrid size={18} />
              <span className="text-sm">대시보드</span>
            </a>
          </li>

          {/* 알림 배지가 있는 메뉴 */}
          <li>
            <a
              href="#"
              className="flex items-center gap-3 px-3 py-3 text-gray-400 hover:text-white hover:bg-gray-800/50 rounded-xl transition"
            >
              <FiActivity size={18} />
              <span className="text-sm flex-1">환자 모니터링</span>
              <span className="w-5 h-5 bg-red-500 text-white text-[10px] flex items-center justify-center rounded-full font-bold">
                2
              </span>
            </a>
          </li>

          {/* 일반 메뉴들 */}
          <li>
            <a
              href="#"
              className="flex items-center gap-3 px-3 py-3 text-gray-400 hover:text-white hover:bg-gray-800/50 rounded-xl transition"
            >
              <FiClipboard size={18} />
              <span className="text-sm">진료 기록</span>
            </a>
          </li>

          <li>
            <a
              href="#"
              className="flex items-center gap-3 px-3 py-3 text-gray-400 hover:text-white hover:bg-gray-800/50 rounded-xl transition"
            >
              <FaPills size={18} />
              <span className="text-sm flex-1">투약 관리</span>
              <span className="w-5 h-5 bg-red-500 text-white text-[10px] flex items-center justify-center rounded-full font-bold">
                5
              </span>
            </a>
          </li>

          <li>
            <a
              href="#"
              className="flex items-center gap-3 px-3 py-3 text-gray-400 hover:text-white hover:bg-gray-800/50 rounded-xl transition"
            >
              <FiFileText size={18} />
              <span className="text-sm">간호 일지</span>
            </a>
          </li>

          <li>
            <a
              href="#"
              className="flex items-center gap-3 px-3 py-3 text-gray-400 hover:text-white hover:bg-gray-800/50 rounded-xl transition"
            >
              <FiUsers size={18} />
              <span className="text-sm">의료진 목록</span>
            </a>
          </li>
        </ul>
      </div>
    </aside>
  );
};

export default Sidebar;
