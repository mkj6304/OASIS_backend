# Cross-Domain Marine Data Integration System

A comprehensive system for integrating and querying oceanographic, taxonomy, eDNA, otolith, and biodiversity data with spatial and temporal correlation capabilities.

## 🌟 Features

- **Cross-Domain Integration**: Automatically correlates datasets across 5 marine data domains
- **Spatial & Temporal Matching**: Finds related datasets based on geographic and time overlap
- **Species Search**: Search across all domains by species name
- **Location-Based Query**: Find all data within a geographic radius
- **Otolith Gallery**: Browse and search marine fish otolith records with images
- **Interactive Dashboard**: Clean, modern UI for data exploration
- **RESTful API**: Backend API for programmatic access

## 📁 Files Included

1. **cross_domain_api.py** - Backend Flask API server
2. **dashboard.js** - Frontend JavaScript (single file)
3. **dashboard.css** - Styling (single file)
4. **dashboard.html** - Example HTML integration template

## 🚀 Quick Start

### Backend Setup

1. **Install Dependencies**:
```bash
pip install flask flask-cors --break-system-packages
```

2. **Start the API Server**:
```bash
python cross_domain_api.py
```

The API will start on `http://localhost:5000`

### Frontend Integration

#### Option 1: Standalone HTML Page
Simply open `dashboard.html` in your browser (after starting the backend).

#### Option 2: Integration into Your Main Application

Add to your existing HTML page:

```html
<!-- In your <head> -->
<link rel="stylesheet" href="path/to/dashboard.css">

<!-- In your <body> where you want the dashboard -->
<div class="dashboard-container">
    <!-- Copy content from dashboard.html -->
</div>

<!-- Before closing </body> -->
<script src="path/to/dashboard.js"></script>
<script>
    // Initialize with your API URL
    const dashboard = new CrossDomainDashboard('http://your-api-url:5000/api');
</script>
```

## 🔌 API Endpoints

### Core Endpoints

- `GET /api/health` - Health check
- `GET /api/summary` - Get integration summary with stats
- `GET /api/domains` - List all available domains

### Dataset Endpoints

- `GET /api/datasets/<domain>` - Get all datasets for a domain
- `GET /api/dataset/<dataset_id>` - Get detailed dataset information
- `GET /api/related/<dataset_id>` - Find related datasets across domains

### Search Endpoints

- `GET /api/search/species?name=<species_name>` - Search by species
- `GET /api/search/location?lat=<lat>&lon=<lon>&radius=<km>` - Location search

### Otolith Endpoints

- `GET /api/otolith/all?limit=<n>&offset=<m>` - Get all otoliths (paginated)
- `GET /api/otolith/species/<species_name>` - Get otoliths for species

## 📊 Data Domains

The system integrates data from 5 domains:

1. **Oceanographic** - Physical/chemical ocean measurements (temp, salinity, pH, etc.)
2. **Taxonomy** - Species classification and identification data
3. **eDNA** - Environmental DNA sequences from water samples
4. **Biodiversity** - Species abundance and ecosystem surveys
5. **Otolith** - Fish otolith morphology with images and metadata

## 🔗 Cross-Domain Integration

The system automatically finds related datasets using:

- **Spatial Overlap**: Geographic bounding box intersection
- **Temporal Overlap**: Time range intersection
- **Species Linkage**: Common species across datasets
- **Integration Keys**: Station IDs, site IDs, cruise IDs, etc.

Example: When viewing an oceanographic dataset, the system shows:
- Taxonomy datasets from the same region/time
- eDNA samples collected nearby
- Otolith records from matching species
- Biodiversity surveys in the area

## 🎨 Customization

### Changing Colors

Edit CSS variables in `dashboard.css`:

```css
:root {
    --primary-color: #2563eb;    /* Main brand color */
    --secondary-color: #10b981;  /* Accent color */
    --danger-color: #ef4444;     /* Error color */
    /* ... etc */
}
```

### Changing API URL

In your HTML:

```javascript
const dashboard = new CrossDomainDashboard('http://your-api-url:5000/api');
```

### Adding Custom Domains

Edit the domain colors in `dashboard.css`:

```css
.dataset-domain.your-domain {
    background: #your-color;
    color: #text-color;
}
```

## 📱 Responsive Design

The dashboard is fully responsive and works on:
- Desktop (1400px+)
- Tablet (768px - 1400px)
- Mobile (< 768px)

## 🔍 Search Examples

### Species Search
```
Search: "Synagrops japonicus"
Returns: Otolith images, taxonomy records, eDNA matches
```

### Location Search
```
Latitude: 15.5
Longitude: 72.8
Radius: 50km
Returns: All datasets within 50km of coordinates
```

### Dataset Explorer
- Filter by domain
- View spatial/temporal coverage
- Find related datasets automatically

## 🗺️ Integration Keys

The system uses these keys to link data:

- `spatial_grid` - Geographic grid cell
- `latitude`, `longitude` - Exact coordinates
- `datetime`, `collection_date` - Temporal matching
- `species_name`, `scientific_name` - Species linkage
- `station_id`, `site_id`, `cruise_id` - Station linkage

## 📈 Example Use Cases

### 1. Environmental Impact Study
```
1. Select oceanographic dataset from Arabian Sea
2. View related taxonomy data (same time/location)
3. Check eDNA sequences from matching samples
4. Compare with biodiversity indices
```

### 2. Species Distribution Analysis
```
1. Search for species: "Alepocephalus bicolor"
2. View otolith morphology and images
3. Find oceanographic conditions at collection sites
4. Correlate with eDNA presence/absence
```

### 3. Time Series Analysis
```
1. Filter datasets by time range
2. Find spatially overlapping datasets
3. Export related data for statistical analysis
```

## 🛠️ Development

### Adding New Features

The system is modular. To add features:

1. **Backend**: Add new routes in `cross_domain_api.py`
2. **Frontend**: Add methods to `CrossDomainDashboard` class
3. **UI**: Update `dashboard.html` and `dashboard.css`

### Data Format Requirements

New datasets should include:
- `dataset_id` - Unique identifier
- `domain` - One of the 5 domains
- `spatial_coverage` - Lat/lon bounds
- `temporal_coverage` - Start/end times

## 🐛 Troubleshooting

### API Not Connecting
- Check if Flask server is running on port 5000
- Verify CORS is enabled (flask-cors installed)
- Check browser console for errors

### No Data Showing
- Ensure metadata files are in `/mnt/project/`
- Check otolith CSV is at correct path
- Verify API endpoints return data (test with curl)

### Styling Issues
- Clear browser cache
- Check CSS file is loaded correctly
- Verify no CSS conflicts with main site

## 📄 License

This system is provided for marine research and data integration purposes.

## 🤝 Support

For issues or questions:
1. Check API health: `http://localhost:5000/api/health`
2. Review browser console for errors
3. Check Flask logs for backend errors

## 🎯 Future Enhancements

Potential additions:
- Real-time data streaming
- Advanced statistical analysis tools
- Map visualization with Leaflet/Mapbox
- Export to common formats (CSV, GeoJSON)
- User authentication and saved queries
- Machine learning for pattern detection
- Integration with external APIs (OBIS, WoRMS)

---

**Built for marine research data integration and cross-domain analysis.**
