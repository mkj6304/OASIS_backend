import React, { useState, useEffect } from 'react';
import axios from 'axios';
import './DomainsInfo.css';

function DomainsInfo() {
  const [domains, setDomains] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchDomains();
  }, []);

  const fetchDomains = async () => {
    try {
      const response = await axios.get('http://localhost:8000/domains');
      setDomains(response.data.domains);
    } catch (error) {
      console.error('Failed to fetch domains:', error);
    } finally {
      setLoading(false);
    }
  };

  if (loading) {
    return <div className="loading">Loading domains...</div>;
  }

  return (
    <div className="domains-info">
      <h2>Supported Domains</h2>
      <p className="intro-text">
        The CMLRE Metadata Analyzer supports four primary marine science domains,
        each with specialized analysis capabilities and cross-domain integration.
      </p>

      <div className="domains-grid">
        {domains.map((domain, idx) => (
          <div key={idx} className="domain-card">
            <div className="domain-header">
              <h3>{domain.name}</h3>
              <span className="domain-icon">🔬</span>
            </div>
            
            <p className="domain-description">{domain.description}</p>
            
            <div className="domain-section">
              <h4>Key Attributes</h4>
              <div className="attributes">
                {domain.attributes.map((attr, aidx) => (
                  <span key={aidx} className="attr-chip">{attr}</span>
                ))}
              </div>
            </div>
            
            <div className="domain-section">
              <h4>Research Applications</h4>
              <ul className="applications">
                {domain.applications.map((app, aidx) => (
                  <li key={aidx}>{app}</li>
                ))}
              </ul>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default DomainsInfo;
