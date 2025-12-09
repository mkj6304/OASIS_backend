# ⚡ Quick Start Guide

Get your Cross-Domain Marine Data Integration Dashboard running in 5 minutes!

---

## 📦 What You Got

✅ **Backend API** (cross_domain_api.py) - Flask server for data integration  
✅ **Frontend Dashboard** (dashboard.js, dashboard.css, dashboard.html) - Complete UI  
✅ **Documentation** (README.md, DEPLOYMENT.md, ARCHITECTURE.md) - Full guides  
✅ **Integration Example** (nextjs-integration-example.jsx) - For React/Next.js  

---

## 🚀 Method 1: Fastest (Test Locally)

### Step 1: Install Python Dependencies
```bash
pip install flask flask-cors --break-system-packages
```

### Step 2: Start the Backend
```bash
python cross_domain_api.py
```
You should see:
```
Starting Cross-Domain Integration API...
Loaded 29 datasets
Loaded 38 otolith records
 * Running on http://0.0.0.0:5000
```

### Step 3: Open Dashboard
Open `dashboard.html` in your browser or:
```bash
# In a new terminal
python -m http.server 8000
# Then visit: http://localhost:8000/dashboard.html
```

### Step 4: Test It
- Click "📊 Summary" to see statistics
- Click "🔍 Dataset Explorer" to browse datasets
- Try searching for species: "Synagrops japonicus"
- Try location search: Lat 15.5, Lon 72.8

**That's it! 🎉**

---

## 🏢 Method 2: Integration into Your Website

### For Static HTML Site

1. Copy files to your web directory:
```bash
your-website/
├── pages/
│   └── dashboard.html
├── css/
│   └── dashboard.css
└── js/
    └── dashboard.js
```

2. Update `dashboard.html` to link correctly:
```html
<link rel="stylesheet" href="../css/dashboard.css">
<script src="../js/dashboard.js"></script>
```

3. Start the backend separately:
```bash
python cross_domain_api.py
```

### For Next.js/React

1. Copy files:
```bash
your-nextjs-app/
├── pages/
│   └── dashboard.jsx        # Use nextjs-integration-example.jsx
├── public/
│   ├── dashboard.js
│   └── dashboard.css
└── backend/
    └── cross_domain_api.py
```

2. Start both servers:
```bash
# Terminal 1: Backend
cd backend && python cross_domain_api.py

# Terminal 2: Next.js
npm run dev
```

3. Visit: `http://localhost:3000/dashboard`

---

## 🔧 Configuration

### Change API URL

In `dashboard.js`, line 5:
```javascript
constructor(apiBaseUrl = 'http://localhost:5000/api') {
```

Change to your API URL:
```javascript
constructor(apiBaseUrl = 'http://your-server.com/api') {
```

### Change Data Paths

In `cross_domain_api.py`, lines 16-17:
```python
METADATA_DIR = "/mnt/project"
DATA_DIR = "/home/claude/Datasets"
```

Change to your paths:
```python
METADATA_DIR = "/path/to/your/metadata"
DATA_DIR = "/path/to/your/datasets"
```

---

## 📊 What the Dashboard Does

### 1. Summary View (Default)
Shows overall statistics:
- Total datasets across all domains
- Number of otolith records
- Datasets with spatial coverage
- Time series datasets
- Breakdown by domain (Oceanographic, Taxonomy, eDNA, etc.)

### 2. Dataset Explorer
Browse all datasets:
- Filter by domain
- View spatial/temporal coverage
- Click any dataset to see:
  - Full metadata
  - Related datasets in other domains
  - Overlap scores (how related they are)

### 3. Advanced Search
Two search types:

**Species Search:**
- Enter species name (e.g., "Synagrops japonicus")
- Shows: Otolith images, taxonomy records, eDNA matches
- Displays location and collection info

**Location Search:**
- Enter lat/lon coordinates
- Set radius (default 50km)
- Shows: All datasets and otoliths within radius

### 4. Otolith Gallery
Browse fish otolith images:
- Visual grid of otolith photos
- Species names and families
- Click for more details

---

## 🎯 Example Workflows

### Workflow 1: Find Data for a Location

```
1. Go to "Advanced Search"
2. Enter coordinates:
   - Latitude: 15.5
   - Longitude: 72.8
   - Radius: 100 km
3. Click "Search"
4. See all oceanographic, taxonomy, and otolith data from that area
```

### Workflow 2: Research a Species

```
1. Go to "Advanced Search"
2. Enter species: "Alepocephalus bicolor"
3. Click "Search"
4. View:
   - Otolith images
   - Collection locations on map
   - Related taxonomy datasets
   - Environmental data from collection sites
```

