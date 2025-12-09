# 🚀 Deployment & Integration Guide

## Quick Start (5 Minutes)

### 1. Test Locally

```bash
# Install dependencies
pip install -r requirements.txt

# Start the backend
python cross_domain_api.py

# Open dashboard.html in your browser
# Or serve it:
python -m http.server 8000
# Then visit: http://localhost:8000/dashboard.html
```

### 2. Verify Everything Works

- Backend: http://localhost:5000/api/health
- Dashboard: http://localhost:8000/dashboard.html (if using http.server)

---

## 📁 File Structure

```
your-project/
├── backend/
│   ├── cross_domain_api.py      # Flask API server
│   ├── requirements.txt         # Python dependencies
│   └── start.sh                 # Quick start script
├── frontend/
│   ├── dashboard.js             # Main JavaScript (single file)
│   ├── dashboard.css            # Styles (single file)
│   └── dashboard.html           # Example HTML template
└── data/
    ├── /mnt/project/            # Metadata JSON files
    └── /mnt/user-data/uploads/  # Otolith CSV and datasets
```

---

## 🔧 Integration Methods

### Method 1: Standalone HTML Page

**Best for:** Quick setup, testing, or separate dashboard

```html
<!DOCTYPE html>
<html>
<head>
    <link rel="stylesheet" href="dashboard.css">
</head>
<body>
    <!-- Copy content from dashboard.html -->
    <script src="dashboard.js"></script>
</body>
</html>
```

### Method 2: Next.js Integration

**Best for:** Modern React applications

#### Step 1: Copy files to Next.js project

```bash
# Your Next.js project structure
your-nextjs-app/
├── pages/
│   └── dashboard.jsx            # Use nextjs-integration-example.jsx
├── public/
│   ├── dashboard.js             # Copy here
│   └── dashboard.css            # Copy here
└── backend/
    └── cross_domain_api.py      # Copy here
```

#### Step 2: Create the dashboard page

See `nextjs-integration-example.jsx` for complete code.

#### Step 3: Start both servers

```bash
# Terminal 1: Start backend
cd backend
python cross_domain_api.py

# Terminal 2: Start Next.js
npm run dev
```

### Method 3: Express.js Integration

**Best for:** Node.js applications

```javascript
// server.js
const express = require('express');
const { createProxyMiddleware } = require('http-proxy-middleware');

const app = express();

// Serve static files
app.use(express.static('public'));

// Proxy API requests to Python backend
app.use('/api', createProxyMiddleware({
    target: 'http://localhost:5000',
    changeOrigin: true
}));

app.listen(3000, () => {
    console.log('Server running on http://localhost:3000');
});
```

### Method 4: PHP Integration

**Best for:** Traditional PHP applications

```php
<?php
// dashboard.php
?>
<!DOCTYPE html>
<html>
<head>
    <title>Marine Data Dashboard</title>
    <link rel="stylesheet" href="dashboard.css">
</head>
<body>
    <!-- Dashboard HTML -->
    <script src="dashboard.js"></script>
    <script>
        // Configure API endpoint
        const dashboard = new CrossDomainDashboard('<?php echo API_URL; ?>');
    </script>
</body>
</html>
```

---

## 🌐 Production Deployment

### Backend Deployment Options

#### Option 1: Gunicorn (Recommended for Production)

```bash
# Install Gunicorn
pip install gunicorn

# Run with Gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 cross_domain_api:app
```

#### Option 2: Docker

Create `Dockerfile`:

```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY cross_domain_api.py .
COPY data/ ./data/

EXPOSE 5000
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "cross_domain_api:app"]
```

Build and run:

```bash
docker build -t marine-data-api .
docker run -p 5000:5000 -v /path/to/data:/app/data marine-data-api
```

#### Option 3: systemd Service

Create `/etc/systemd/system/marine-api.service`:

```ini
[Unit]
Description=Marine Data Integration API
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/var/www/marine-api
ExecStart=/usr/bin/python3 cross_domain_api.py
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start:

```bash
sudo systemctl enable marine-api
sudo systemctl start marine-api
```

### Frontend Deployment

#### Static Hosting (Netlify, Vercel, GitHub Pages)

```bash
# Build directory structure
dist/
├── index.html          # dashboard.html renamed
├── dashboard.js
├── dashboard.css
└── config.js           # API configuration

