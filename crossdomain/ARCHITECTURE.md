# 🏗️ System Architecture

## Overview

The Cross-Domain Marine Data Integration System consists of three main layers:

```
┌─────────────────────────────────────────────────────────────┐
│                    FRONTEND LAYER                           │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  Dashboard UI (dashboard.html + dashboard.js + .css)  │  │
│  │  - Summary View                                       │  │
│  │  - Dataset Explorer                                   │  │
│  │  - Advanced Search                                    │  │
│  │  - Otolith Gallery                                    │  │
│  └───────────────────────────────────────────────────────┘  │
└──────────────────────┬──────────────────────────────────────┘
                       │ HTTP/AJAX Requests
                       ↓
┌─────────────────────────────────────────────────────────────┐
│                    API LAYER (Flask)                        │
│  ┌───────────────────────────────────────────────────────┐  │
│  │  RESTful Endpoints (cross_domain_api.py)             │  │
│  │  /api/summary      → Get statistics                  │  │
│  │  /api/datasets/    → List datasets by domain         │  │
│  │  /api/related/     → Find cross-domain links         │  │
│  │  /api/search/      → Species & location search       │  │
│  │  /api/otolith/     → Otolith catalog access          │  │
│  └───────────────────────────────────────────────────────┘  │
└──────────────────────┬──────────────────────────────────────┘
                       │ File System Access
                       ↓
┌─────────────────────────────────────────────────────────────┐
│                    DATA LAYER                               │
│  ┌─────────────────┐  ┌──────────────┐  ┌───────────────┐  │
│  │ Metadata JSONs  │  │  Datasets    │  │ Otolith CSV   │  │
│  │ (/mnt/project)  │  │ (Datasets/)  │  │ (uploads/)    │  │
│  │ - Oceanographic │  │ - CSV files  │  │ - Images      │  │
│  │ - Taxonomy      │  │ - FASTA      │  │ - Metadata    │  │
│  │ - eDNA          │  │ - Excel      │  │               │  │
│  │ - Biodiversity  │  │              │  │               │  │
│  └─────────────────┘  └──────────────┘  └───────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

---

## Data Flow

### 1. Initial Load

```
User Opens Dashboard
       ↓
JavaScript Initializes (dashboard.js)
       ↓
Fetch /api/summary
       ↓
Python API loads metadata from /mnt/project
       ↓
Returns: Total datasets, domain breakdown, statistics
       ↓
Dashboard renders summary view
```

### 2. Cross-Domain Integration

```
User selects Oceanographic Dataset
       ↓
Fetch /api/dataset/{dataset_id}
       ↓
Fetch /api/related/{dataset_id}
       ↓
Python API:
  - Loads dataset metadata
  - Calculates spatial overlap with all other datasets
  - Calculates temporal overlap
  - Scores each relationship
       ↓
Returns: Related datasets grouped by domain
       ↓
Dashboard displays integration links
```

### 3. Species Search

```
User searches "Synagrops japonicus"
       ↓
Fetch /api/search/species?name=...
       ↓
Python API:
  - Searches otolith CSV
  - Searches taxonomy metadata
  - Searches eDNA sequences (if available)
       ↓
Returns: Matching records with images, locations
       ↓
Dashboard displays results in grid
```

---

## Key Components

### Frontend (dashboard.js)

```javascript
class CrossDomainDashboard {
    // Main dashboard controller
    - apiCall()              → Makes HTTP requests
    - renderSummary()        → Shows statistics
    - renderDatasets()       → Displays dataset cards
    - viewDatasetDetails()   → Opens modal with cross-domain links
    - searchBySpecies()      → Species query
    - searchByLocation()     → Geographic query
}
```

### Backend (cross_domain_api.py)

```python
class CrossDomainIntegrator {
    // Core integration engine
    - load_all_metadata()        → Loads JSON files
    - load_otolith_data()        → Loads CSV catalog
    - find_related_datasets()    → Finds cross-domain links
    - calculate_overlap()        → Scores spatial/temporal match
    - search_by_species()        → Multi-domain species search
    - search_by_location()       → Geographic radius search
}
```

---

## Integration Algorithm

### Spatial Overlap Score (0-100)

```python
def calculate_overlap(spatial1, spatial2):
    # 1. Calculate latitude overlap
    lat_overlap = range_intersection(
        spatial1['lat_min'], spatial1['lat_max'],
        spatial2['lat_min'], spatial2['lat_max']
    )
    
    # 2. Calculate longitude overlap
    lon_overlap = range_intersection(
        spatial1['lon_min'], spatial1['lon_max'],
        spatial2['lon_min'], spatial2['lon_max']
    )
    
    # 3. Score: 50 points for lat + 50 points for lon
    score = (lat_overlap * 50) + (lon_overlap * 50)
    
    return score  # 0-100