### Workflow 3: Cross-Domain Analysis

```
1. Go to "Dataset Explorer"
2. Click any oceanographic dataset
3. Modal shows:
   - Dataset details
   - Related taxonomy datasets (same location/time)
   - Related eDNA samples
   - Related biodiversity surveys
   - Overlap scores (how well they match)
4. Use this to plan multi-domain analyses
```

---

## 🔍 Understanding Cross-Domain Links

The system automatically finds related datasets using:

**Spatial Matching:**
- Compares geographic bounding boxes
- Scores: 0-100 points for overlap

**Temporal Matching:**
- Compares date ranges
- Scores: 0-30 points for overlap

**Total Score:**
- 100+ = Strong match (same place & time)
- 50-99 = Moderate match
- 1-49 = Weak match
- 0 = No overlap

Example: If you select an oceanographic dataset from the Arabian Sea in 2024, it will automatically show you:
- Taxonomy datasets from the same region
- eDNA samples collected at the same time
- Otolith specimens from nearby locations

---

## 🐛 Troubleshooting

### Problem: "Failed to fetch data"

**Cause:** Backend not running or wrong URL

**Fix:**
1. Check if API is running: `curl http://localhost:5000/api/health`
2. If not, start it: `python cross_domain_api.py`
3. Check API URL in dashboard.js

### Problem: "No results found"

**Cause:** Data not loaded

**Fix:**
1. Check if metadata files exist in `/mnt/project/`
2. Check if otolith CSV exists
3. Restart the API server

### Problem: CORS errors in browser

**Cause:** Cross-origin restrictions

**Fix:** In `cross_domain_api.py`:
```python
CORS(app)  # Already set to allow all origins
```

### Problem: Blank page

**Cause:** JavaScript not loading

**Fix:**
1. Open browser console (F12)
2. Check for errors
3. Verify dashboard.js is loaded
4. Check file paths are correct

---

## 💡 Tips & Tricks

1. **Use Browser DevTools** (F12) to:
   - See API requests/responses
   - Debug JavaScript issues
   - Check network timing

2. **Test API Directly:**
   ```bash
   curl http://localhost:5000/api/summary
   curl http://localhost:5000/api/domains
   curl "http://localhost:5000/api/search/species?name=Synagrops"
   ```

3. **Customize Colors:** Edit CSS variables at top of dashboard.css

4. **Add More Data:** Just add new metadata JSON files to your metadata directory and restart

5. **Mobile Testing:** Dashboard is fully responsive - try on phone/tablet

---

## 📚 Next Steps

1. ✅ **Get it running** (you're here!)
2. 📖 **Read README.md** for detailed features
3. 🚀 **Read DEPLOYMENT.md** for production setup
4. 🏗️ **Read ARCHITECTURE.md** to understand how it works
5. 🎨 **Customize** colors and styling
6. 📊 **Add your data** and test integration

---

## 🎓 Understanding the System

**What is cross-domain integration?**
It's automatically linking related data from different scientific domains:
- Oceanographic conditions → Where species live
- Taxonomy → What species exist
- eDNA → Genetic confirmation
- Otoliths → Age and growth
- Biodiversity → Ecosystem health

**Why is this useful?**
Instead of manually searching for related data, the system:
- Automatically finds datasets from the same time/place
- Calculates how related they are
- Shows you all connected information
- Enables multi-domain research

**Example Research Question:**
"How do ocean conditions affect fish growth in the Arabian Sea?"

**Traditional Approach:**
1. Find oceanographic data
2. Manually search for taxonomy data
3. Look for otolith specimens
4. Try to match dates/locations
5. Hope everything aligns

**With This System:**
1. Select oceanographic dataset
2. System shows all related data automatically
3. See otoliths from same area/time
4. See taxonomy records with overlap scores
5. Start analysis immediately

---

## 🎉 Success Checklist

- [ ] Backend API running on port 5000
- [ ] Dashboard opens in browser
- [ ] Summary shows dataset counts
- [ ] Dataset Explorer loads datasets
- [ ] Search works for species
- [ ] Search works for location
- [ ] Otolith gallery displays images
- [ ] Clicking datasets shows related data

**All checked? You're ready to go! 🚀**

---

## 🆘 Need Help?

1. **Check logs:** Backend terminal shows all API requests
2. **Browser console:** F12 shows JavaScript errors
3. **Test API:** Use curl to verify endpoints work
4. **Review docs:** README, DEPLOYMENT, and ARCHITECTURE files

---

**Made with 🌊 for marine research data integration**

Start exploring your marine data now!
