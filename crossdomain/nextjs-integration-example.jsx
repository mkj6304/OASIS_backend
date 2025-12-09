// Example: How to integrate into Next.js pages folder
// File: pages/dashboard.jsx or pages/dashboard/index.jsx

import Head from 'next/head';
import { useEffect } from 'react';

export default function MarineDashboard() {
  useEffect(() => {
    // Initialize dashboard after component mounts
    if (typeof window !== 'undefined') {
      // Dashboard will auto-initialize from the script
      // Or manually initialize:
      // window.dashboard = new CrossDomainDashboard('http://localhost:5000/api');
    }
  }, []);

  return (
    <>
      <Head>
        <title>Marine Data Integration Dashboard</title>
        <link rel="stylesheet" href="/dashboard.css" />
      </Head>

      <div className="dashboard-container">
        {/* Header */}
        <div className="dashboard-header">
          <h1>🌊 Marine Data Integration Hub</h1>
          <p>Cross-domain analysis of Oceanography, Taxonomy, eDNA, Otolith & Biodiversity data</p>
        </div>

        {/* Navigation */}
        <div className="dashboard-nav">
          <button id="nav-summary" className="nav-btn active">📊 Summary</button>
          <button id="nav-explorer" className="nav-btn">🔍 Dataset Explorer</button>
          <button id="nav-search" className="nav-btn">🔎 Advanced Search</button>
          <button id="nav-otolith" className="nav-btn">🐟 Otolith Gallery</button>
        </div>

        {/* Summary View */}
        <div id="summary-view" className="view">
          <h2>Integration Summary</h2>
          <div id="summary-stats" className="summary-stats">
            {/* Stats will be loaded here */}
          </div>
          <div className="domain-breakdown">
            <h3>Datasets by Domain</h3>
            <div id="domain-breakdown">
              {/* Domain breakdown will be loaded here */}
            </div>
          </div>
        </div>

        {/* Explorer View */}
        <div id="explorer-view" className="view hidden">
          <h2>Dataset Explorer</h2>
          <div className="explorer-controls">
            <select id="domain-filter">
              <option value="">All Domains</option>
            </select>
          </div>
          <div id="dataset-results">
            {/* Datasets will be loaded here */}
          </div>
        </div>

        {/* Search View */}
        <div id="search-view" className="view hidden">
          <h2>Advanced Search</h2>
          
          {/* Species Search */}
          <div className="search-section">
            <h3>🔬 Search by Species</h3>
            <div className="search-controls">
              <input type="text" id="species-search-input" 
                     placeholder="Enter species name (e.g., Synagrops japonicus)" />
              <button id="search-species-btn">Search</button>
            </div>
            <div id="species-results"></div>
          </div>

          {/* Location Search */}
          <div className="search-section">
            <h3>📍 Search by Location</h3>
            <div className="search-controls">
              <input type="number" id="lat-input" 
                     placeholder="Latitude" step="0.0001" />
              <input type="number" id="lon-input" 
                     placeholder="Longitude" step="0.0001" />
              <input type="number" id="radius-input" 
                     placeholder="Radius (km)" defaultValue="50" min="1" />
              <button id="search-location-btn">Search</button>
            </div>
            <div id="location-results"></div>
          </div>
        </div>

        {/* Otolith View */}
        <div id="otolith-view" className="view hidden">
          <h2>Otolith Gallery</h2>
          <div id="otolith-gallery">
            {/* Otolith gallery will be loaded here */}
          </div>
        </div>
      </div>

      {/* Load the dashboard JavaScript */}
      <script src="/dashboard.js"></script>
    </>
  );
}

// Alternative: If you want to use CSS Modules
// Create dashboard.module.css and import it:
// import styles from '../styles/dashboard.module.css'
// Then use className={styles.dashboardContainer} etc.

/*
SETUP INSTRUCTIONS FOR NEXT.JS:

1. Copy files to your Next.js project:
   - dashboard.css → public/dashboard.css (or styles/dashboard.css)
   - dashboard.js → public/dashboard.js (or lib/dashboard.js)
   - cross_domain_api.py → backend/cross_domain_api.py

2. Start the Python API:
   cd backend
   python cross_domain_api.py

3. Configure API URL:
   In dashboard.js, change:
   constructor(apiBaseUrl = 'http://localhost:5000/api')
   
   Or in _app.js:
   <script>
     window.API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:5000/api';
   </script>

4. Run Next.js:
   npm run dev

5. Navigate to:
   http://localhost:3000/dashboard
*/