# config.js
window.API_BASE_URL = 'https://api.yourdomain.com';
```

#### Nginx Configuration

```nginx
server {
    listen 80;
    server_name dashboard.yourdomain.com;

    root /var/www/dashboard;
    index index.html;

    # Serve static files
    location / {
        try_files $uri $uri/ /index.html;
    }

    # Proxy API requests to Python backend
    location /api/ {
        proxy_pass http://localhost:5000/api/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

---

## 🔐 Security Considerations

### 1. CORS Configuration

In production, restrict CORS to specific domains:

```python
# cross_domain_api.py
from flask_cors import CORS

CORS(app, origins=[
    'https://yourdomain.com',
    'https://dashboard.yourdomain.com'
])
```

### 2. API Rate Limiting

```python
from flask_limiter import Limiter

limiter = Limiter(
    app,
    key_func=lambda: request.remote_addr,
    default_limits=["100 per hour"]
)

@app.route('/api/search/species')
@limiter.limit("20 per minute")
def search_species():
    # ...
```

### 3. Authentication (Optional)

```python
from functools import wraps
from flask import request, jsonify

def require_api_key(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        api_key = request.headers.get('X-API-Key')
        if api_key != os.environ.get('API_KEY'):
            return jsonify({'error': 'Invalid API key'}), 401
        return f(*args, **kwargs)
    return decorated

@app.route('/api/datasets/<domain>')
@require_api_key
def get_datasets(domain):
    # ...
```

---

## 📊 Data Configuration

### Update Data Paths

Edit in `cross_domain_api.py`:

```python
# Change these paths to match your deployment
METADATA_DIR = "/path/to/your/metadata"
DATA_DIR = "/path/to/your/datasets"
OTOLITH_FILE = "/path/to/otolith_data.csv"
```

### Environment Variables

Create `.env` file:

```bash
METADATA_DIR=/var/data/metadata
DATA_DIR=/var/data/datasets
OTOLITH_FILE=/var/data/otolith.csv
API_KEY=your-secret-key
FLASK_ENV=production
```

Load in Python:

```python
from dotenv import load_dotenv
load_dotenv()

METADATA_DIR = os.getenv('METADATA_DIR')
```

---

## 🔄 Updating Data

### Adding New Datasets

1. Place metadata JSON in METADATA_DIR
2. Restart the API (it will auto-load new files)

### Refreshing Cache

```python
# Add endpoint to refresh data
@app.route('/api/admin/refresh', methods=['POST'])
@require_api_key
def refresh_data():
    integrator.load_all_metadata()
    integrator.load_otolith_data()
    return jsonify({'status': 'refreshed'})
```

---

## 📱 Mobile Optimization

The dashboard is already responsive, but for better mobile experience:

```css
/* Add to dashboard.css for mobile */
@media (max-width: 480px) {
    .dashboard-header h1 {
        font-size: 1.2rem;
    }
    
    .stat-card {
        padding: 15px;
    }
    
    .otolith-grid {
        grid-template-columns: 1fr;
    }
}
```

---

## 🧪 Testing

### Backend Tests

```python
# test_api.py
import unittest
from cross_domain_api import app

class TestAPI(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
    
    def test_health(self):
        response = self.app.get('/api/health')
        self.assertEqual(response.status_code, 200)
    
    def test_summary(self):
        response = self.app.get('/api/summary')
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertIn('total_datasets', data)

if __name__ == '__main__':
    unittest.main()
```

### Frontend Tests

```javascript
// Test in browser console
console.log('Testing dashboard...');
fetch('http://localhost:5000/api/health')
    .then(r => r.json())
    .then(data => console.log('API Health:', data))
    .catch(e => console.error('API Error:', e));
```

---

## 🐛 Troubleshooting

### Common Issues

**Issue**: API not responding
```bash
# Check if Flask is running
ps aux | grep python

# Check port
netstat -tulpn | grep 5000

# Check logs
tail -f api.log
```

**Issue**: CORS errors
```python
# Add this to cross_domain_api.py
CORS(app, resources={r"/api/*": {"origins": "*"}})
```

**Issue**: Dashboard not loading data
```javascript
// Check in browser console
console.log(dashboard.apiBaseUrl);
// Should show: http://localhost:5000/api

// Test API directly
fetch('http://localhost:5000/api/summary')
    .then(r => r.json())
    .then(console.log);
```

---

## 📈 Performance Optimization

### 1. Enable Caching

```python
from flask_caching import Cache

cache = Cache(app, config={'CACHE_TYPE': 'simple'})

@app.route('/api/summary')
@cache.cached(timeout=300)  # Cache for 5 minutes
def get_summary():
    return jsonify(integrator.get_integration_summary())
```

### 2. Compress Responses

```python
from flask_compress import Compress
Compress(app)
```

### 3. Database Instead of File-based

For large datasets, consider PostgreSQL/MongoDB:

```python
# Example with SQLAlchemy
from flask_sqlalchemy import SQLAlchemy

app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://user:pass@localhost/marine'
db = SQLAlchemy(app)
```

---

## 🎯 Next Steps

1. **Test locally** - Verify everything works
2. **Customize styling** - Match your brand colors
3. **Deploy backend** - Choose hosting option
4. **Deploy frontend** - Integrate into your site
5. **Add authentication** - If needed
6. **Monitor** - Set up logging and monitoring
7. **Scale** - Add caching and optimization

---

## 📞 Support

If you encounter issues:

1. Check API health: `curl http://localhost:5000/api/health`
2. Review browser console for JavaScript errors
3. Check Flask logs for Python errors
4. Verify all files are in correct locations

---

## 🎨 Customization Examples

### Change Theme Colors

```css
:root {
    --primary-color: #0066cc;     /* Blue */
    --secondary-color: #00cc66;   /* Green */
    --bg-color: #ffffff;          /* White background */
}
```

### Add Custom Logo

```html
<div class="dashboard-header">
    <img src="/logo.png" alt="Logo" style="height: 40px; margin-right: 15px;">
    <h1>🌊 Marine Data Integration Hub</h1>
</div>
```

### Custom Domain Labels

```javascript
// In dashboard.js
capitalizeDomain(domain) {
    const labels = {
        'oceanographic': 'Ocean Data',
        'taxonomy': 'Species Info',
        'edna': 'DNA Analysis',
        'biodiversity': 'Ecosystem',
        'otolith': 'Fish Otoliths'
    };
    return labels[domain] || domain;
}
```

---

**Ready to deploy! 🚀**
