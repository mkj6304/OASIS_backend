# Cross-Domain Integration Design Document

## Overview

This design document outlines the integration of the crossdomain module into the OASIS project's data insights tab for scientists. The integration will provide a unified interface for cross-domain marine data analysis, combining OASIS's existing capabilities with the crossdomain module's powerful data correlation and visualization features.

## Architecture

### System Integration Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    OASIS Frontend (React/Vue)                   │
├─────────────────────────────────────────────────────────────────┤
│  Data Insights Tab                                              │
│  ├── Existing Analytics Components                              │
│  └── Cross-Domain Integration Section (NEW)                     │
│      ├── Summary Dashboard                                      │
│      ├── Dataset Explorer                                       │
│      ├── Species Search                                         │
│      ├── Location Search                                        │
│      └── Otolith Gallery                                        │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Integration Layer                            │
├─────────────────────────────────────────────────────────────────┤
│  CrossDomainService (NEW)                                       │
│  ├── API Adapter                                               │
│  ├── Data Transformer                                          │
│  ├── Cache Manager                                             │
│  └── Error Handler                                             │
└─────────────────────────────────────────────────────────────────┘
                              │
                    ┌─────────┴─────────┐
                    ▼                   ▼
┌─────────────────────────┐    ┌─────────────────────────┐
│    OASIS Backend        │    │  CrossDomain Module     │
│                         │    │                         │
│  ├── FastAPI Server     │    │  ├── Flask API Server   │
│  ├── Supabase DB        │    │  ├── Metadata Cache     │
│  ├── Ocean Data         │    │  ├── Otolith Data       │
│  ├── Taxonomy Data      │    │  ├── Integration Engine │
│  ├── Otolith Data       │    │  └── Search Services    │
│  └── eDNA Data          │    │                         │
└─────────────────────────┘    └─────────────────────────┘
```

### Component Architecture

#### 1. CrossDomainIntegration Component (Main Container)
```typescript
interface CrossDomainIntegrationProps {
  userRole: 'scientist' | 'admin' | 'viewer';
  apiConfig: {
    oasisApiUrl: string;
    crossdomainApiUrl: string;
  };
}

interface CrossDomainState {
  currentView: 'summary' | 'explorer' | 'search' | 'otolith';
  loading: boolean;
  error: string | null;
  data: {
    summary: SummaryData;
    datasets: Dataset[];
    searchResults: SearchResults;
    otoliths: OtolithRecord[];
  };
}
```

#### 2. Data Models and Interfaces
```typescript
interface Dataset {
  dataset_id: string;
  title: string;
  domain: 'oceanographic' | 'taxonomy' | 'edna' | 'biodiversity' | 'otolith';
  spatial_coverage: SpatialCoverage;
  temporal_coverage: TemporalCoverage;
  processing_status: ProcessingStatus;
  metadata: Record<string, any>;
}

interface SpatialCoverage {
  lat_min: number;
  lat_max: number;
  lon_min: number;
  lon_max: number;
  depth_min?: number;
  depth_max?: number;
  marine_zone?: string;
}

interface TemporalCoverage {
  start_time: string;
  end_time?: string;
  duration_days?: number;
}

interface OtolithRecord {
  otolithID: string;
  scientific_name: string;
  family: string;
  image_url: string;
  detail_url: string;
  latitude: number;
  longitude: number;
  collection_date: string;
  locality: string;
}

interface SearchResults {
  species: {
    taxonomy: Dataset[];
    otolith: OtolithRecord[];
    edna: any[];
    biodiversity: any[];
  };
  location: {
    oceanographic: Dataset[];
    taxonomy: Dataset[];
    biodiversity: Dataset[];
    otolith: OtolithRecord[];
  };
}
```

## Components and Interfaces

### 1. CrossDomainService (Integration Layer)

```typescript
class CrossDomainService {
  private oasisApi: OasisApiClient;
  private crossdomainApi: CrossDomainApiClient;
  private cache: CacheManager;

  constructor(config: ApiConfig) {
    this.oasisApi = new OasisApiClient(config.oasisApiUrl);
    this.crossdomainApi = new CrossDomainApiClient(config.crossdomainApiUrl);
    this.cache = new CacheManager();
  }

  // Summary and statistics
  async getSummary(): Promise<SummaryData> {
    const cacheKey = 'crossdomain_summary';
    let summary = this.cache.get(cacheKey);
    
    if (!summary) {
      const [oasisSummary, crossdomainSummary] = await Promise.all([
        this.oasisApi.getSummary(),
        this.crossdomainApi.getSummary()
      ]);
      
      summary = this.mergeSummaries(oasisSummary, crossdomainSummary);
      this.cache.set(cacheKey, summary, 300); // 5 minutes
    }
    
    return summary;
  }

