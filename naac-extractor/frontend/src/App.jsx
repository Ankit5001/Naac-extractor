import React, { useState, useEffect } from "react";

export default function App() {
  const [file, setFile] = useState(null);
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [timeTaken, setTimeTaken] = useState(null);
  const [predictedTime, setPredictedTime] = useState(10); // default prediction in seconds
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    let timer;
    if (loading) {
      setElapsed(0);
      timer = setInterval(() => {
        setElapsed((prev) => prev + 1);
      }, 1000);
    }
    return () => clearInterval(timer);
  }, [loading]);

  const handleFileChange = (e) => {
    setFile(e.target.files[0]);
  };

  const handleUpload = async () => {
    if (!file) return;
    setLoading(true);
    setData(null);
    setTimeTaken(null);

    const startTime = Date.now();

    const formData = new FormData();
    formData.append("file", file);

    try {
      // Adjust prediction based on file size (simple heuristic)
      const est = Math.max(5, Math.min(60, Math.ceil(file.size / 50000)));
      setPredictedTime(est);

      const res = await fetch("http://localhost:8000/upload_pdf", {
        method: "POST",
        body: formData,
      });
      const result = await res.json();
      setData(result.data);
    } catch (err) {
      console.error(err);
    } finally {
      const endTime = Date.now();
      setTimeTaken(((endTime - startTime) / 1000).toFixed(2));
      setLoading(false);
    }
  };

  const progressPercent = Math.min(100, (elapsed / predictedTime) * 100);

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-purple-100 flex items-center justify-center p-4">
      <div className="bg-white shadow-2xl rounded-2xl p-8 w-full max-w-2xl">
        <h1 className="text-3xl font-bold text-center mb-6 text-purple-700 flex items-center justify-center gap-2">
          📄 NAAC Data Extractor
        </h1>

        <div className="border-2 border-dashed border-purple-400 p-6 rounded-xl text-center">
          <input
            type="file"
            accept="application/pdf"
            onChange={handleFileChange}
            className="mb-4"
          />

          <button
            onClick={handleUpload}
            disabled={loading}
            className={`px-6 py-3 rounded-lg shadow text-white transition duration-300 ${
              loading
                ? "bg-gray-400 cursor-not-allowed"
                : "bg-purple-600 hover:bg-purple-700"
            }`}
          >
            {loading ? "Extracting..." : "Extract Data"}
          </button>

          {/* Loading + predicted time */}
          {loading && (
            <div className="mt-4 w-full bg-gray-200 rounded-full h-3 overflow-hidden relative">
              <div
                className="bg-purple-500 h-3 transition-all duration-500 ease-linear"
                style={{ width: `${progressPercent}%` }}
              ></div>
            </div>
          )}
          {loading && (
            <p className="mt-2 text-sm text-gray-500">
              ⏳ Estimated time left: {Math.max(0, predictedTime - elapsed)}s
            </p>
          )}
        </div>

        {/* Show completion time */}
        {timeTaken && (
          <p className="mt-4 text-center text-gray-600">
            ✅ Extraction completed in{" "}
            <span className="font-semibold">{timeTaken}</span> seconds
          </p>
        )}

        {data && data.length > 0 && (
          <div className="mt-6 bg-gray-50 p-4 rounded-xl overflow-x-auto">
            <table className="min-w-full border border-gray-200">
              <thead>
                <tr className="bg-purple-100">
                  {Object.keys(data[0]).map((key) => (
                    <th key={key} className="p-2 border border-gray-200 text-left">
                      {key}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {data.map((row, idx) => (
                  <tr key={idx} className="hover:bg-purple-50">
                    {Object.values(row).map((val, i) => (
                      <td key={i} className="p-2 border border-gray-200">
                        {val || "NA"}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
