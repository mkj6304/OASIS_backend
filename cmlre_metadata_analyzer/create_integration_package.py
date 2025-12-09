"""
CMLRE Metadata Analyzer - Complete Package Generator
=====================================================

Run: python generate_package.py

Creates all files and instructions for zipping.
"""

import os
from pathlib import Path

def create_file(filepath, content):
    Path(filepath).parent.mkdir(parents=True, exist_ok=True)
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"✓ {filepath}")

print("="*70)
print("Generating CMLRE Metadata Analyzer Integration Package")
print("="*70 + "\n")

base = "cmlre_integration_package"

# ==================== FRONTEND ====================

create_file(f"{base}/frontend/MetadataAnalyzer.js", """import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './MetadataAnalyzer.css';

function MetadataAnalyzer() {
  const [activeTab, setActiveTab] = useState('analyzer');
  const [jsonInput, setJsonInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [analysisResult, setAnalysisResult] = useState(null);
  const [domains, setDomains] = useState([]);
  const [domainsLoading, setDomainsLoading] = useState(false);

  const API_BASE_URL = 'http://localhost:8000';

  useEffect(() => {
    if (activeTab === 'domains') {
      fetchDomains();
    }
  }, [activeTab]);

  const fetchDomains = async () => {
    try {
      setDomainsLoading(true);
      const response = await axios.get(`${API_BASE_URL}/domains`);
      setDomains(response.data.domains);
    } catch (error) {
      console.error('Failed to fetch domains:', error);
    } finally {
      setDomainsLoading(false);
    }
  };

  const handleFileUpload = (event) => {
    const file = event.target.files[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = (e) => {
        try {
          const json = JSON.parse(e.target.result);
          setJsonInput(JSON.stringify(json, null, 2));
          setError(null);
        } catch (err) {
          setError('Invalid JSON file');
        }
      };
      reader.readAsText(file);
    }
  };

  const handleAnalyze = async () => {
    try {
      setLoading(true);
      setError(null);
      const metadata = JSON.parse(jsonInput);
      const response = await axios.post(`${API_BASE_URL}/analyze`, { metadata });
      setAnalysisResult(response.data);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Analysis failed');
    } finally {
      setLoading(false);
    }
  };

  const loadSample = () => {
    const sample = {
      "dataset_id": "sample-001",
      "domain": "oceanographic",
      "title": "Arabian Sea Survey 2024",
      "spatial_coverage": { "lat_min": 15.5, "lat_max": 15.7, "marine_zone": "Arabian Sea" },
      "temporal_coverage": { "start_time": "2024-01-01", "end_time": "2024-12-31" },
      "processing_stages": [{"stage": "standardization", "status": "completed"}]
    };
    setJsonInput(JSON.stringify(sample, null, 2));
  };

  return (
    <div className="metadata-analyzer">
      <header className="ma-header">
        <div className="ma-header-content">
          <div className="ma-logo-section">
            <h1>CMLRE Marine Metadata Analyzer</h1>
            <p className="ma-subtitle">AI-Powered Analysis for Marine Biodiversity Data</p>
          </div>
          <div className="ma-ministry-info">
            <p>Centre for Marine Living Resources and Ecology</p>
            <p className="ma-ministry-name">Ministry of Earth Sciences, Government of India</p>
          </div>
        </div>
      </header>

      <nav className="ma-nav-tabs">
        <button className={activeTab === 'analyzer' ? 'ma-tab-active' : ''} onClick={() => setActiveTab('analyzer')}>
          Metadata Analyzer
        </button>
        <button className={activeTab === 'domains' ? 'ma-tab-active' : ''} onClick={() => setActiveTab('domains')}>
          Supported Domains
        </button>
      </nav>

      <div className="ma-content">
        {activeTab === 'analyzer' && (
          <>
            <div className="ma-uploader">
              <h2>Upload or Paste Metadata</h2>
              <div className="ma-upload-section">
                <div className="ma-button-group">
                  <label className="ma-upload-button">
                    Upload JSON File
                    <input type="file" accept=".json" onChange={handleFileUpload} style={{ display: 'none' }} />
                  </label>
                  <button className="ma-sample-button" onClick={loadSample}>Load Sample Data</button>
                </div>
                <textarea className="ma-json-input" value={jsonInput} onChange={(e) => setJsonInput(e.target.value)} 
                  placeholder="Paste your metadata JSON here..." rows={15} />
                {error && <div className="ma-error-message">{error}</div>}
                <button className="ma-analyze-button" onClick={handleAnalyze} disabled={loading || !jsonInput}>
                  {loading ? 'Analyzing...' : 'Analyze Metadata'}
                </button>
              </div>
            </div>

            {analysisResult && (
              <div className="ma-results">
                <h2>Analysis Results</h2>
                <div className="ma-result-grid">
                  <div className="ma-result-card ma-header-card">
                    <h3>{analysisResult.title}</h3>
                    <div className="ma-metadata-badges">
                      <span className="ma-badge ma-domain">{analysisResult.domain}</span>
                      <span className="ma-badge ma-status">{analysisResult.processing_status}</span>
                    </div>
                  </div>
                  <div className="ma-result-card">
                    <h4>Description</h4>
                    <p>{analysisResult.description}</p>
                  </div>
                  <div className="ma-result-card">
                    <h4>Key Attributes</h4>
                    <div className="ma-attributes-list">
                      {analysisResult.key_attributes.map((attr, idx) => (
                        <span key={idx} className="ma-attribute-tag">{attr}</span>
                      ))}
                    </div>
                  </div>
                  <div className="ma-result-card">
                    <h4>Research Applications</h4>
                    <ul className="ma-applications-list">
                      {analysisResult.research_applications.map((app, idx) => (<li key={idx}>{app}</li>))}
                    </ul>
                  </div>
                  <div className="ma-result-card">
                    <h4>Cross-Domain Relationships</h4>
                    <div className="ma-relationships">
                      {Object.entries(analysisResult.cross_domain_relationships).map(([domain, relations], idx) => (
                        <div key={idx} className="ma-relationship-item">
                          <strong>{domain}:</strong>
                          <ul>{relations.map((rel, ridx) => (<li key={ridx}>{rel}</li>))}</ul>
                        </div>
                      ))}
                    </div>
                  </div>
                  <div className="ma-result-card">
                    <h4>Integration Potential</h4>
                    <p>{analysisResult.integration_potential}</p>
                  </div>
                  <div className="ma-result-card">
                    <h4>Data Quality</h4>
                    <p className="ma-quality-summary">{analysisResult.data_quality_summary}</p>
                  </div>
                  <div className="ma-result-card ma-recommendations-card">
                    <h4>Recommendations</h4>
                    <ul className="ma-recommendations-list">
                      {analysisResult.recommendations.map((rec, idx) => (<li key={idx}>{rec}</li>))}
                    </ul>
                  </div>
                </div>
                <div className="ma-metadata-footer">
                  <small>Generated: {new Date(analysisResult.generated_at).toLocaleString()}</small>
                  <small>ID: {analysisResult.dataset_id}</small>
                </div>
              </div>
            )}
          </>
        )}

        {activeTab === 'domains' && (
          <div className="ma-domains-info">
            <h2>Supported Domains</h2>
            <p className="ma-intro-text">Four primary marine science domains with specialized analysis.</p>
            {domainsLoading ? (
              <div className="ma-loading">Loading...</div>
            ) : (
              <div className="ma-domains-grid">
                {domains.map((domain, idx) => (
                  <div key={idx} className="ma-domain-card">
                    <div className="ma-domain-header">
                      <h3>{domain.name}</h3>
                      <span className="ma-domain-icon">🔬</span>
                    </div>
                    <p className="ma-domain-description">{domain.description}</p>
                    <div className="ma-domain-section">
                      <h4>Key Attributes</h4>
                      <div className="ma-attributes">
                        {domain.attributes.map((attr, aidx) => (
                          <span key={aidx} className="ma-attr-chip">{attr}</span>
                        ))}
                      </div>
                    </div>
                    <div className="ma-domain-section">
                      <h4>Applications</h4>
                      <ul className="ma-applications">
                        {domain.applications.map((app, aidx) => (<li key={aidx}>{app}</li>))}
                      </ul>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

export default MetadataAnalyzer;
""")