  // Dataset operations
  async getDatasetsByDomain(domain: string): Promise<Dataset[]> {
    const [oasisDatasets, crossdomainDatasets] = await Promise.all([
      this.oasisApi.getDatasetsByDomain(domain),
      this.crossdomainApi.getDatasetsByDomain(domain)
    ]);
    
    return this.mergeDatasets(oasisDatasets, crossdomainDatasets);
  }

  async findRelatedDatasets(datasetId: string): Promise<RelatedDatasets> {
    // Check if dataset exists in OASIS or crossdomain
    const source = await this.identifyDatasetSource(datasetId);
    
    if (source === 'oasis') {
      return this.findRelatedFromOasis(datasetId);
    } else {
      return this.crossdomainApi.getRelatedDatasets(datasetId);
    }
  }

  // Search operations
  async searchBySpecies(speciesName: string): Promise<SearchResults> {
    const [oasisResults, crossdomainResults] = await Promise.all([
      this.oasisApi.searchBySpecies(speciesName),
      this.crossdomainApi.searchBySpecies(speciesName)
    ]);
    
    return this.mergeSearchResults(oasisResults, crossdomainResults);
  }

  async searchByLocation(lat: number, lon: number, radius: number): Promise<SearchResults> {
    const [oasisResults, crossdomainResults] = await Promise.all([
      this.oasisApi.searchByLocation(lat, lon, radius),
      this.crossdomainApi.searchByLocation(lat, lon, radius)
    ]);
    
    return this.mergeSearchResults(oasisResults, crossdomainResults);
  }

  // Otolith operations
  async getOtolithGallery(limit: number = 50, offset: number = 0): Promise<OtolithRecord[]> {
    const [oasisOtoliths, crossdomainOtoliths] = await Promise.all([
      this.oasisApi.getOtoliths(limit, offset),
      this.crossdomainApi.getOtoliths(limit, offset)
    ]);
    
    return this.mergeOtoliths(oasisOtoliths, crossdomainOtoliths);
  }

  // Private helper methods
  private mergeSummaries(oasis: any, crossdomain: any): SummaryData {
    return {
      total_datasets: oasis.total_datasets + crossdomain.total_datasets,
      otolith_records: oasis.otolith_records + crossdomain.otolith_records,
      spatial_coverage_available: oasis.spatial_coverage_available + crossdomain.spatial_coverage_available,
      temporal_coverage_available: oasis.temporal_coverage_available + crossdomain.temporal_coverage_available,
      by_domain: this.mergeDomainCounts(oasis.by_domain, crossdomain.by_domain)
    };
  }

  private mergeDatasets(oasisDatasets: Dataset[], crossdomainDatasets: Dataset[]): Dataset[] {
    // Combine and deduplicate datasets
    const combined = [...oasisDatasets, ...crossdomainDatasets];
    const unique = new Map();
    
    combined.forEach(dataset => {
      const key = `${dataset.domain}_${dataset.title}`;
      if (!unique.has(key)) {
        unique.set(key, { ...dataset, source: dataset.dataset_id.includes('oasis') ? 'oasis' : 'crossdomain' });
      }
    });
    
    return Array.from(unique.values());
  }
}
```

### 2. UI Components

#### SummaryDashboard Component
```typescript
interface SummaryDashboardProps {
  summary: SummaryData;
  loading: boolean;
  onRefresh: () => void;
}

const SummaryDashboard: React.FC<SummaryDashboardProps> = ({ summary, loading, onRefresh }) => {
  return (
    <div className="summary-dashboard">
      <div className="summary-header">
        <h2>Cross-Domain Data Integration</h2>
        <button onClick={onRefresh} disabled={loading}>
          {loading ? <Spinner /> : <RefreshIcon />}
        </button>
      </div>
      
      <div className="summary-stats">
        <StatCard 
          title="Total Datasets" 
          value={summary.total_datasets} 
          icon={<DatabaseIcon />}
        />
        <StatCard 
          title="Otolith Records" 
          value={summary.otolith_records} 
          icon={<FishIcon />}
        />
        <StatCard 
          title="Spatially Mapped" 
          value={summary.spatial_coverage_available} 
          icon={<MapIcon />}
        />
        <StatCard 
          title="Time Series" 
          value={summary.temporal_coverage_available} 
          icon={<ClockIcon />}
        />
      </div>
      
      <DomainBreakdown domains={summary.by_domain} />
    </div>
  );
};
```

#### DatasetExplorer Component
```typescript
interface DatasetExplorerProps {
  datasets: Dataset[];
  loading: boolean;
  onDomainFilter: (domain: string) => void;
  onDatasetSelect: (datasetId: string) => void;
}

