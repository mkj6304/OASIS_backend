// src/modules/OtolithImageAnalyzer.js
import React, { useState, useRef } from "react";
import axios from "axios";
import "./MetadataTaggerModule.css"; // using the same visual style as metadata tagger

const DEFAULT_API_BASE = process.env.REACT_APP_API_BASE || "http://localhost:8003";

function ConfidenceBar({ confidence }) {
  const pct = Math.round(confidence * 100);
  const color = confidence >= 0.8 ? "#16a34a" : confidence >= 0.5 ? "#f59e0b" : "#ef4444";
  return (
    <div style={{ width: "100%" }}>
      <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12 }}>
        <span>Confidence</span>
        <span>{pct}%</span>
      </div>
      <div style={{ height: 10, borderRadius: 6, background: "rgba(255,255,255,0.06)", marginTop: 6 }}>
        <div style={{ width: `${pct}%`, height: "100%", borderRadius: 6, background: color }} />
      </div>
    </div>
  );
}

const OtolithImageAnalyzer = ({ apiBase = DEFAULT_API_BASE }) => {
  const [file, setFile] = useState(null);
  const [pasteBase64, setPasteBase64] = useState("");
  const [includeEdna, setIncludeEdna] = useState(true);
  const [includeMorphology, setIncludeMorphology] = useState(true);
  const [confidenceThreshold, setConfidenceThreshold] = useState(0.0);
  const [topK, setTopK] = useState(5);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [health, setHealth] = useState(null);
  const inputRef = useRef();

  const checkHealth = async () => {
    setError(null);
    try {
      const r = await axios.get(`${apiBase}/api/v1/health`);
      setHealth(r.data);
    } catch (e) {
      setHealth(null);
      setError("Health check failed: " + (e?.response?.data?.detail || e.message));
    }
  };

  const handleFileChange = (ev) => {
    setFile(ev.target.files?.[0] ?? null);
    setPasteBase64("");
    setResult(null);
    setError(null);
  };

  const handleUploadFile = async () => {
    if (!file) {
      setError("Choose a file first.");
      return;
    }
    setError(null);
    setResult(null);
    setLoading(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const resp = await axios.post(`${apiBase}/api/v1/analyze/upload`, fd, {
        headers: { "Content-Type": "multipart/form-data" },
        timeout: 120000,
      });
      setResult(resp.data);
    } catch (e) {
      console.error(e);
      setError(e?.response?.data?.detail || e.message || "Upload failed");
    } finally {
      setLoading(false);
    }
  };

  const fileToBase64 = (f) => new Promise((res, rej) => {
    const reader = new FileReader();
    reader.onload = () => res(reader.result.split(",")[1]); // return only payload, not data:...
    reader.onerror = rej;
    reader.readAsDataURL(f);
  });

  const handleSubmitBase64 = async () => {
    setError(null);
    setResult(null);

    let image_base64 = pasteBase64.trim();
    try {
      if (!image_base64 && file) {
        // convert file to base64 automatically if file provided and paste empty
        image_base64 = await fileToBase64(file);
      }
    } catch (e) {
      setError("Failed to read file as base64: " + e.message);
      return;
    }

    if (!image_base64) {
      setError("No image supplied (paste base64 or choose a file).");
      return;
    }

    setLoading(true);
    try {
      const body = {
        image_base64,
        include_edna: includeEdna,
        include_morphology: includeMorphology,
        confidence_threshold: Number(confidenceThreshold),
        top_k: Number(topK),
      };
      const resp = await axios.post(`${apiBase}/api/v1/analyze`, body, { timeout: 120000 });
      setResult(resp.data);
    } catch (e) {
      console.error(e);
      setError(e?.response?.data?.detail || e.message || "Analysis failed");
    } finally {
      setLoading(false);
    }
  };

  const openSpeciesInfo = async (name) => {
    // open species info endpoint in new tab (if exists) or fetch and show
    const url = `${apiBase}/api/v1/species/${encodeURIComponent(name)}`;
    window.open(url, "_blank");
  };

  return (
    <div className="meta-layout" style={{ gap: 12 }}>
      <section className="meta-panel meta-left" style={{ minWidth: 320 }}>
        <h3 className="meta-title">Otolith Image Analyzer</h3>
        <p className="meta-text">
          Upload an otolith image or paste its base64 payload. The backend will run the classifier and return species
          identification plus linked taxonomy, eDNA and metadata.
        </p>

        <div className="meta-field">
          <label>Choose image (jpg/png)</label>
          <input ref={inputRef} type="file" accept="image/*" onChange={handleFileChange} />
        </div>

        <div className="meta-field">
          <label>Or paste base64 image (payload only)</label>
          <textarea
            rows={4}
            value={pasteBase64}
            onChange={(e) => setPasteBase64(e.target.value)}
            placeholder="iVBORw0KGgoAAAANS..."
            style={{ width: "100%", borderRadius: 6, padding: 8, fontFamily: "monospace", fontSize: 13 }}
          />
        </div>

        <div className="meta-field" style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <label style={{ display: "flex", gap: 6, alignItems: "center" }}>
            <input type="checkbox" checked={includeEdna} onChange={(e) => setIncludeEdna(e.target.checked)} />
            Include eDNA
          </label>
          <label style={{ display: "flex", gap: 6, alignItems: "center" }}>
            <input type="checkbox" checked={includeMorphology} onChange={(e) => setIncludeMorphology(e.target.checked)} />
            Include Morphology
          </label>
        </div>

        <div className="meta-field" style={{ display: "flex", gap: 8 }}>
          <label style={{ flex: 1 }}>
            Confidence threshold (0-1)
            <input type="number" min="0" max="1" step="0.05" value={confidenceThreshold} onChange={(e) => setConfidenceThreshold(e.target.value)} />
          </label>
          <label style={{ width: 120 }}>
            Top-k
            <input type="number" min="1" max="10" step="1" value={topK} onChange={(e) => setTopK(e.target.value)} />
          </label>
        </div>

        {error && <div className="meta-note" style={{ color: "#ef4444" }}>{error}</div>}

        <div style={{ display: "flex", gap: 8, marginTop: 8, flexWrap: "wrap" }}>
          <button className="meta-btn" onClick={handleUploadFile} disabled={loading || !file}>
            {loading ? "Processing…" : "Upload & Analyze (multipart)"}
          </button>
          <button className="meta-btn" onClick={handleSubmitBase64} disabled={loading}>
            {loading ? "Analyzing…" : "Analyze (base64 JSON)"}
          </button>
          <button className="meta-btn" onClick={checkHealth} style={{ background: "transparent" }}>
            Check API Health
          </button>
        </div>

        {health && (
          <div style={{ marginTop: 10, fontSize: 13 }} className="meta-note">
            <div>Status: {health.status}</div>
            <div>Model loaded: {String(health.model_loaded)}</div>
            <div>Device: {health.device ?? "unknown"}</div>
          </div>
        )}
      </section>

      <section className="meta-panel meta-right" style={{ minWidth: 460 }}>
        <h3 className="meta-title">Results</h3>

        {!result ? (
          <div className="meta-text">No result yet — run an analysis to see species predictions & integrated data.</div>
        ) : (
          <div style={{ display: "grid", gap: 12 }}>
            <div style={{ display: "flex", gap: 12, alignItems: "flex-start" }}>
              <div style={{ flex: "0 0 220px" }}>
                {/* show first otolith image if returned or local preview */}
                {result.otolith_images && result.otolith_images.length > 0 ? (
                  <img src={result.otolith_images[0].image_url} alt="otolith" style={{ width: "100%", borderRadius: 8 }} />
                ) : file ? (
                  <img src={URL.createObjectURL(file)} alt="preview" style={{ width: "100%", borderRadius: 8 }} />
                ) : (
                  <div style={{ width: "100%", height: 160, borderRadius: 8, background: "rgba(255,255,255,0.02)", display: "flex", alignItems: "center", justifyContent: "center" }}>
                    No image preview
                  </div>
                )}
              </div>

              <div style={{ flex: 1 }}>
                <h4 style={{ margin: 0 }}>{result.prediction?.scientific_name ?? "Unknown"}</h4>
                <div style={{ color: "#6b7280", marginTop: 6 }}>
                  {result.prediction?.confidence ? `Confidence: ${(result.prediction.confidence * 100).toFixed(1)}%` : ""}
                </div>

                {result.prediction?.confidence !== undefined && (
                  <div style={{ marginTop: 10 }}>
                    <ConfidenceBar confidence={result.prediction.confidence} />
                  </div>
                )}

                <div style={{ marginTop: 12 }}>
                  <strong>Top predictions</strong>
                  <div style={{ display: "flex", flexDirection: "column", gap: 8, marginTop: 8 }}>
                    {(result.prediction?.top_5_predictions || []).map((p, i) => (
                      <div key={i} style={{ display: "flex", gap: 12, alignItems: "center", justifyContent: "space-between" }}>
                        <div>
                          <div style={{ fontWeight: 600 }}>{p.scientific_name}</div>
                          <div style={{ fontSize: 12, color: "#6b7280" }}>id: {p.species_id}</div>
                        </div>
                        <div style={{ width: 180 }}>
                          <ConfidenceBar confidence={p.confidence} />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <div style={{ marginTop: 12 }}>
                  <button className="meta-btn" onClick={() => openSpeciesInfo(result.prediction?.scientific_name || "")}>
                    Open species info
                  </button>
                </div>
              </div>
            </div>

            {/* taxonomy */}
            <div style={{ borderRadius: 8, padding: 12, background: "rgba(255,255,255,0.02)" }}>
              <h4 style={{ marginTop: 0 }}>Taxonomy</h4>
              {result.taxonomy && Object.keys(result.taxonomy).length > 0 ? (
                <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
                  {Object.entries(result.taxonomy).map(([k, v]) => (
                    <div key={k} style={{ minWidth: 140 }}>
                      <div style={{ fontSize: 12, color: "#6b7280" }}>{k}</div>
                      <div style={{ fontWeight: 600 }}>{v || "-"}</div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="meta-note">No taxonomy returned.</div>
              )}
            </div>

            {/* eDNA */}
            <div style={{ borderRadius: 8, padding: 12, background: "rgba(255,255,255,0.02)" }}>
              <h4 style={{ marginTop: 0 }}>eDNA</h4>
              {result.edna ? (
                <div>
                  <div>Sequences available: {String(result.edna.sequences_available)}</div>
                  <div>Sequence count: {result.edna.sequence_count ?? 0}</div>
                  <div style={{ marginTop: 8 }}>
                    {(result.edna.sequences || []).length === 0 ? (
                      <div className="meta-note">No sequences returned</div>
                    ) : (
                      (result.edna.sequences || []).map((s, i) => (
                        <div key={i} style={{ marginBottom: 8 }}>
                          <div style={{ fontSize: 12, color: "#6b7280" }}>{s.header}</div>
                          <div style={{ fontFamily: "monospace", fontSize: 12, marginTop: 4 }}>{s.sequence}</div>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              ) : (
                <div className="meta-note">eDNA not requested or unavailable</div>
              )}
            </div>

            {/* morphology & life history */}
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
              <div style={{ borderRadius: 8, padding: 12, background: "rgba(255,255,255,0.02)" }}>
                <h4 style={{ marginTop: 0 }}>Morphology</h4>
                {result.morphology && Object.keys(result.morphology).length > 0 ? (
                  <div style={{ display: "grid", gap: 6 }}>
                    {Object.entries(result.morphology).map(([k, v]) => (
                      <div key={k} style={{ display: "flex", justifyContent: "space-between" }}>
                        <div style={{ color: "#6b7280" }}>{k}</div>
                        <div style={{ fontWeight: 600 }}>{v ?? "-"}</div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="meta-note">Morphology data not available</div>
                )}
              </div>

              <div style={{ borderRadius: 8, padding: 12, background: "rgba(255,255,255,0.02)" }}>
                <h4 style={{ marginTop: 0 }}>Collection history / distribution</h4>
                {(result.collection_history || []).length === 0 ? (
                  <div className="meta-note">No collection events</div>
                ) : (
                  (result.collection_history || []).map((ev, i) => (
                    <div key={i} style={{ marginBottom: 8 }}>
                      <div style={{ fontWeight: 600 }}>{ev.project_code ?? ev.platform ?? "Event"}</div>
                      <div style={{ fontSize: 12, color: "#6b7280" }}>
                        {ev.collection_date ?? ""} · {ev.collection_method ?? ""}
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>

            {/* otolith images gallery */}
            <div style={{ borderRadius: 8, padding: 12, background: "rgba(255,255,255,0.02)" }}>
              <h4 style={{ marginTop: 0 }}>Linked Otolith Images</h4>
              {(result.otolith_images || []).length === 0 ? (
                <div className="meta-note">No linked otolith images</div>
              ) : (
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  {result.otolith_images.map((img, i) => (
                    <a key={i} href={img.detail_url ?? img.image_url} target="_blank" rel="noreferrer" style={{ textDecoration: "none" }}>
                      <img src={img.image_url} alt={img.otolith_id} style={{ width: 120, height: 90, objectFit: "cover", borderRadius: 6, border: "1px solid rgba(255,255,255,0.04)" }} />
                    </a>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </section>
    </div>
  );
};

export default OtolithImageAnalyzer;