create_file(f"{base}/frontend/MetadataAnalyzer.css", """.metadata-analyzer { min-height: 100vh; background: #f5f7fa; }
.ma-header { background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%); color: white; padding: 2rem 0; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
.ma-header-content { max-width: 1200px; margin: 0 auto; padding: 0 2rem; display: flex; justify-content: space-between; align-items: center; }
.ma-logo-section h1 { margin: 0; font-size: 2rem; font-weight: 700; }
.ma-subtitle { margin: 0.5rem 0 0 0; opacity: 0.9; font-size: 1rem; }
.ma-ministry-info { text-align: right; font-size: 0.9rem; }
.ma-ministry-name { opacity: 0.85; margin-top: 0.25rem; }
.ma-nav-tabs { background: white; box-shadow: 0 2px 4px rgba(0,0,0,0.1); display: flex; justify-content: center; }
.ma-nav-tabs button { padding: 1rem 2rem; border: none; background: transparent; color: #666; font-size: 1rem; font-weight: 500; cursor: pointer; border-bottom: 3px solid transparent; transition: all 0.3s; }
.ma-nav-tabs button:hover { background: #f8f9fa; color: #1e3c72; }
.ma-nav-tabs button.ma-tab-active { color: #1e3c72; border-bottom-color: #2a5298; background: #f8f9fa; }
.ma-content { max-width: 1400px; width: 100%; margin: 2rem auto; padding: 0 2rem; }
.ma-uploader { background: white; border-radius: 8px; padding: 2rem; box-shadow: 0 2px 8px rgba(0,0,0,0.1); margin-bottom: 2rem; }
.ma-uploader h2 { margin-top: 0; color: #1e3c72; }
.ma-button-group { display: flex; gap: 1rem; margin-bottom: 1rem; }
.ma-upload-button, .ma-sample-button { padding: 0.75rem 1.5rem; border: 2px solid #2a5298; background: white; color: #2a5298; border-radius: 6px; cursor: pointer; font-size: 1rem; font-weight: 500; transition: all 0.3s; }
.ma-upload-button:hover, .ma-sample-button:hover { background: #2a5298; color: white; }
.ma-json-input { width: 100%; padding: 1rem; border: 2px solid #e0e0e0; border-radius: 6px; font-family: 'Courier New', monospace; font-size: 0.9rem; resize: vertical; margin-bottom: 1rem; }
.ma-json-input:focus { outline: none; border-color: #2a5298; }
.ma-analyze-button { width: 100%; padding: 1rem; background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%); color: white; border: none; border-radius: 6px; font-size: 1.1rem; font-weight: 600; cursor: pointer; transition: transform 0.2s; }
.ma-analyze-button:hover:not(:disabled) { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(42, 82, 152, 0.3); }
.ma-analyze-button:disabled { opacity: 0.5; cursor: not-allowed; }
.ma-error-message { background: #fee; border: 1px solid #fcc; color: #c33; padding: 1rem; border-radius: 6px; margin-bottom: 1rem; }
.ma-results { background: white; border-radius: 8px; padding: 2rem; box-shadow: 0 2px 8px rgba(0,0,0,0.1); animation: fadeIn 0.5s; }
@keyframes fadeIn { from { opacity: 0; transform: translateY(20px); } to { opacity: 1; transform: translateY(0); } }
.ma-results h2 { margin-top: 0; color: #1e3c72; margin-bottom: 2rem; }
.ma-result-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 1.5rem; }
.ma-result-card { background: #f8f9fa; border-radius: 8px; padding: 1.5rem; border-left: 4px solid #2a5298; }
.ma-result-card h4 { margin-top: 0; color: #1e3c72; font-size: 1.1rem; margin-bottom: 1rem; }
.ma-header-card { grid-column: 1 / -1; background: linear-gradient(135deg, #1e3c72 0%, #2a5298 100%); color: white; border: none; }
.ma-header-card h3 { margin: 0 0 1rem 0; font-size: 1.5rem; }
.ma-metadata-badges { display: flex; gap: 0.5rem; }
.ma-badge { padding: 0.25rem 0.75rem; border-radius: 20px; font-size: 0.85rem; font-weight: 500; }
.ma-badge.ma-domain { background: rgba(255,255,255,0.2); }
.ma-badge.ma-status { background: rgba(255,255,255,0.3); }
.ma-attributes-list { display: flex; flex-wrap: wrap; gap: 0.5rem; }
.ma-attribute-tag { background: #e3f2fd; color: #1976d2; padding: 0.5rem 1rem; border-radius: 6px; font-size: 0.9rem; font-weight: 500; }
.ma-applications-list, .ma-recommendations-list { margin: 0; padding-left: 1.5rem; }
.ma-applications-list li, .ma-recommendations-list li { margin-bottom: 0.75rem; line-height: 1.6; }
.ma-relationships { display: flex; flex-direction: column; gap: 1rem; }
.ma-relationship-item strong { color: #1e3c72; text-transform: capitalize; }
.ma-quality-summary { background: #fff3cd; border-left: 4px solid #ffc107; padding: 1rem; border-radius: 4px; }
.ma-recommendations-card { grid-column: 1 / -1; background: #e8f5e9; border-left-color: #4caf50; }
.ma-metadata-footer { margin-top: 2rem; padding-top: 1rem; border-top: 1px solid #e0e0e0; display: flex; justify-content: space-between; color: #666; }
.ma-domains-info { background: white; border-radius: 8px; padding: 2rem; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
.ma-domains-info h2 { margin-top: 0; color: #1e3c72; margin-bottom: 1rem; }
.ma-intro-text { color: #666; font-size: 1.05rem; line-height: 1.6; margin-bottom: 2rem; }
.ma-domains-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 2rem; }
.ma-domain-card { background: linear-gradient(135deg, #f8f9fa 0%, #ffffff 100%); border-radius: 12px; padding: 2rem; border: 2px solid #e0e0e0; transition: all 0.3s; }
.ma-domain-card:hover { transform: translateY(-5px); box-shadow: 0 8px 20px rgba(0,0,0,0.1); border-color: #2a5298; }
.ma-domain-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; }
.ma-domain-header h3 { margin: 0; color: #1e3c72; text-transform: capitalize; font-size: 1.5rem; }
.ma-domain-icon { font-size: 2rem; }
.ma-domain-description { color: #555; line-height: 1.6; margin-bottom: 1.5rem; }
.ma-domain-section { margin-bottom: 1.5rem; }
.ma-domain-section h4 { color: #1e3c72; font-size: 1rem; margin-bottom: 0.75rem; }
.ma-attributes { display: flex; flex-wrap: wrap; gap: 0.5rem; }
.ma-attr-chip { background: #e3f2fd; color: #1976d2; padding: 0.4rem 0.8rem; border-radius: 6px; font-size: 0.85rem; font-weight: 500; }
.ma-applications { margin: 0; padding-left: 1.25rem; }
.ma-applications li { margin-bottom: 0.5rem; color: #555; line-height: 1.5; }
.ma-loading { text-align: center; padding: 3rem; color: #666; font-size: 1.1rem; }
@media (max-width: 768px) {
  .ma-header-content { flex-direction: column; text-align: center; }
  .ma-ministry-info { text-align: center; margin-top: 1rem; }
  .ma-nav-tabs { flex-direction: column; }
  .ma-nav-tabs button { width: 100%; }
  .ma-button-group { flex-direction: column; }
  .ma-result-grid, .ma-domains-grid { grid-template-columns: 1fr; }
}
""")