```

### Temporal Overlap Score (0-30)

```python
def calculate_temporal_overlap(temporal1, temporal2):
    # 1. Parse date ranges
    start1, end1 = parse_dates(temporal1)
    start2, end2 = parse_dates(temporal2)
    
    # 2. Find overlap period
    overlap_start = max(start1, start2)
    overlap_end = min(end1, end2)
    
    # 3. Score: 30 points if any overlap
    if overlap_start <= overlap_end:
        return 30
    return 0
```

### Total Match Score

```
Total Score = Spatial Score (0-100) + Temporal Score (0-30)
Maximum = 130 points

Interpretation:
- 100+ = Strong match (same region, same time)
- 50-99 = Moderate match (partial overlap)
- 1-49 = Weak match (minimal overlap)
- 0 = No match
```

---

## Data Structures

### Metadata JSON Format

```json
{
  "dataset_id": "uuid-string",
  "domain": "oceanographic|taxonomy|edna|biodiversity",
  "title": "Dataset Title",
  "spatial_coverage": {
    "lat_min": 15.5,
    "lat_max": 15.7,
    "lon_min": 72.8,
    "lon_max": 73.0,
    "depth_min": 10.0,
    "depth_max": 200.0,
    "marine_zone": "Arabian Sea"
  },
  "temporal_coverage": {
    "start_time": "2024-01-01T10:00:00Z",
    "end_time": "2024-12-31T18:00:00Z",
    "duration_days": 365
  },
  "processing_stages": [
    {"stage": "standardization", "status": "completed"}
  ]
}
```

### Otolith CSV Format

```csv
family,otolithID,scientific_name,locality,image_url,decimalLatitude,decimalLongitude
Acropomatidae,CMLRE/OTL/00001,Synagrops japonicus,Off Andaman,https://...,11.165,92.318
```

---

## API Endpoints Reference

| Endpoint | Method | Parameters | Returns |
|----------|--------|------------|---------|
| `/api/health` | GET | - | Server status |
| `/api/summary` | GET | - | Statistics & counts |
| `/api/domains` | GET | - | List of domains |
| `/api/datasets/{domain}` | GET | domain | Datasets in domain |
| `/api/dataset/{id}` | GET | id | Full dataset metadata |
| `/api/related/{id}` | GET | id | Related datasets |
| `/api/search/species` | GET | name | Species matches |
| `/api/search/location` | GET | lat, lon, radius | Nearby datasets |
| `/api/otolith/all` | GET | limit, offset | Paginated otoliths |

---

## File Organization

```
Project Root/
│
├── Backend/
│   ├── cross_domain_api.py       # Flask API server
│   ├── requirements.txt          # Python packages
│   └── start.sh                  # Start script
│
├── Frontend/
│   ├── dashboard.html            # HTML template
│   ├── dashboard.js              # JavaScript logic
│   └── dashboard.css             # Styling
│
├── Data/
│   ├── /mnt/project/             # Metadata JSONs
│   │   ├── Arabian_Sea_*_metadata.json
│   │   ├── Fish_Species_*_metadata.json
│   │   └── ...
│   │
│   ├── /home/claude/Datasets/    # Actual data files
│   │   ├── Oceanography.csv
│   │   ├── WORMS_taxonomy1.csv
│   │   ├── edna_50mb.fa
│   │   └── ...
│   │
│   └── /mnt/user-data/uploads/   # Otolith data
│       └── indobis_otolith_full_details.csv
│
└── Documentation/
    ├── README.md                 # Getting started
    ├── DEPLOYMENT.md             # Production guide
    └── ARCHITECTURE.md           # This file
