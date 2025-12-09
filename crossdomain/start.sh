#!/bin/bash
# Start script for Cross-Domain Marine Data Integration System

echo "🌊 Starting Cross-Domain Marine Data Integration System..."
echo ""

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.7+"
    exit 1
fi

# Check dependencies
echo "📦 Checking dependencies..."
pip3 install flask flask-cors --break-system-packages 2>/dev/null || pip3 install flask flask-cors

# Start the API server
echo ""
echo "🚀 Starting API server on http://localhost:5000"
echo "📊 Dashboard will be available at http://localhost:5000/dashboard"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

python3 cross_domain_api.py
