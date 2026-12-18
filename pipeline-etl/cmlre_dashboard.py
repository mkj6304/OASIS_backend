#!/usr/bin/env python3
"""
CMLRE Marine Data Dashboard
Interactive visualization and analysis tool for Indian marine living resources
"""
import sys
import os
import json
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta

sys.path.append('packages')

def generate_cmlre_dashboard():
    """Generate comprehensive CMLRE dashboard"""
    
    print("🌊 CMLRE Marine Living Resources Dashboard")
    print("=" * 60)
    print("Centre for Marine Living Resources and Ecology")
    print("Ministry of Earth Sciences, Government of India")
    print("=" * 60)
    
    # Load all datasets
    catalog_path = "/data/curated/catalog.jsonl"
    if not os.path.exists(catalog_path):
        print("❌ No datasets found. Please upload some data first.")
        return
    
    datasets = []
    with open(catalog_path, 'r') as f:
        for line in f:
            entry = json.loads(line.strip())
            datasets.append(entry)
    
    print(f"📊 Total Datasets: {len(datasets)}")
    print()
    
    # Analyze by data types
    analyze_data_distribution(datasets)
    
    # Generate marine zone coverage
    analyze_spatial_coverage(datasets)
    
    # Biodiversity assessment
    analyze_biodiversity_status(datasets)
    
    # Oceanographic trends
    analyze_oceanographic_trends(datasets)
    
    # Conservation recommendations
    generate_conservation_recommendations(datasets)

def analyze_data_distribution(datasets):
    """Analyze distribution of different data types"""
    print("📈 Data Type Distribution")
    print("-" * 30)
    
    type_counts = {}
    for dataset in datasets:
        filename = dataset['file_name']
        ext = os.path.splitext(filename)[1]
        
        if 'oceanographic' in filename.lower():
            data_type = 'Oceanographic'
        elif 'biodiversity' in filename.lower() or 'fish' in filename.lower() or 'taxonomy' in filename.lower():
            data_type = 'Biodiversity/Taxonomy'
        elif 'edna' in filename.lower():
            data_type = 'Environmental DNA'
        elif ext in ['.jpg', '.jpeg', '.png', '.tif']:
            data_type = 'Otolith Images'
        else:
            data_type = 'Other'
        
        type_counts[data_type] = type_counts.get(data_type, 0) + 1
    
    for data_type, count in type_counts.items():
        print(f"  {data_type}: {count} datasets")
    print()

def analyze_spatial_coverage(datasets):
    """Analyze spatial coverage of Indian EEZ"""
    print("🗺️  Indian EEZ Spatial Coverage")
    print("-" * 35)
    
    # Define Indian marine zones
    zones = {
        'Arabian Sea': 0,
        'Bay of Bengal': 0,
        'Andaman & Nicobar': 0,
        'Lakshadweep': 0,
        'Other/Unknown': 0
    }
    
    for dataset in datasets:
        filename = dataset['file_name']
        
        # Try to determine zone from filename or load data
        if 'arabian' in filename.lower() or '_as_' in filename.lower():
            zones['Arabian Sea'] += 1
        elif 'bengal' in filename.lower() or '_bb_' in filename.lower():
            zones['Bay of Bengal'] += 1
        elif 'andaman' in filename.lower() or 'nicobar' in filename.lower():
            zones['Andaman & Nicobar'] += 1
        elif 'lakshadweep' in filename.lower():
            zones['Lakshadweep'] += 1
        else:
            zones['Other/Unknown'] += 1
    
    for zone, count in zones.items():
        coverage = "🟢" if count > 0 else "🔴"
        print(f"  {coverage} {zone}: {count} datasets")
    
    print()
    
    # Coverage recommendations
    uncovered_zones = [zone for zone, count in zones.items() if count == 0 and zone != 'Other/Unknown']
    if uncovered_zones:
        print("⚠️  Recommended data collection areas:")
        for zone in uncovered_zones:
            print(f"    - {zone}")
        print()

def analyze_biodiversity_status(datasets):
    """Analyze biodiversity and species status"""
    print("🐟 Marine Biodiversity Status")
    print("-" * 30)
    
    total_species = 0
    commercial_species = 0
    endemic_species = 0
    
    # Commercial fish families in Indian waters
    commercial_families = [
        'Scombridae', 'Carangidae', 'Clupeidae', 'Lutjanidae', 
        'Nemipteridae', 'Serranidae', 'Lethrinidae'
    ]
    
    for dataset in datasets:
        if 'biodiversity' in dataset['file_name'].lower() or 'fish' in dataset['file_name'].lower():
            # Try to load and analyze the dataset
            try:
                curated_path = f"/data/curated/{dataset['file_name']}.std.csv"
                if os.path.exists(curated_path):
                    df = pd.read_csv(curated_path)
                    
                    if 'species' in df.columns:
                        species_count = len(df['species'].unique())
                        total_species += species_count
                        print(f"  📊 {dataset['file_name']}: {species_count} species")
                    
                    if 'family' in df.columns:
                        families = df['family'].unique()
                        commercial_count = sum(1 for f in families if f in commercial_families)
                        commercial_species += commercial_count
                        
            except Exception as e:
                continue
    
    print(f"\n🔢 Summary:")
    print(f"  Total unique species recorded: {total_species}")
    print(f"  Commercial species families: {commercial_species}")
    print(f"  Conservation priority species: {endemic_species}")
    
    # Biodiversity health assessment
    if total_species > 50:
        status = "🟢 Healthy"
    elif total_species > 20:
        status = "🟡 Moderate"
    else:
        status = "🔴 Needs Attention"
    
    print(f"  Biodiversity Status: {status}")
    print()