const DatasetExplorer: React.FC<DatasetExplorerProps> = ({ 
  datasets, 
  loading, 
  onDomainFilter, 
  onDatasetSelect 
}) => {
  const [selectedDomain, setSelectedDomain] = useState<string>('');
  
  const handleDomainChange = (domain: string) => {
    setSelectedDomain(domain);
    onDomainFilter(domain);
  };
  
  return (
    <div className="dataset-explorer">
      <div className="explorer-controls">
        <DomainFilter 
          selectedDomain={selectedDomain}
          onDomainChange={handleDomainChange}
        />
      </div>
      
      {loading ? (
        <LoadingSpinner />
      ) : (
        <DatasetGrid 
          datasets={datasets}
          onDatasetSelect={onDatasetSelect}
        />
      )}
    </div>
  );
};
```

#### SpeciesSearch Component
```typescript
interface SpeciesSearchProps {
  onSearch: (speciesName: string) => void;
  results: SearchResults['species'];
  loading: boolean;
}

const SpeciesSearch: React.FC<SpeciesSearchProps> = ({ onSearch, results, loading }) => {
  const [searchTerm, setSearchTerm] = useState('');
  
  const handleSearch = () => {
    if (searchTerm.trim()) {
      onSearch(searchTerm.trim());
    }
  };
  
  return (
    <div className="species-search">
      <div className="search-controls">
        <input
          type="text"
          placeholder="Enter species name (e.g., Synagrops japonicus)"
          value={searchTerm}
          onChange={(e) => setSearchTerm(e.target.value)}
          onKeyPress={(e) => e.key === 'Enter' && handleSearch()}
        />
        <button onClick={handleSearch} disabled={loading}>
          {loading ? <Spinner /> : 'Search'}
        </button>
      </div>
      
      {results && (
        <SearchResultsDisplay results={results} />
      )}
    </div>
  );
};
```

## Data Models

### Integration Data Flow

```typescript
// Data transformation pipeline
class DataTransformer {
  // Convert OASIS data format to unified format
  transformOasisDataset(oasisData: any): Dataset {
    return {
      dataset_id: `oasis_${oasisData.id}`,
      title: oasisData.title || 'Untitled OASIS Dataset',
      domain: this.mapOasisDomain(oasisData.type),
      spatial_coverage: this.extractSpatialCoverage(oasisData),
      temporal_coverage: this.extractTemporalCoverage(oasisData),
      processing_status: this.mapProcessingStatus(oasisData.status),
      metadata: oasisData.metadata || {}
    };
  }
  
  // Convert crossdomain data format to unified format
  transformCrossdomainDataset(crossdomainData: any): Dataset {
    return {
      dataset_id: `crossdomain_${crossdomainData.dataset_id}`,
      title: crossdomainData.title,
      domain: crossdomainData.domain,
      spatial_coverage: crossdomainData.spatial_coverage,
      temporal_coverage: crossdomainData.temporal_coverage,
      processing_status: crossdomainData.processing_status,
      metadata: crossdomainData
    };
  }
  
  // Merge otolith data from both sources
  mergeOtolithData(oasisOtoliths: any[], crossdomainOtoliths: any[]): OtolithRecord[] {
    const merged: OtolithRecord[] = [];
    
    // Transform OASIS otoliths
    oasisOtoliths.forEach(otolith => {
      merged.push({
        otolithID: otolith.otolith_id,
        scientific_name: otolith.scientific_name,
        family: otolith.family,
        image_url: otolith.storage_path || otolith.original_image_url,
        detail_url: `#/otolith/${otolith.otolith_id}`,
        latitude: otolith.lat,
        longitude: otolith.lon,
        collection_date: otolith.collection_date,
        locality: otolith.locality
      });
    });
    
    // Add crossdomain otoliths
    crossdomainOtoliths.forEach(otolith => {
      merged.push({
        otolithID: otolith.otolithID,
        scientific_name: otolith.scientific_name,
        family: otolith.family,
        image_url: otolith.image_url,
        detail_url: otolith.detail_url,
        latitude: parseFloat(otolith.decimalLatitude),
        longitude: parseFloat(otolith.decimalLongitude),
        collection_date: otolith['Collection Date'],
        locality: otolith.Locality
      });
    });
    
    return merged;
  }
}
```

## Error Handling

### Error Handling Strategy

```typescript
class ErrorHandler {
  handleApiError(error: any, source: 'oasis' | 'crossdomain'): ErrorResponse {
    console.error(`${source} API Error:`, error);
    
    if (error.code === 'NETWORK_ERROR') {
      return {
        type: 'network',
        message: `Unable to connect to ${source} service. Please check your connection.`,
        recoverable: true,
        retryAction: () => this.retryConnection(source)
      };
    }
    
    if (error.code === 'TIMEOUT') {
      return {
        type: 'timeout',
        message: `${source} service is taking too long to respond. Please try again.`,
        recoverable: true,
        retryAction: () => this.retryWithTimeout(source)
      };
    }
    
    return {
      type: 'unknown',
      message: `An error occurred while accessing ${source} data.`,
      recoverable: false,
      details: error.message
    };
  }
  
