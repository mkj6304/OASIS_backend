
import React, { useState, useEffect, useCallback, useRef } from "react";
import "./DataInsightsModule.css";
import axios from "axios";

const API_BASE = (
  process.env.REACT_APP_API_BASE || "http://127.0.0.1:8000"
).replace(/\/$/, "");

const baseTaxonomyBackend = `${API_BASE}/taxonomy`;
const baseOtolithBackend = `${API_BASE}/otolith`;
const baseEdnaBackend = `${API_BASE}/edna`;

function formatDate(iso) {
  if (!iso) return "—";

  try {
    const d = new Date(iso);
    if (Number.isNaN(d.getTime())) return String(iso);

    return d.toLocaleString(undefined, {
      year: "numeric",
      month: "short",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
      timeZoneName: "short",
    });
  } catch (e) {
    return String(iso);
  }
}

function shortId(id) {
  if (!id) return "";
  const value = String(id);
  return value.length > 10 ? `${value.slice(0, 8)}…` : value;
}

function normalizeResponse(raw) {
  if (!raw) return { count: 0, data: [] };

  if (
    typeof raw === "object" &&
    !Array.isArray(raw) &&
    Array.isArray(raw.data)
  ) {
    return {
      count: typeof raw.count === "number" ? raw.count : raw.data.length,
      data: raw.data,
    };
  }

  if (Array.isArray(raw)) {
    return { count: raw.length, data: raw };
  }

  if (typeof raw === "object" && Array.isArray(raw.results)) {
    return {
      count: typeof raw.count === "number" ? raw.count : raw.results.length,
      data: raw.results,
    };
  }

  if (typeof raw === "object" && Array.isArray(raw.items)) {
    return {
      count: typeof raw.total === "number" ? raw.total : raw.items.length,
      data: raw.items,
    };
  }

  if (
    typeof raw === "object" &&
    (
      raw.id ||
      raw.scientific_name ||
      raw.species ||
      raw.otolith_id ||
      raw.sequence_id
    )
  ) {
    return { count: 1, data: [raw] };
  }

  // Preserve non-tabular responses so successful API responses
  // are not silently presented as empty results.
  if (typeof raw === "object") {
    return { count: 1, data: [raw] };
  }

  return { count: 0, data: [] };
}

