import React, { useState } from 'react';
import axios from 'axios';
import './MetadataUploader.css';

function MetadataUploader({ onAnalysisComplete }) {
  const [jsonInput, setJsonInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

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
      
      const response = await axios.post('http://localhost:8000/analyze', {
        metadata: metadata
      });
      
      onAnalysisComplete(response.data);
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
      "title": "Arabian Sea Oceanographic Survey 2024",
      "spatial_coverage": {
        "lat_min": 15.5,
        "lat_max": 15.7,
        "lon_min": 72.8,
        "lon_max": 73.0,
        "marine_zone": "Arabian Sea"
      },
      "temporal_coverage": {
        "start_time": "2024-01-01T00:00:00",
        "end_time": "2024-12-31T23:59:59"
      },
      "processing_stages": [
        {"stage": "standardization", "status": "completed"}
      ]
    };
    setJsonInput(JSON.stringify(sample, null, 2));
  };

  return (
    <div className="metadata-uploader">
      <h2>Upload or Paste Metadata</h2>
      
      <div className="upload-section">
        <div className="button-group">
          <label className="upload-button">
            Upload JSON File
            <input 
              type="file" 
              accept=".json"
              onChange={handleFileUpload}
              style={{ display: 'none' }}
            />
          </label>
          
          <button className="sample-button" onClick={loadSample}>
            Load Sample Data
          </button>
        </div>
        
        <textarea
          className="json-input"
          value={jsonInput}
          onChange={(e) => setJsonInput(e.target.value)}
          placeholder="Paste your metadata JSON here..."
          rows={15}
        />
        
        {error && <div className="error-message">{error}</div>}
        
        <button 
          className="analyze-button"
          onClick={handleAnalyze}
          disabled={loading || !jsonInput}
        >
          {loading ? 'Analyzing...' : 'Analyze Metadata'}
        </button>
      </div>
    </div>
  );
}

export default MetadataUploader;
