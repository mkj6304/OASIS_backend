// src/components/DataUploadSection.jsx
import React, { useState, useRef } from "react";
import axios from "axios";
import "./DataUploadSection.css";

const API_URL = process.env.REACT_APP_UPLOAD_URL || "http://localhost:5001/api/upload";

const DataUploadSection = () => {
  const [files, setFiles] = useState([]);
  const [title, setTitle] = useState("");
  const [domain, setDomain] = useState("Oceanography");
  const [notes, setNotes] = useState("");
  const [uploading, setUploading] = useState(false);
  const [progressMap, setProgressMap] = useState({}); // { fileName: percent }
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const fileInputRef = useRef(null);

  const handleFileChange = (e) => {
    const newFiles = Array.from(e.target.files || []);
    setFiles((prev) => [...prev, ...newFiles]);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    const droppedFiles = Array.from(e.dataTransfer.files || []);
    setFiles((prev) => [...prev, ...droppedFiles]);
  };

  const handleDragOver = (e) => {
    e.preventDefault();
  };

  const handleRemove = (index) => {
    setFiles((prev) => prev.filter((_, i) => i !== index));
  };

  const resetStateAfterUpload = () => {
    setFiles([]);
    setTitle("");
    setDomain("Oceanography");
    setNotes("");
    setProgressMap({});
  };

  const uploadFiles = async () => {
    setError(null);
    setResult(null);

    if (!files.length) {
      setError("Please attach at least one file to upload.");
      return;
    }

    if (!title.trim()) {
      setError("Please provide a dataset title.");
      return;
    }

    const formData = new FormData();
    formData.append("file", files[0], files[0].name);

    try {
      setUploading(true);

      const res = await axios.post(API_URL, formData, {
        onUploadProgress: (progressEvent) => {
          if (progressEvent.total) {
            const overall = Math.round((progressEvent.loaded * 100) / progressEvent.total);
            setProgressMap((prev) => ({ ...prev, __overall: overall }));
          }
        },
        timeout: 0,
      });

      setResult(res.data);
      setError(null);
      resetStateAfterUpload();
    } catch (err) {
      console.error("Upload error:", err);
      let msg = "Upload failed. Please try again.";
      if (err.response && err.response.data) {
        const body = err.response.data;
        msg = body.error || body.message || body.detail || JSON.stringify(body);
      } else if (err.message) {
        msg = err.message;
      }
      setError(msg);
    } finally {
      setUploading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    await uploadFiles();
  };

  return (
    <section className="du-wrapper">
      <div className="du-header">
        <p className="du-eyebrow">Data Upload · Unified Platform</p>
        <h2 className="du-title">Upload marine datasets</h2>
        <p className="du-text">
          Use this workspace to upload any oceanographic, fisheries, taxonomic, image or molecular dataset into the CMLRE unified platform.
        </p>
      </div>

      <div className="du-card">
        <form onSubmit={handleSubmit}>
          <div className="du-field">
            <label htmlFor="title">Dataset title</label>
            <input
              id="title"
              type="text"
              placeholder="e.g. 2024 Southwest Monsoon CTD profiles"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              disabled={uploading}
            />
          </div>

          <div className="du-field">
            <label htmlFor="domain">Scientific domain</label>
            <select id="domain" value={domain} onChange={(e) => setDomain(e.target.value)} disabled={uploading}>
              <option>Oceanography</option>
              <option>Fisheries</option>
              <option>Taxonomy & Systematics</option>
              <option>Otolith Morphology</option>
              <option>Molecular Biology / DNA Barcoding</option>
              <option>eDNA & Metabarcoding</option>
              <option>Remote Sensing / GIS</option>
              <option>Other</option>
            </select>
          </div>

          <div className="du-dropzone" onDrop={handleDrop} onDragOver={handleDragOver}>
            <p className="du-drop-main">
              <span className="du-drop-icon">📁</span>
              Drag &amp; drop files here
            </p>
            <p className="du-drop-sub">
              or{" "}
              <label className="du-browse">
                browse
                <input
                  ref={fileInputRef}
                  type="file"
                  multiple
                  onChange={handleFileChange}
                  style={{ display: "none" }}
                  disabled={uploading}
                />
              </label>{" "}
              from your system
            </p>
            <p className="du-drop-hint">Supports CSV, NetCDF, images, FASTQ, ZIP archives, etc.</p>
          </div>

          {files.length > 0 && (
            <div className="du-files">
              <div className="du-files-header">Selected files ({files.length})</div>
              <ul>
                {files.map((file, idx) => (
                  <li key={`${file.name}-${idx}`}>
                    <span className="du-file-name">{file.name}</span>
                    <div style={{ display: "inline-block", marginLeft: 12 }}>
                      {progressMap.__overall ? (
                        <span className="du-file-progress">{progressMap.__overall}%</span>
                      ) : null}
                    </div>
                    <button
                      type="button"
                      className="du-file-remove"
                      onClick={() => handleRemove(idx)}
                      disabled={uploading}
                      title="Remove file"
                    >
                      ✕
                    </button>
                  </li>
                ))}
              </ul>
            </div>
          )}

          <div className="du-field">
            <label htmlFor="notes">Notes / context</label>
            <textarea
              id="notes"
              rows="3"
              placeholder="Cruise ID, station range, QC status, special remarks..."
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              disabled={uploading}
            />
          </div>

          <div className="du-actions">
            <button type="submit" className="btn du-btn-primary" disabled={uploading}>
              {uploading ? "Uploading..." : "Submit for upload"}
            </button>
            <p className="du-small">Files will be validated before integration into the unified data platform.</p>
          </div>
        </form>

        {/* Feedback area */}
        <div style={{ marginTop: 16 }}>
          {progressMap.__overall ? (
            <div style={{ marginBottom: 8 }}>
              <strong>Upload progress:</strong> {progressMap.__overall}%
            </div>
          ) : null}

          {result && (
            <div className="du-result success">
              <h4>Upload successful</h4>
              <p>
                <strong>Dataset ID:</strong> {result.dataset_id}
              </p>
              {result.saved_files && result.saved_files.length > 0 && (
                <div>
                  <strong>Saved files:</strong>
                  <ul>
                    {result.saved_files.map((p, i) => (
                      <li key={i}>
                        <code>{p}</code>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}

          {error && (
            <div className="du-result error">
              <h4>Upload error</h4>
              <p>{error}</p>
            </div>
          )}
        </div>
      </div>
    </section>
  );
};

export default DataUploadSection;