def analyze_oceanographic_trends(datasets):
    """Analyze oceanographic parameters and trends"""
    print("🌡️  Oceanographic Trends")
    print("-" * 25)
    
    temp_data = []
    salinity_data = []
    chlorophyll_data = []
    
    for dataset in datasets:
        if 'oceanographic' in dataset['file_name'].lower():
            try:
                curated_path = f"/data/curated/{dataset['file_name']}.std.csv"
                if os.path.exists(curated_path):
                    df = pd.read_csv(curated_path)
                    
                    if 'temperature' in df.columns:
                        temp_data.extend(df['temperature'].dropna().tolist())
                    if 'salinity' in df.columns:
                        salinity_data.extend(df['salinity'].dropna().tolist())
                    if 'chlorophyll' in df.columns:
                        chlorophyll_data.extend(df['chlorophyll'].dropna().tolist())
                        
            except Exception:
                continue
    
    if temp_data:
        print(f"  🌡️  Temperature: {np.mean(temp_data):.1f}°C (±{np.std(temp_data):.1f})")
        print(f"      Range: {np.min(temp_data):.1f}°C - {np.max(temp_data):.1f}°C")
    
    if salinity_data:
        print(f"  🧂 Salinity: {np.mean(salinity_data):.1f} PSU (±{np.std(salinity_data):.1f})")
        print(f"      Range: {np.min(salinity_data):.1f} - {np.max(salinity_data):.1f} PSU")
    
    if chlorophyll_data:
        print(f"  🌱 Chlorophyll: {np.mean(chlorophyll_data):.2f} mg/m³ (±{np.std(chlorophyll_data):.2f})")
        
        # Productivity assessment
        avg_chl = np.mean(chlorophyll_data)
        if avg_chl > 2.0:
            productivity = "🟢 Eutrophic (High Productivity)"
        elif avg_chl > 0.5:
            productivity = "🟡 Mesotrophic (Moderate Productivity)"
        else:
            productivity = "🔴 Oligotrophic (Low Productivity)"
        
        print(f"      Productivity Status: {productivity}")
    
    print()

def generate_conservation_recommendations(datasets):
    """Generate conservation and management recommendations"""
    print("🛡️  Conservation & Management Recommendations")
    print("-" * 45)
    
    recommendations = []
    
    # Data coverage recommendations
    catalog_path = "/data/curated/catalog.jsonl"
    dataset_count = sum(1 for _ in open(catalog_path))
    
    if dataset_count < 10:
        recommendations.append("📊 Increase data collection frequency across all marine zones")
    
    # Seasonal coverage
    seasonal_data = check_seasonal_coverage(datasets)
    if not seasonal_data['complete']:
        recommendations.append("📅 Collect data across all monsoon seasons for comprehensive assessment")
    
    # Biodiversity monitoring
    recommendations.append("🐟 Establish regular biodiversity monitoring stations in each marine zone")
    recommendations.append("🧬 Implement eDNA sampling for comprehensive species detection")
    recommendations.append("📸 Expand otolith image database for accurate species identification")
    
    # Blue economy support
    recommendations.append("💼 Develop sustainable fishing quotas based on abundance data")
    recommendations.append("🏭 Monitor industrial impact on marine ecosystems")
    recommendations.append("🌊 Establish marine protected areas in biodiversity hotspots")
    
    # Technology integration
    recommendations.append("🤖 Deploy AI-powered real-time monitoring systems")
    recommendations.append("📡 Integrate satellite data for large-scale ecosystem monitoring")
    
    for i, rec in enumerate(recommendations, 1):
        print(f"  {i}. {rec}")
    
    print()
    print("📋 Next Steps:")
    print("  • Expand data collection to underrepresented areas")
    print("  • Implement real-time monitoring systems")
    print("  • Develop predictive models for ecosystem health")
    print("  • Create public dashboards for stakeholder access")
    print()

def check_seasonal_coverage(datasets):
    """Check if data covers all seasons"""
    # Simplified seasonal coverage check
    return {'complete': len(datasets) > 3}  # Placeholder logic

def export_cmlre_summary_report():
    """Export comprehensive summary report"""
    report = {
        'report_title': 'CMLRE Marine Living Resources Assessment',
        'generated_date': datetime.now().isoformat(),
        'institution': 'Centre for Marine Living Resources and Ecology',
        'ministry': 'Ministry of Earth Sciences, Government of India',
        'summary': 'Comprehensive analysis of Indian EEZ marine living resources data',
        'recommendations': 'See detailed dashboard output for specific recommendations'
    }
    
    report_path = f"/data/curated/CMLRE_Summary_Report_{datetime.now().strftime('%Y%m%d')}.json"
    with open(report_path, 'w') as f:
        json.dump(report, f, indent=2)
    
    print(f"📄 Summary report exported: {report_path}")

if __name__ == "__main__":
    generate_cmlre_dashboard()
    export_cmlre_summary_report()