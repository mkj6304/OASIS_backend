import React from 'react';
import './AnalysisResults.css';

function AnalysisResults({ data }) {
  if (!data) return null;

  return (
    <div className="analysis-results">
      <h2>Analysis Results</h2>
      
      <div className="result-grid">
        <div className="result-card header-card">
          <h3>{data.title}</h3>
          <div className="metadata-badges">
            <span className="badge domain">{data.domain}</span>
            <span className="badge status">{data.processing_status}</span>
          </div>
        </div>

        <div className="result-card">
          <h4>Description</h4>
          <p>{data.description}</p>
        </div>

        <div className="result-card">
          <h4>Key Attributes</h4>
          <div className="attributes-list">
            {data.key_attributes.map((attr, idx) => (
              <span key={idx} className="attribute-tag">{attr}</span>
            ))}
          </div>
        </div>

        <div className="result-card">
          <h4>Research Applications</h4>
          <ul className="applications-list">
            {data.research_applications.map((app, idx) => (
              <li key={idx}>{app}</li>
            ))}
          </ul>
        </div>

        <div className="result-card">
          <h4>Cross-Domain Relationships</h4>
          <div className="relationships">
            {Object.entries(data.cross_domain_relationships).map(([domain, relations], idx) => (
              <div key={idx} className="relationship-item">
                <strong>{domain}:</strong>
                <ul>
                  {relations.map((rel, ridx) => (
                    <li key={ridx}>{rel}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>

        <div className="result-card">
          <h4>Integration Potential</h4>
          <p>{data.integration_potential}</p>
        </div>

        <div className="result-card">
          <h4>Data Quality Summary</h4>
          <p className="quality-summary">{data.data_quality_summary}</p>
        </div>

        <div className="result-card recommendations-card">
          <h4>Recommendations</h4>
          <ul className="recommendations-list">
            {data.recommendations.map((rec, idx) => (
              <li key={idx}>{rec}</li>
            ))}
          </ul>
        </div>

        {data.spatial_extent && (
          <div className="result-card">
            <h4>Spatial Coverage</h4>
            <div className="extent-grid">
              {Object.entries(data.spatial_extent).map(([key, value]) => (
                value !== null && (
                  <div key={key} className="extent-item">
                    <span className="extent-label">{key}:</span>
                    <span className="extent-value">{value}</span>
                  </div>
                )
              ))}
            </div>
          </div>
        )}

        {data.temporal_extent && (
          <div className="result-card">
            <h4>Temporal Coverage</h4>
            <div className="extent-grid">
              {Object.entries(data.temporal_extent).map(([key, value]) => (
                value !== null && (
                  <div key={key} className="extent-item">
                    <span className="extent-label">{key}:</span>
                    <span className="extent-value">{value}</span>
                  </div>
                )
              ))}
            </div>
          </div>
        )}
      </div>

      <div className="metadata-footer">
        <small>Generated at: {new Date(data.generated_at).toLocaleString()}</small>
        <small>Dataset ID: {data.dataset_id}</small>
      </div>
    </div>
  );
}

export default AnalysisResults;
