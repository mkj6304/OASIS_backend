import React, { useState } from 'react';
import Header from './components/Header';
import MetadataUploader from './pages/MetadataUploader';
import AnalysisResults from './pages/AnalysisResults';
import DomainsInfo from './pages/DomainsInfo';
import './styles/App.css';

function App() {
  const [activeTab, setActiveTab] = useState('analyzer');
  const [analysisResult, setAnalysisResult] = useState(null);

  return (
    <div className="app">
      <Header />
      
      <nav className="nav-tabs">
        <button 
          className={activeTab === 'analyzer' ? 'active' : ''}
          onClick={() => setActiveTab('analyzer')}
        >
          Metadata Analyzer
        </button>
        <button 
          className={activeTab === 'domains' ? 'active' : ''}
          onClick={() => setActiveTab('domains')}
        >
          Supported Domains
        </button>
      </nav>

      <div className="content">
        {activeTab === 'analyzer' && (
          <>
            <MetadataUploader onAnalysisComplete={setAnalysisResult} />
            {analysisResult && <AnalysisResults data={analysisResult} />}
          </>
        )}
        
        {activeTab === 'domains' && <DomainsInfo />}
      </div>
    </div>
  );
}

export default App;