```

---

## Performance Considerations

### 1. Metadata Caching

```python
# Metadata loaded once at startup
self.metadata_cache = {}  # Stored in memory
# ~30 datasets × 5KB = ~150KB RAM
```

### 2. Lazy Loading

```javascript
// Frontend loads data on demand
- Summary: Loaded on page load
- Datasets: Loaded when switching to explorer
- Otoliths: Loaded when opening gallery
- Search results: Loaded on search
```

### 3. Pagination

```python
# Large datasets paginated
@app.route('/api/otolith/all')
def get_all_otoliths():
    limit = request.args.get('limit', 100)
    offset = request.args.get('offset', 0)
    # Returns subset, not all records
```

---

## Security Model

### Current (Development)

- Open CORS (allows all origins)
- No authentication
- No rate limiting
- Suitable for internal use/testing

### Production Recommendations

1. **Restrict CORS**
   ```python
   CORS(app, origins=['https://yourdomain.com'])
   ```

2. **Add API Keys**
   ```python
   @require_api_key
   def protected_endpoint():
       # ...
   ```

3. **Rate Limiting**
   ```python
   @limiter.limit("100 per hour")
   def search_endpoint():
       # ...
   ```

4. **HTTPS Only**
   ```nginx
   server {
       listen 443 ssl;
       # SSL config...
   }
   ```

---

## Scalability

### Current Capacity

- **Datasets**: ~50 datasets (limited by memory)
- **Otoliths**: ~10,000 records (CSV-based)
- **Requests**: ~100 concurrent users (Flask default)

### Scaling Options

1. **Horizontal Scaling**
   - Multiple API servers behind load balancer
   - Shared database for metadata
   - Redis for caching

2. **Database Migration**
   - PostgreSQL for metadata
   - MongoDB for flexible schemas
   - Elasticsearch for full-text search

3. **Microservices**
   ```
   API Gateway
   ├── Metadata Service
   ├── Search Service
   ├── Integration Service
   └── Otolith Service
   ```

---

## Extension Points

### Adding New Domains

1. Add domain color in CSS:
   ```css
   .dataset-domain.morphology {
       background: #color;
   }
   ```

2. Update integration keys in Python:
   ```python
   DOMAIN_KEYS = {
       'morphology': ['specimen_id', 'measurement_date']
   }
   ```

### Adding New Search Types

1. Add backend endpoint:
   ```python
   @app.route('/api/search/depth')
   def search_by_depth():
       # Search logic
   ```

2. Add frontend UI:
   ```html
   <div class="search-section">
       <h3>Search by Depth</h3>
       <!-- Form fields -->
   </div>
   ```

3. Wire up JavaScript:
   ```javascript
   searchByDepth() {
       const depth = document.getElementById('depth-input').value;
       this.apiCall(`/search/depth?depth=${depth}`);
   }
   ```

---

## Technology Stack

### Backend
- **Python 3.7+** - Core language
- **Flask** - Web framework
- **Flask-CORS** - Cross-origin support
- **JSON** - Metadata storage
- **CSV** - Otolith catalog

### Frontend
- **Vanilla JavaScript** - No frameworks (portable)
- **CSS3** - Modern styling with Grid/Flexbox
- **HTML5** - Semantic markup
- **Fetch API** - AJAX requests

### Data Formats
- **JSON** - Metadata
- **CSV** - Tabular data
- **FASTA** - DNA sequences
- **XLSX** - Excel files

---

## Future Enhancements

1. **Real-time Updates**
   - WebSocket connections
   - Live data streaming
   - Collaborative features

2. **Advanced Analytics**
   - Statistical correlations
   - Machine learning predictions
   - Pattern detection

3. **Visualization**
   - Interactive maps (Leaflet)
   - Time series charts (D3.js)
   - 3D visualizations

4. **Export Capabilities**
   - CSV/Excel export
   - GeoJSON for GIS
   - API for programmatic access

5. **User Management**
   - Authentication
   - Saved queries
   - Bookmarked datasets
   - Sharing capabilities

---

**Architecture designed for simplicity, performance, and extensibility.**