create_file(f"{base}/frontend/README.md", """# Frontend Integration

## Installation
1. Copy files to: `your-project/pages/`
2. Install: `npm install axios`
3. Import: `import MetadataAnalyzer from './pages/MetadataAnalyzer';`
4. Use: `<MetadataAnalyzer />`
5. Update API URL in MetadataAnalyzer.js (line 11)
""")

# ==================== BACKEND ====================

create_file(f"{base}/backend/analyzer_api.py", """from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Dict, Any, List
from datetime import datetime

app = FastAPI(title="CMLRE Metadata Analyzer API", version="1.0.0")

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

class MetadataInput(BaseModel):
    metadata: Dict[str, Any]

class DatasetAnalysis(BaseModel):
    dataset_id: str
    domain: str
    title: str
    description: str
    key_attributes: List[str]
    cross_domain_relationships: Dict[str, List[str]]
    research_applications: List[str]
    integration_potential: str
    data_quality_summary: str
    recommendations: List[str]
    spatial_extent: Dict = None
    temporal_extent: Dict = None
    processing_status: str
    generated_at: str

DOMAIN_PROFILES = {
    "oceanographic": {"attributes": ["latitude", "longitude", "depth", "temperature", "salinity"], "applications": ["Climate monitoring", "Ecosystem assessment"], "related": ["taxonomy", "edna"]},
    "taxonomy": {"attributes": ["scientific_name", "family", "genus"], "applications": ["Species inventory", "Conservation"], "related": ["oceanographic", "edna"]},
    "edna": {"attributes": ["sequence_id", "sequence_length"], "applications": ["Non-invasive monitoring"], "related": ["taxonomy", "oceanographic"]},
    "biodiversity": {"attributes": ["species_richness", "diversity"], "applications": ["Ecosystem health"], "related": ["taxonomy", "oceanographic"]}
}

def analyze_metadata(metadata: Dict[str, Any]) -> DatasetAnalysis:
    dataset_id = metadata.get("dataset_id", "unknown")
    domain = metadata.get("domain", "unknown")
    title = metadata.get("title", "Untitled")
    profile = DOMAIN_PROFILES.get(domain, DOMAIN_PROFILES["oceanographic"])
    
    spatial = metadata.get("spatial_coverage", {})
    temporal = metadata.get("temporal_coverage", {})
    
    desc = f"{title} contains {domain} data"
    if spatial.get("marine_zone"):
        desc += f" from the {spatial['marine_zone']}"
    
    relationships = {rd: [f"Links via spatial/temporal keys"] for rd in profile["related"]}
    integration = f"Integrates with {', '.join(profile['related'])}"
    
    processing = metadata.get("processing_stages", [])
    proc_status = f"{processing[-1]['stage']}: {processing[-1]['status']}" if processing else "unknown"
    quality = f"Processing: {proc_status}"
    
    recs = []
    if not title: recs.append("Add title")
    if not spatial.get("lat_min"): recs.append("Add spatial coverage")
    if not recs: recs.append("Metadata OK")
    
    return DatasetAnalysis(
        dataset_id=dataset_id, domain=domain, title=title, description=desc,
        key_attributes=profile["attributes"], cross_domain_relationships=relationships,
        research_applications=profile["applications"], integration_potential=integration,
        data_quality_summary=quality, recommendations=recs, spatial_extent=spatial,
        temporal_extent=temporal, processing_status=proc_status, generated_at=datetime.utcnow().isoformat()
    )

@app.get("/")
def root():
    return {"service": "CMLRE Analyzer", "version": "1.0.0", "status": "online"}

@app.post("/analyze", response_model=DatasetAnalysis)
def analyze(request: MetadataInput):
    try:
        return analyze_metadata(request.metadata)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/domains")
def get_domains():
    return {"domains": [{"name": n, "description": f"{n.capitalize()} domain", "attributes": p["attributes"][:5], "applications": p["applications"]} for n, p in DOMAIN_PROFILES.items()]}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
""")

