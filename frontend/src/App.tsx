import { useState } from "react";

function App() {
  const [beds, setBeds] = useState<any[]>([]);
  const [message, setMessage] = useState("데이터를 불러오기 전입니다.");

  const fetchBeds = async () => {
    try {
      setMessage("데이터 가져오는 중...");
      const response = await fetch("/api/beds");

      if (response.ok) {
        const data = await response.json();
        console.log("받아온 데이터:", data);

        // 중요: data가 아니라 data.beds를 가져와야 합니다!
        const bedsList = data.beds || [];
        setBeds(bedsList);
        setMessage(`🎉 성공! ${bedsList.length}개의 데이터를 찾았습니다.`);
      } else {
        setMessage(`서버 에러: ${response.status}`);
      }
    } catch (error) {
      console.error(error);
      setMessage("🚨 백엔드 연결 실패!");
    }
  };

  return (
    <div
      style={{
        padding: "40px",
        fontFamily: "sans-serif",
        maxWidth: "800px",
        margin: "0 auto",
      }}
    >
      <h1>🏥 병상 관리 시스템 (Beds List)</h1>

      <button
        onClick={fetchBeds}
        style={{
          padding: "10px 20px",
          backgroundColor: "#4CAF50",
          color: "white",
          border: "none",
          borderRadius: "5px",
          cursor: "pointer",
          fontSize: "16px",
          marginBottom: "10px",
        }}
      >
        데이터 불러오기 🔄
      </button>

      <p style={{ color: "#666" }}>{message}</p>

      <hr style={{ margin: "20px 0" }} />

      <div style={{ display: "grid", gap: "15px" }}>
        {beds.length > 0 ? (
          beds.map((bed) => (
            <div
              key={bed.id}
              style={{
                padding: "20px",
                border: "1px solid #eee",
                borderRadius: "12px",
                backgroundColor: "#fff",
                boxShadow: "0 2px 4px rgba(0,0,0,0.05)",
              }}
            >
              <div
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  marginBottom: "10px",
                }}
              >
                <span style={{ fontWeight: "bold", color: "#2c3e50" }}>
                  🛏️ 병상 ID: {bed.bed_id}
                </span>
                <span style={{ color: "#95a5a6" }}># {bed.id}</span>
              </div>
              <div style={{ fontSize: "15px", color: "#34495e" }}>
                <p>
                  <strong>환자 별명:</strong> {bed.nickname}
                </p>
                <p>
                  <strong>나이:</strong> {bed.age}세
                </p>
                <p>
                  <strong>주요 질환:</strong> {bed.disease}
                </p>
              </div>
            </div>
          ))
        ) : (
          <p style={{ textAlign: "center", color: "#999", marginTop: "30px" }}>
            표시할 데이터가 없습니다. 버튼을 눌러주세요.
          </p>
        )}
      </div>
    </div>
  );
}

export default App;