  handleDataMergeError(error: any): ErrorResponse {
    return {
      type: 'data_merge',
      message: 'Error combining data from multiple sources. Some results may be incomplete.',
      recoverable: true,
      partialData: true
    };
  }
}
```

## Testing Strategy

### Unit Tests
```typescript
describe('CrossDomainService', () => {
  let service: CrossDomainService;
  let mockOasisApi: jest.Mocked<OasisApiClient>;
  let mockCrossdomainApi: jest.Mocked<CrossDomainApiClient>;
  
  beforeEach(() => {
    mockOasisApi = createMockOasisApi();
    mockCrossdomainApi = createMockCrossdomainApi();
    service = new CrossDomainService(mockConfig);
  });
  
  describe('getSummary', () => {
    it('should merge summaries from both APIs', async () => {
      mockOasisApi.getSummary.mockResolvedValue(mockOasisSummary);
      mockCrossdomainApi.getSummary.mockResolvedValue(mockCrossdomainSummary);
      
      const result = await service.getSummary();
      
      expect(result.total_datasets).toBe(
        mockOasisSummary.total_datasets + mockCrossdomainSummary.total_datasets
      );
    });
    
    it('should handle API failures gracefully', async () => {
      mockOasisApi.getSummary.mockRejectedValue(new Error('Network error'));
      mockCrossdomainApi.getSummary.mockResolvedValue(mockCrossdomainSummary);
      
      const result = await service.getSummary();
      
      expect(result).toEqual(mockCrossdomainSummary);
    });
  });
  
  describe('searchBySpecies', () => {
    it('should merge search results from both sources', async () => {
      const speciesName = 'Synagrops japonicus';
      mockOasisApi.searchBySpecies.mockResolvedValue(mockOasisResults);
      mockCrossdomainApi.searchBySpecies.mockResolvedValue(mockCrossdomainResults);
      
      const result = await service.searchBySpecies(speciesName);
      
      expect(result.species.otolith).toHaveLength(
        mockOasisResults.otolith.length + mockCrossdomainResults.otolith.length
      );
    });
  });
});
```

### Integration Tests
```typescript
describe('CrossDomain Integration', () => {
  it('should integrate with real OASIS API', async () => {
    const service = new CrossDomainService(realConfig);
    const summary = await service.getSummary();
    
    expect(summary).toHaveProperty('total_datasets');
    expect(summary.total_datasets).toBeGreaterThan(0);
  });
  
  it('should handle crossdomain API integration', async () => {
    const service = new CrossDomainService(realConfig);
    const datasets = await service.getDatasetsByDomain('oceanographic');
    
    expect(Array.isArray(datasets)).toBe(true);
  });
});
```

## Performance Optimization

### Caching Strategy
```typescript
class CacheManager {
  private cache = new Map<string, CacheEntry>();
  private readonly DEFAULT_TTL = 300; // 5 minutes
  
  set(key: string, data: any, ttl: number = this.DEFAULT_TTL): void {
    this.cache.set(key, {
      data,
      timestamp: Date.now(),
      ttl: ttl * 1000
    });
  }
  
  get(key: string): any | null {
    const entry = this.cache.get(key);
    
    if (!entry) return null;
    
    if (Date.now() - entry.timestamp > entry.ttl) {
      this.cache.delete(key);
      return null;
    }
    
    return entry.data;
  }
  
  invalidate(pattern: string): void {
    for (const key of this.cache.keys()) {
      if (key.includes(pattern)) {
        this.cache.delete(key);
      }
    }
  }
}
```

### Lazy Loading and Pagination
```typescript
class DatasetPaginator {
  private pageSize = 20;
  private loadedPages = new Set<number>();
  
  async loadPage(page: number, domain?: string): Promise<Dataset[]> {
    if (this.loadedPages.has(page)) {
      return this.getCachedPage(page);
    }
    
    const offset = page * this.pageSize;
    const datasets = await this.service.getDatasetsByDomain(domain, this.pageSize, offset);
    
    this.cachePage(page, datasets);
    this.loadedPages.add(page);
    
    return datasets;
  }
}
```

This design provides a comprehensive integration strategy that maintains the existing OASIS functionality while adding powerful cross-domain capabilities through the crossdomain module. The architecture ensures scalability, maintainability, and a seamless user experience for scientists conducting marine research.