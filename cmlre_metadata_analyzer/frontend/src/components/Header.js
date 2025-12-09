import React from 'react';
import './Header.css';

function Header() {
  return (
    <header className="header">
      <div className="header-content">
        <div className="logo-section">
          <h1>CMLRE Marine Metadata Analyzer</h1>
          <p className="subtitle">AI-Powered Analysis for Marine Biodiversity Data</p>
        </div>
        <div className="ministry-info">
          <p>Centre for Marine Living Resources and Ecology</p>
          <p className="ministry-name">Ministry of Earth Sciences, Government of India</p>
        </div>
      </div>
    </header>
  );
}

export default Header;
