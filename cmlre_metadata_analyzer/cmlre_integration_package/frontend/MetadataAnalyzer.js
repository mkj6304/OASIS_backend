import React, { useState, useEffect } from 'react';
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
