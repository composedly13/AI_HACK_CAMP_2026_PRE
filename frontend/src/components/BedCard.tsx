import { FiActivity } from "react-icons/fi";
import { FaThermometerHalf, FaTint, FaWind } from "react-icons/fa";

interface BedData {
  id: number;
  bed_id: string;
  nickname: string;
  age: number;
  disease: string;
}

interface BedCardProps {
  bed: BedData;
  isWarning: boolean;
}

const BedCard = ({ bed, isWarning }: BedCardProps) => {
  const statusColor = isWarning ? "text-red-500" : "text-green-500";
  const borderColor = isWarning
    ? "border-red-500/30 shadow-[0_0_15px_rgba(234,179,8,0.1)]"
    : "border-green-500/30 shadow-[0_0_15px_rgba(34,197,94,0.1)]";
  const statusText = isWarning ? "위험" : "정상";

  return (
    <div
      className={`bg-[#151821] rounded-xl p-5 border ${borderColor} flex flex-col`}
    >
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

      <div className="mb-6">
        <h2 className="text-xl font-bold mb-1">
          {bed.nickname}{" "}
          <span className="text-gray-400 text-sm font-normal">
            ({bed.age}세)
          </span>
        </h2>
        <p className="text-gray-400 text-sm truncate">{bed.disease}</p>
      </div>

      <div className="mb-6">
        <div className="flex items-center text-gray-400 text-xs mb-2">
          <FiActivity className="mr-1" /> 위험도 지표
          <span
            className={`ml-auto font-bold text-lg ${isWarning ? "text-yellow-500" : "text-green-500"}`}
          >
            {isWarning ? "106" : "67"}{" "}
            <span className="text-xs font-normal text-gray-500">위험도</span>
          </span>
        </div>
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

      <div className="grid grid-cols-3 gap-2 mt-auto">
        <div className="bg-[#0B0E14] rounded-lg p-2 text-center flex flex-col items-center justify-center">
          <FaThermometerHalf className="text-orange-400 mb-1" size={14} />
          <span className="font-bold text-sm">
            {isWarning ? "37.8°" : "36.5°"}
          </span>
          <span className="text-[10px] text-gray-500">체온</span>
        </div>
        <div className="bg-[#0B0E14] rounded-lg p-2 text-center flex flex-col items-center justify-center">
          <FaTint className="text-blue-400 mb-1" size={14} />
          <span className="font-bold text-sm">{isWarning ? "92%" : "98%"}</span>
          <span className="text-[10px] text-gray-500">산소포화도</span>
        </div>
        <div className="bg-[#0B0E14] rounded-lg p-2 text-center flex flex-col items-center justify-center">
          <FaWind className="text-purple-400 mb-1" size={14} />
          <span className="font-bold text-sm">{isWarning ? "22" : "16"}</span>
          <span className="text-[10px] text-gray-500">호흡수</span>
        </div>
      </div>
    </div>
  );
};

export default BedCard;