create_file(f"{base}/backend/requirements.txt", """fastapi==0.104.1
uvicorn[standard]==0.24.0
pydantic==2.5.0
""")

create_file(f"{base}/backend/README.md", """# Backend API

## Quick Start
```bash
pip install -r requirements.txt
python analyzer_api.py
```

Server runs on: http://localhost:8000
API docs: http://localhost:8000/docs

## Endpoints
- POST /analyze - Analyze metadata
- GET /domains - Get supported domains
- GET / - Health check
""")

# ==================== MAIN README ====================

create_file(f"{base}/README.md", """# CMLRE Metadata Analyzer - Integration Package

## Quick Start

### Backend
```bash
cd backend
pip install -r requirements.txt
python analyzer_api.py
```

### Frontend
1. Copy `frontend/` files to your React project's `pages/` folder
2. `npm install axios`
3. Import and use: `import MetadataAnalyzer from './pages/MetadataAnalyzer';`

## Package Contents
- `frontend/` - React component (2 files)
- `backend/` - Standalone FastAPI server
- Documentation in each folder

## Support
For issues, contact: CMLRE Development Team
""")

print("\n" + "="*70)
print("✅ Package Generated Successfully!")
print("="*70)
print(f"\nFolder: {base}/")
print("\nTo create a ZIP file:")
print("\n**Windows PowerShell:**")
print(f'Compress-Archive -Path "{base}" -DestinationPath "cmlre_analyzer.zip"')
print("\n**Windows Command Prompt:**")
print(f'tar -a -c -f cmlre_analyzer.zip {base}')
print("\n**Linux/Mac:**")
print(f"zip -r cmlre_analyzer.zip {base}/")
print("\n" + "="*70)