function humanize(key) {
  if (!key) return "";
  return key.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

/* ---------- Results view ---------- */

function DataResultView({ normalized }) {
  const [previewUrl, setPreviewUrl] = useState(null);
  const [previewAlt, setPreviewAlt] = useState("");

  const items = normalized?.data || [];
  const count =
    typeof normalized?.count === "number" ? normalized.count : items.length;

  const speciesNames = items
    .map((r) => r.scientific_name || r.species || r.name)
    .filter(Boolean);

  const keysSet = new Set();

  items.forEach((it) => {
    Object.keys(it || {}).forEach((k) => keysSet.add(k));
  });

  keysSet.delete("storage_path");

  const preferred = [
    "id",
    "sequence_id",
    "otolith_id",
    "scientific_name",
    "species",
    "family",
    "genus",
    "locality",
    "original_image_url",
    "lat",
    "lon",
    "created_at",
  ];

  const remaining = Array.from(keysSet)
    .filter((k) => !preferred.includes(k))
    .sort();

  const columns = [
    ...preferred.filter((k) => keysSet.has(k)),
    ...remaining,
  ];

  const safeSrc = (url) => url || "";

  return (
    <div style={{ width: "100%" }}>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          gap: 12,
          alignItems: "center",
          marginBottom: 12,
        }}
      >
        <div>
          <h4 style={{ margin: 0, color: "#e6eef6" }}>
            Found {count} record{count !== 1 ? "s" : ""}
          </h4>

          <div
            style={{
              color: "#9fb4d8",
              fontSize: 13,
              marginTop: 6,
            }}
          >
            Species (first {Math.min(5, speciesNames.length)}):{" "}
            {speciesNames.slice(0, 5).join(", ") || "—"}
            {speciesNames.length > 5
              ? ` + ${speciesNames.length - 5} more`
              : ""}
          </div>
        </div>

        <div style={{ display: "flex", gap: 8 }}>
          <button
            className="ins-action-btn"
            onClick={() => {
              try {
                navigator.clipboard.writeText(
                  JSON.stringify(normalized, null, 2)
                );
              } catch (e) {
                console.warn(e);
              }
            }}
          >
            Copy JSON
          </button>

          <a
            className="ins-action-btn"
            style={{ textDecoration: "none" }}
            href={`data:application/json;charset=utf-8,${encodeURIComponent(
              JSON.stringify(normalized, null, 2)
            )}`}
            download="response_pretty.json"
          >
            Download
          </a>
        </div>
      </div>

      <div className="tax-table-wrap dynamic-table-wrap">
        <table className="tax-table dynamic-table">
          <thead>
            <tr>
              {columns.map((col) => (
                <th key={col}>{humanize(col)}</th>
              ))}
            </tr>
          </thead>

          <tbody>
            {items.map((it, rowIdx) => (
              <tr
                key={
                  it.id ||
                  it.otolith_id ||
                  it.sequence_id ||
                  `${rowIdx}-${JSON.stringify(it).slice(0, 20)}`
                }
              >
                {columns.map((col) => {
                  const value = it[col];

                  if (col === "original_image_url" && value) {
                    const src = safeSrc(value);
                    const alt =
                      it.scientific_name || it.otolith_id || "image";

                    return (
                      <td key={col}>
                        <div className="thumb-cell">
                          <img
                            className="thumb-img"
                            src={src}
                            alt={alt}
                            onClick={() => {
                              setPreviewUrl(src);
                              setPreviewAlt(alt);
                            }}
                            onError={(e) => {
                              e.currentTarget.style.display = "none";
                            }}
                          />

                          <div className="thumb-actions">
                            <button
                              className="ins-action-btn small"
                              onClick={() => {
                                setPreviewUrl(src);
                                setPreviewAlt(alt);
                              }}
                            >
                              View
                            </button>

                            <a
                              className="ins-action-btn small"
                              style={{ textDecoration: "none" }}
                              href={src}
                              target="_blank"
                              rel="noreferrer"
                            >
                              Open
                            </a>
                          </div>
                        </div>
                      </td>
                    );
                  }

                  if (
                    ["sequence", "fasta", "sequence_text"].includes(col) &&
                    typeof value === "string"
                  ) {
                    const short =
                      value.length > 140
                        ? `${value.slice(0, 140)}…`
                        : value;

                    return (
                      <td key={col}>
                        <pre className="inline-pre">{short}</pre>
                      </td>
                    );
                  }

                  if (
                    (col === "lat" || col === "lon") &&
                    it.lat != null &&
                    it.lon != null
                  ) {
                    const mapUrl =
                      `https://www.openstreetmap.org/?mlat=${it.lat}` +
                      `&mlon=${it.lon}#map=12/${it.lat}/${it.lon}`;

                    return (
                      <td key={col}>
                        <a
                          href={mapUrl}
                          target="_blank"
                          rel="noreferrer"
                        >
                          {value}
                        </a>
                      </td>
                    );
                  }

                  if (col === "created_at" && value) {
                    return <td key={col}>{formatDate(value)}</td>;
                  }

                  if (col === "id" && value) {
                    return (
                      <td key={col} title={String(value)}>
                        {shortId(value)}
                      </td>
                    );
                  }

                  if (
                    value === null ||
                    value === undefined ||
                    value === ""
                  ) {
                    return <td key={col}>—</td>;
                  }

                  if (typeof value === "object") {
                    return (
                      <td key={col}>
                        <pre className="inline-pre">
                          {JSON.stringify(value)}
                        </pre>
                      </td>
                    );
                  }

                  return <td key={col}>{String(value)}</td>;
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {previewUrl && (
        <div
          className="image-modal"
          role="dialog"
          aria-modal="true"
          onClick={() => setPreviewUrl(null)}
        >
          <div
            className="image-modal-content"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="image-modal-header">
              <div style={{ color: "#e6eef6", fontWeight: 700 }}>
                {previewAlt}
              </div>

              <button
                className="ins-action-btn small close-btn"
                onClick={() => setPreviewUrl(null)}
              >
                Close
              </button>
            </div>

            <div className="image-modal-body">
              <img
                src={previewUrl}
                alt={previewAlt}
                className="image-modal-img"
                onError={(e) => {
                  e.currentTarget.style.display = "none";
                }}
              />

              <div style={{ marginTop: 8, display: "flex", gap: 8 }}>
                <a
                  className="ins-action-btn small"
                  style={{ textDecoration: "none" }}
                  href={previewUrl}
                  target="_blank"
                  rel="noreferrer"
                >
                  Open in new tab
                </a>

                <a
                  className="ins-action-btn small"
                  style={{ textDecoration: "none" }}
                  href={previewUrl}
                  download
                >
                  Download
                </a>
              </div>
            </div>
          </div>
        </div>
      )}

      <div
        style={{
          marginTop: 14,
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))",
          gap: 12,
        }}
      >
        {items.map((it, index) => (
          <div
            key={
              it.id ||
              it.otolith_id ||
              it.sequence_id ||
              `result-${index}`
            }
            className="tax-card"
          >
            <div className="tax-card-head">
              <div style={{ fontWeight: 700 }}>
                {it.scientific_name ||
                  it.species ||
                  it.name ||
                  it.otolith_id ||
                  it.sequence_id ||
                  "Unknown"}
              </div>

              <div style={{ color: "#94a3b8", fontSize: 12 }}>
                {it.family || it.genus || "—"}
              </div>
            </div>

            <div className="tax-card-body">
              <div>
                <strong>Genus:</strong> {it.genus || "—"}
              </div>

              <div>
                <strong>Locality:</strong> {it.locality || "—"}
              </div>

              <div>
                <strong>Location:</strong>{" "}
                {it.lat != null ? `${it.lat}, ${it.lon}` : "—"}
              </div>

              <div>
                <strong>Created:</strong> {formatDate(it.created_at)}
              </div>
            </div>

            <details style={{ marginTop: 8, color: "#cfe7ff" }}>
              <summary style={{ cursor: "pointer" }}>
                More fields
              </summary>

              <pre
                style={{
                  marginTop: 8,
                  whiteSpace: "pre-wrap",
                  color: "#e6eef6",
                  fontSize: 13,
                }}
              >
                {Object.entries(it)
                  .map(([k, v]) => {
                    const display =
                      typeof v === "object"
                        ? JSON.stringify(v)
                        : String(v ?? "");
                    return `${k}: ${display}\n`;
                  })
                  .join("")}
              </pre>
            </details>
          </div>
        ))}
      </div>
    </div>
  );
}

/* ---------- Main component ---------- */

const DataInsightsModule = () => {
  const [domain, setDomain] = useState("Taxonomy");

  // Taxonomy state
  const [taxAction, setTaxAction] = useState("");
  const [taxListCount, setTaxListCount] = useState("");
  const [taxScientificName, setTaxScientificName] = useState("");
  const [taxFamily, setTaxFamily] = useState("");
  const [taxGenus, setTaxGenus] = useState("");
  const [taxOrder, setTaxOrder] = useState("");

  // Otolith state
  const [otAction, setOtAction] = useState("");
  const [otListCount, setOtListCount] = useState("");
  const [otOtolithID, setOtOtolithID] = useState("");

  // eDNA state
  const [edAction, setEdAction] = useState("");
  const [edFastaText, setEdFastaText] = useState("");
  const [edFile, setEdFile] = useState(null);
  const [edFilePreviewLine, setEdFilePreviewLine] = useState("");
  const [edFileWarning, setEdFileWarning] = useState("");

  // Results and request control
  const [normalizedResult, setNormalizedResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const controllerRef = useRef(null);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;

    return () => {
      mountedRef.current = false;

      if (controllerRef.current) {
        try {
          controllerRef.current.abort();
        } catch (e) {}
      }
    };
  }, []);

  // Reset domain-specific states when domain changes
  useEffect(() => {
    setNormalizedResult(null);
    setError(null);
    setLoading(false);

    setTaxAction("");
    setTaxListCount("");
    setTaxScientificName("");
    setTaxFamily("");
    setTaxGenus("");
    setTaxOrder("");

    setOtAction("");
    setOtListCount("");
    setOtOtolithID("");

    setEdAction("");
    setEdFastaText("");
    setEdFile(null);
    setEdFilePreviewLine("");
    setEdFileWarning("");

    if (controllerRef.current) {
      try {
        controllerRef.current.abort();
      } catch (e) {}
    }
  }, [domain]);

  // Read FASTA preview
  const readFilePreview = (file) => {
    setEdFilePreviewLine("");
    setEdFileWarning("");

    if (!file) return;

    const reader = new FileReader();

    reader.onload = () => {
      const txt = String(reader.result || "");

      const lines = txt
        .split(/\r?\n/)
        .map((line) => line.trim())
        .filter(Boolean);

      const first = lines.length ? lines[0] : "";

      setEdFilePreviewLine(first);

      if (!first.startsWith(">")) {
        setEdFileWarning(
          "Warning: FASTA header does not start with '>'. Some servers expect a proper FASTA header."
        );
      } else {
        setEdFileWarning("");
      }
    };

    reader.onerror = () => {
      setEdFilePreviewLine("");
      setEdFileWarning("Unable to read file preview.");
    };

    reader.readAsText(file.slice(0, 1024 * 100));
  };

  const onFileSelect = (file) => {
    setEdFile(file || null);
    setEdFilePreviewLine("");
    setEdFileWarning("");

    if (file) readFilePreview(file);
  };

  const handleApply = useCallback(async () => {
    setError(null);

    // Validation
    if (domain === "Taxonomy") {
      if (!taxAction) {
        setError(new Error("Select an action for Taxonomy."));
        return;
      }

      if (taxAction === "list" && !taxListCount) {
        setError(new Error("Enter number of species."));
        return;
      }

      if (taxAction === "species" && !taxScientificName.trim()) {
        setError(new Error("Enter scientific name."));
        return;
      }

      if (
        taxAction === "filter" &&
        !taxFamily.trim() &&
        !taxGenus.trim() &&
        !taxOrder.trim()
      ) {
        setError(
          new Error("Enter at least one of Family/Genus/Order.")
        );
        return;
      }
    } else if (domain === "Otolith") {
      if (!otAction) {
        setError(new Error("Select an action for Otolith."));
        return;
      }

      if (otAction === "list" && !otListCount) {
        setError(new Error("Enter number of records."));
        return;
      }

      if (otAction === "byid" && !otOtolithID.trim()) {
        setError(new Error("Enter OtolithID."));
        return;
      }
    } else if (domain === "eDNA") {
      if (!edAction) {
        setError(new Error("Select an action for eDNA."));
        return;
      }

      if (edAction === "analyze" && !edFastaText.trim()) {
        setError(new Error("Enter FASTA code to analyze."));
        return;
      }

      if (edAction === "upload" && !edFile) {
        setError(new Error("Choose a .fasta file to upload."));
        return;
      }
    }

    setLoading(true);
    setNormalizedResult(null);

    if (controllerRef.current) {
      try {
        controllerRef.current.abort();
      } catch (e) {}
    }

    const controller = new AbortController();
    controllerRef.current = controller;

    try {
      let response;

      /* ---------- TAXONOMY ---------- */

      if (domain === "Taxonomy") {
        let url = `${baseTaxonomyBackend}/list`;

        if (taxAction === "species") {
          url =
            `${baseTaxonomyBackend}/species/` +
            encodeURIComponent(taxScientificName.trim());
        } else if (taxAction === "filter") {
          url = `${baseTaxonomyBackend}/filter`;
        }

        const params = {};

        if (taxAction === "list") {
          params.offset = 0;
          if (taxListCount) params.limit = taxListCount;
        }

        if (taxAction === "filter") {
          if (taxFamily.trim()) params.family = taxFamily.trim();
          if (taxGenus.trim()) params.genus = taxGenus.trim();
          if (taxOrder.trim()) params.order = taxOrder.trim();
        }

        response = await axios.get(url, {
          params,
          responseType: "json",
          timeout: 45000,
          signal: controller.signal,
          headers: {
            Accept: "application/json",
          },
        });
      }

      /* ---------- OTOLITH ---------- */

      else if (domain === "Otolith") {
        let url = `${baseOtolithBackend}/list`;
        const params = {};

        if (otAction === "list") {
          params.offset = 0;
          if (otListCount) params.limit = otListCount;
        } else if (otAction === "byid") {
          url = `${baseOtolithBackend}/by-otolithid`;
          params.oid = otOtolithID.trim();
        }

        response = await axios.get(url, {
          params,
          responseType: "json",
          timeout: 45000,
          signal: controller.signal,
          headers: {
            Accept: "application/json",
          },
        });
      }

      /* ---------- eDNA ---------- */

      else if (domain === "eDNA") {
        if (edAction === "analyze") {
          response = await axios.post(
            `${baseEdnaBackend}/analyze`,
            edFastaText,
            {
              responseType: "json",
              timeout: 90000,
              signal: controller.signal,
              headers: {
                "Content-Type": "text/plain",
                Accept: "application/json",
              },
            }
          );
        } else if (edAction === "upload") {
          const form = new FormData();

          form.append("file", edFile, edFile.name);

          response = await axios.post(
            `${baseEdnaBackend}/upload-fasta`,
            form,
            {
              responseType: "json",
              timeout: 120000,
              signal: controller.signal,
              headers: {
                Accept: "application/json",
              },
            }
          );
        }
      }

      if (!mountedRef.current) return;

      const normalized = normalizeResponse(response?.data);

      setNormalizedResult(normalized);
      setError(null);
    } catch (err) {
      if (!mountedRef.current) return;

      if (axios.isCancel(err) || err.code === "ERR_CANCELED") {
        return;
      }

      console.error("Data Insights request failed:", err);

      if (err.response) {
        const data = err.response.data;
        let message;

        try {
          if (typeof data === "string") {
            message = data;
          } else if (typeof data === "object") {
            message = JSON.stringify(data, null, 2);
          } else {
            message = String(data);
          }
        } catch (e) {
          message = String(data);
        }

        setError(
          new Error(
            `Server returned ${err.response.status}: ${message}`
          )
        );
      } else if (err.request) {
        setError(
          new Error(
            "No response from server. Check backend availability and CORS configuration."
          )
        );
      } else {
        setError(new Error(err.message || "Unknown error"));
      }
    } finally {
      if (mountedRef.current) {
        setLoading(false);
      }
    }
  }, [
    domain,
    taxAction,
    taxListCount,
    taxScientificName,
    taxFamily,
    taxGenus,
    taxOrder,
    otAction,
    otListCount,
    otOtolithID,
    edAction,
    edFastaText,
    edFile,
  ]);

  return (
    <div className="ins-layout">
      <div className="ins-banner">
        <span className="ins-banner-label">DATA INSIGHTS</span>
        <span className="ins-banner-sub">
          Switch domain to view taxonomy, otolith or eDNA endpoints
        </span>
      </div>

      <section className="ins-grid">
        <div className="ins-panel ins-left">
          <h3 className="ins-title">Controls</h3>

          <p className="ins-text">
            Choose a domain and action, provide inputs and Apply.
          </p>

          {/* Domain selector */}
          <div className="ins-field">
            <label>Domain</label>

            <select
              value={domain}
              onChange={(e) => setDomain(e.target.value)}
            >
              <option value="Taxonomy">Taxonomy</option>
              <option value="Otolith">Otolith</option>
              <option value="eDNA">eDNA</option>
            </select>
          </div>

          {/* Taxonomy UI */}
          {domain === "Taxonomy" && (
            <>
              <div className="ins-field">
                <label>Select:</label>

                <select
                  value={taxAction}
                  onChange={(e) => {
                    setTaxAction(e.target.value);
                    setNormalizedResult(null);
                    setError(null);
                  }}
                >
                  <option value="">-- choose action --</option>
                  <option value="list">List Species</option>
                  <option value="species">Species Taxonomy</option>
                  <option value="filter">Filter Taxonomy</option>
                </select>
              </div>

              {taxAction === "list" && (
                <div className="ins-field">
                  <label>Enter number of species</label>

                  <input
                    type="number"
                    min="1"
                    placeholder="Enter number of species"
                    value={taxListCount}
                    onChange={(e) => setTaxListCount(e.target.value)}
                  />

                  <small className="ins-note">
                    GET /taxonomy/list?limit=&offset=0
                  </small>
                </div>
              )}

              {taxAction === "species" && (
                <div className="ins-field">
                  <label>Enter Scientific Name</label>

                  <input
                    placeholder="Enter Scientific Name"
                    value={taxScientificName}
                    onChange={(e) =>
                      setTaxScientificName(e.target.value)
                    }
                  />

                  <small className="ins-note">
                    GET /taxonomy/species/{`{name}`}
                  </small>
                </div>
              )}

              {taxAction === "filter" && (
                <>
                  <div className="ins-field">
                    <label>Family</label>
                    <input
                      placeholder="Enter Family"
                      value={taxFamily}
                      onChange={(e) => setTaxFamily(e.target.value)}
                    />
                  </div>

                  <div className="ins-field">
                    <label>Genus</label>
                    <input
                      placeholder="Enter Genus"
                      value={taxGenus}
                      onChange={(e) => setTaxGenus(e.target.value)}
                    />
                  </div>

                  <div className="ins-field">
                    <label>Order</label>
                    <input
                      placeholder="Enter Order"
                      value={taxOrder}
                      onChange={(e) => setTaxOrder(e.target.value)}
                    />
                  </div>

                  <small className="ins-note">
                    GET /taxonomy/filter?family=&genus=&order=
                  </small>
                </>
              )}
            </>
          )}

          {/* Otolith UI */}
          {domain === "Otolith" && (
            <>
              <div className="ins-field">
                <label>Select:</label>

                <select
                  value={otAction}
                  onChange={(e) => {
                    setOtAction(e.target.value);
                    setNormalizedResult(null);
                    setError(null);
                  }}
                >
                  <option value="">-- choose action --</option>
                  <option value="list">List Species</option>
                  <option value="byid">Get by Otolith ID</option>
                </select>
              </div>

              {otAction === "list" && (
                <div className="ins-field">
                  <label>Enter number of records</label>

                  <input
                    type="number"
                    min="1"
                    placeholder="Enter number of records"
                    value={otListCount}
                    onChange={(e) => setOtListCount(e.target.value)}
                  />

                  <small className="ins-note">
                    GET /otolith/list?limit=&offset=0
                  </small>
                </div>
              )}

              {otAction === "byid" && (
                <div className="ins-field">
                  <label>Enter OtolithID</label>

                  <input
                    placeholder="Enter OtolithID"
                    value={otOtolithID}
                    onChange={(e) => setOtOtolithID(e.target.value)}
                  />

                  <small className="ins-note">
                    GET /otolith/by-otolithid?oid=
                  </small>
                </div>
              )}
            </>
          )}

          {/* eDNA UI */}
          {domain === "eDNA" && (
            <>
              <div className="ins-field">
                <label>Select:</label>

                <select
                  value={edAction}
                  onChange={(e) => {
                    setEdAction(e.target.value);
                    setNormalizedResult(null);
                    setError(null);
                  }}
                >
                  <option value="">-- choose action --</option>
                  <option value="analyze">FASTA Analysis</option>
                  <option value="upload">Upload FASTA File</option>
                </select>
              </div>

              {edAction === "analyze" && (
                <div className="ins-field">
                  <label>Enter FASTA Code</label>

                  <textarea
                    placeholder="Enter FASTA Code (start with >header line)"
                    value={edFastaText}
                    onChange={(e) => setEdFastaText(e.target.value)}
                    rows={6}
                  />

                  <small className="ins-note">
                    POST /edna/analyze — Content-Type: text/plain
                  </small>
                </div>
              )}

              {edAction === "upload" && (
                <>
                  <div className="ins-field">
                    <label>Upload FASTA File</label>

                    <input
                      type="file"
                      accept=".fasta,.fa,.fna"
                      onChange={(e) => {
                        const file =
                          e.target.files && e.target.files[0];

                        onFileSelect(file || null);
                      }}
                    />

                    <small className="ins-note">
                      POST /edna/upload-fasta — multipart field: file
                    </small>
                  </div>

                  {edFile && (
                    <div
                      style={{
                        marginTop: 8,
                        color: "#cfe7ff",
                      }}
                    >
                      <div>
                        <strong>Selected:</strong> {edFile.name} —{" "}
                        {(edFile.size / 1024).toFixed(1)} KB
                      </div>

                      <div style={{ marginTop: 6 }}>
                        <strong>
                          Preview (first non-empty line):
                        </strong>

                        <div
                          style={{
                            marginTop: 6,
                            background: "rgba(2,6,23,0.5)",
                            padding: 8,
                            borderRadius: 6,
                            color: "#dbeafe",
                          }}
                        >
                          <code style={{ whiteSpace: "pre-wrap" }}>
                            {edFilePreviewLine || "—"}
                          </code>
                        </div>

                        {edFileWarning && (
                          <div
                            style={{
                              marginTop: 6,
                              color: "#ffcccb",
                            }}
                          >
                            {edFileWarning}
                          </div>
                        )}
                      </div>
                    </div>
                  )}
                </>
              )}
            </>
          )}

          <div style={{ marginTop: 10 }}>
            <button
              className="ins-action-btn"
              onClick={handleApply}
              disabled={loading}
            >
              {loading ? "Fetching…" : "Apply"}
            </button>
          </div>

          {error && (
            <div
              style={{
                marginTop: 10,
                color: "#ffbdbd",
                whiteSpace: "pre-wrap",
              }}
            >
              {error.message}
            </div>
          )}
        </div>

        <div className="ins-panel ins-right">
          <h3 className="ins-title">Results</h3>

          <p className="ins-text">
            Response will appear here (table + cards). All keys are shown
            as columns.
          </p>

          {normalizedResult ? (
            <DataResultView normalized={normalizedResult} />
          ) : loading ? (
            <div style={{ color: "#9fb4d8" }}>
              Fetching data…
            </div>
          ) : (
            <div style={{ color: "#9ca3af" }}>
              <p>
                No response yet. Choose domain + action and click Apply.
              </p>
            </div>
          )}
        </div>
      </section>
    </div>
  );
};

export default DataInsightsModule;
