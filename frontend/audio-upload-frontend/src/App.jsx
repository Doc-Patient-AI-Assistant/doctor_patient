import React, { useState } from "react";

function App() {
  const [file, setFile] = useState(null);
  const [result, setResult] = useState(null);
  const [status, setStatus] = useState("");

  const uploadAudio = async () => {
    if (!file) {
      alert("Please select an audio file");
      return;
    }

    const formData = new FormData();
    formData.append("file", file);

    try {
      setStatus("Uploading...");

      const response = await fetch("http://localhost:8000/upload-audio", {
        method: "POST",
        body: formData,
      });

      const data = await response.json();
      setResult(data);

      setStatus("Processing… Please wait 1–2 minutes");

    } catch (err) {
      console.error(err);
      alert("Upload failed");
      setStatus("");
    }
  };

  return (
    <div style={{ padding: "40px", fontFamily: "Arial" }}>
      <h2>Doctor–Patient Audio Upload</h2>

      <input
        type="file"
        accept="audio/*"
        onChange={(e) => setFile(e.target.files[0])}
      />

      <br /><br />

      <button onClick={uploadAudio}>Upload Audio</button>

      {status && <p>{status}</p>}

      {/* 🔍 Backend Response (debug/info) */}
      {result && (
        <pre style={{ marginTop: "20px", background: "#f4f4f4", padding: "12px" }}>
          {JSON.stringify(result, null, 2)}
        </pre>
      )}

      {/* 📄 PDF DOWNLOAD */}
      {result?.audio_name && (
        <a
          href={`http://localhost:8000/download-pdf/${result.audio_name}`}
          target="_blank"
          rel="noopener noreferrer"
          style={{
            display: "inline-block",
            marginTop: "20px",
            padding: "12px 18px",
            backgroundColor: "#4CAF50",
            color: "white",
            textDecoration: "none",
            borderRadius: "6px",
            fontWeight: "bold",
          }}
        >
          📄 Download Summary PDF
        </a>
      )}
    </div>
  );
}

export default App;
