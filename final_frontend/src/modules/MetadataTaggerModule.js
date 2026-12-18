// src/modules/MetadataAnalyzer.js
import React, { useState, useEffect } from "react";
import axios from "axios";
import "./MetadataTaggerModule.css"; // use the tagger visual style as requested


const DEFAULT_API_BASE = process.env.REACT_APP_API_BASE || "http://127.0.0.1:8001";

function safeGet(o, path, fallback = undefined) {
  try {
    return path.split(".").reduce((a, k) => (a && a[k] !== undefined ? a[k] : undefined), o) ?? fallback;
  } catch {
    return fallback;
  }
}

const MetadataAnalyzer = ({ apiBase = DEFAULT_API_BASE }) => {
  const [activeTab, setActiveTab] = useState("analyzer");
  const [jsonInput, setJsonInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [domains, setDomains] = useState([]);
  const [domainsLoading, setDomainsLoading] = useState(false);

  useEffect(() => {
    if (activeTab === "domains") {
      fetchDomains();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeTab]);

  const fetchDomains = async () => {
    setDomainsLoading(true);
    setError(null);
    try {
      const resp = await axios.get(`${apiBase}/domains`);
      // accept both { domains: [...] } and direct array
      const ds = resp?.data?.domains ?? resp?.data ?? [];
      setDomains(Array.isArray(ds) ? ds : []);
    } catch (err) {
      console.error("Failed to fetch domains:", err);
      setError("Failed to fetch supported domains");
      setDomains([]);
    } finally {
      setDomainsLoading(false);
    }
  };

  const handleFileUpload = (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = (e) => {
      try {
        const parsed = JSON.parse(e.target.result);
        setJsonInput(JSON.stringify(parsed, null, 2));
        setError(null);
      } catch (err) {
        setError("Invalid JSON file");
      }
    };
    reader.readAsText(file);
  };

  const handleAnalyze = async () => {
    setError(null);
    setAnalysisResult(null);
    if (!jsonInput || jsonInput.trim() === "") {
      setError("Please paste or upload metadata JSON first");
      return;
    }

    let metadata;
    try {
      metadata = JSON.parse(jsonInput);
    } catch (err) {
      setError("Invalid JSON input. Fix JSON and try again.");
      return;
    }

    setLoading(true);
    try {
      const resp = await axios.post(`${apiBase}/analyze`, { metadata });
      const data = resp?.data ?? {};
      // normalize expected fields with safe defaults
      const normalized = {
        dataset_id: data.dataset_id ?? safeGet(metadata, "dataset_id", "unknown"),
        title: data.title ?? metadata.title ?? "Untitled dataset",
        domain: data.domain ?? metadata.domain ?? "unknown",
        description: data.description ?? data.summary ?? data.note ?? "No description provided",
        processing_status: data.processing_status ?? data.status ?? "unknown",
        key_attributes: Array.isArray(data.key_attributes) ? data.key_attributes : (data.attributes ? Object.values(data.attributes) : []),
        research_applications: Array.isArray(data.research_applications) ? data.research_applications : (data.applications ?? []),
        cross_domain_relationships: data.cross_domain_relationships ?? data.relations ?? {},
        integration_potential: data.integration_potential ?? data.integration ?? "Not assessed",
        data_quality_summary: data.data_quality_summary ?? data.quality_summary ?? "Not assessed",
        recommendations: Array.isArray(data.recommendations) ? data.recommendations : (data.recs ?? []),
        generated_at: data.generated_at ?? new Date().toISOString(),
      };
      setAnalysisResult(normalized);
    } catch (err) {
      console.error("Analysis failed:", err);
      const msg = err?.response?.data?.detail || err?.response?.data?.error || err.message || "Analysis failed";
      setError(String(msg));
    } finally {
      setLoading(false);
    }
  };

  const loadSample = () => {
    const sample = {
      dataset_id: "sample-001",
      domain: "oceanographic",
      title: "Arabian Sea Survey 2024",
      spatial_coverage: { lat_min: 15.5, lat_max: 15.7, marine_zone: "Arabian Sea" },
      temporal_coverage: { start_time: "2024-01-01", end_time: "2024-12-31" },
      processing_stages: [{ stage: "standardization", status: "completed" }],
    };
    setJsonInput(JSON.stringify(sample, null, 2));
    setError(null);
  };

  return (
    <div className="meta-layout" style={{ gap: 16 }}>
      <section className="meta-panel meta-left" style={{ minWidth: 320 }}>
        <h3 className="meta-title">Metadata Analyzer</h3>
        <p className="meta-text">
          Paste or upload dataset metadata (JSON). This tool will call <code>{apiBase}/analyze</code> and show integration
          recommendations, quality checks and cross-domain relationships.
        </p>

        <div className="meta-field" style={{ marginTop: 12 }}>
          <label>Upload metadata (JSON)</label>
          <div style={{ display: "flex", gap: 8, alignItems: "center", marginTop: 8 }}>
            <label className="meta-btn" style={{ cursor: "pointer" }}>
              Upload JSON
              <input type="file" accept=".json,application/json" onChange={handleFileUpload} style={{ display: "none" }} />
            </label>
            <button className="meta-btn" type="button" onClick={loadSample}>
              Load Sample
            </button>
          </div>
        </div>

        <div className="meta-field" style={{ marginTop: 12 }}>
          <label>Metadata JSON</label>
          <textarea
            className="meta-value"
            value={jsonInput}
            onChange={(e) => setJsonInput(e.target.value)}
            placeholder="Paste your metadata JSON here..."
            rows={12}
            style={{ width: "100%", borderRadius: 8, padding: 10, fontFamily: "monospace", fontSize: 13 }}
          />
        </div>

        {error && <div className="meta-note" style={{ color: "#f97373", marginTop: 8 }}>{error}</div>}

        <div style={{ marginTop: 12 }}>
          <button className="meta-btn" onClick={handleAnalyze} disabled={loading || !jsonInput}>
            {loading ? "Analyzing…" : "Analyze Metadata"}
          </button>
        </div>

        <p className="meta-note" style={{ marginTop: 12 }}>
          Tip: use standard schemas (Darwin Core / ISO19115) for best auto-tagging and integration suggestions.
        </p>
      </section>

      <section className="meta-panel meta-right" style={{ minWidth: 420 }}>
        <h3 className="meta-title">Analysis Results</h3>
        {!analysisResult ? (
          <p className="meta-text">No analysis run yet — run analysis to view results and integration guidance.</p>
        ) : (
          <div className="meta-preview" style={{ display: "grid", gap: 12 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
              <div>
                <div style={{ fontSize: 18, fontWeight: 700 }}>{analysisResult.title}</div>
                <div style={{ marginTop: 6, color: "#6b7280" }}>{analysisResult.description}</div>
              </div>
              <div style={{ textAlign: "right" }}>
                <div className="meta-key" style={{ fontWeight: 600 }}>{analysisResult.domain}</div>
                <div style={{ marginTop: 6 }}>{analysisResult.processing_status}</div>
              </div>
            </div>

            <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
              <div style={{ flex: "1 1 260px", borderRadius: 8, padding: 12, background: "rgba(255,255,255,0.02)" }}>
                <h4 style={{ marginTop: 0 }}>Key Attributes</h4>
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  {(analysisResult.key_attributes || []).length === 0 ? <em>No attributes detected</em> :
                    (analysisResult.key_attributes || []).map((a, i) => (
                      <span key={i} className="meta-attr-chip">{a}</span>
                    ))}
                </div>
              </div>

              <div style={{ flex: "1 1 260px", borderRadius: 8, padding: 12, background: "rgba(255,255,255,0.02)" }}>
                <h4 style={{ marginTop: 0 }}>Data Quality</h4>
                <p style={{ margin: 0 }}>{analysisResult.data_quality_summary ?? "No summary provided"}</p>
              </div>

              <div style={{ flex: "1 1 260px", borderRadius: 8, padding: 12, background: "rgba(255,255,255,0.02)" }}>
                <h4 style={{ marginTop: 0 }}>Integration Potential</h4>
                <p style={{ margin: 0 }}>{analysisResult.integration_potential ?? "Not assessed"}</p>
              </div>
            </div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
              <div style={{ borderRadius: 8, padding: 12, background: "rgba(255,255,255,0.02)" }}>
                <h4 style={{ marginTop: 0 }}>Research Applications</h4>
                <ul style={{ margin: 0, paddingLeft: 18 }}>
                  {(analysisResult.research_applications || []).length === 0 ? <li>No applications suggested</li> :
                    (analysisResult.research_applications || []).map((r, i) => <li key={i}>{r}</li>)}
                </ul>
              </div>

              <div style={{ borderRadius: 8, padding: 12, background: "rgba(255,255,255,0.02)" }}>
                <h4 style={{ marginTop: 0 }}>Recommendations</h4>
                <ul style={{ margin: 0, paddingLeft: 18 }}>
                  {(analysisResult.recommendations || []).length === 0 ? <li>No recommendations</li> :
                    (analysisResult.recommendations || []).map((rec, i) => <li key={i}>{rec}</li>)}
                </ul>
              </div>
            </div>

            <div style={{ borderRadius: 8, padding: 12, background: "rgba(255,255,255,0.02)" }}>
              <h4 style={{ marginTop: 0 }}>Cross-domain relationships</h4>
              {Object.keys(analysisResult.cross_domain_relationships || {}).length === 0 ? (
                <div><em>No cross-domain relationships proposed</em></div>
              ) : (
                Object.entries(analysisResult.cross_domain_relationships || {}).map(([dom, rels], idx) => (
                  <div key={idx} style={{ marginBottom: 8 }}>
                    <strong>{dom}:</strong>
                    <ul style={{ margin: "6px 0 0 18px" }}>
                      {(Array.isArray(rels) && rels.length > 0) ? rels.map((r, i) => <li key={i}>{r}</li>) : <li>No items</li>}
                    </ul>
                  </div>
                ))
              )}
            </div>

            <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
              <small>Generated: {new Date(analysisResult.generated_at).toLocaleString()}</small>
              <small>ID: {analysisResult.dataset_id}</small>
            </div>
          </div>
        )}
      </section>

      {/* supported domains panel */}
      <section style={{ gridColumn: "1 / -1", marginTop: 12 }}>
        <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <button
            onClick={() => setActiveTab("analyzer")}
            className={`meta-btn`}
            style={{ background: activeTab === "analyzer" ? undefined : "transparent" }}
          >
            Analyzer
          </button>
          <button
            onClick={() => setActiveTab("domains")}
            className={`meta-btn`}
            style={{ background: activeTab === "domains" ? undefined : "transparent" }}
          >
            Supported Domains
          </button>
        </div>

        {activeTab === "domains" && (
          <div style={{ marginTop: 12 }}>
            <h4 style={{ marginBottom: 8 }}>Supported Domains</h4>
            {domainsLoading ? (
              <div className="meta-note">Loading domains…</div>
            ) : error ? (
              <div className="meta-note" style={{ color: "#f97373" }}>{error}</div>
            ) : (
              <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
                {domains.length === 0 ? (
                  <div className="meta-note">No domains available from server.</div>
                ) : (
                  domains.map((d, i) => (
                    <div key={i} className="ma-domain-card" style={{ width: 260, padding: 10, borderRadius: 8, background: "rgba(255,255,255,0.02)" }}>
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                        <div style={{ fontWeight: 700 }}>{d.name}</div>
                        <div>🔬</div>
                      </div>
                      <div style={{ marginTop: 6, color: "#6b7280" }}>{d.description}</div>
                      <div style={{ marginTop: 8 }}>
                        <strong>Attributes</strong>
                        <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 6 }}>
                          {(d.attributes || []).map((a, ai) => <span key={ai} className="meta-attr-chip">{a}</span>)}
                        </div>
                      </div>
                    </div>
                  ))
                )}
              </div>
            )}
          </div>
        )}
      </section>
    </div>
  );
};

export default MetadataAnalyzer;
