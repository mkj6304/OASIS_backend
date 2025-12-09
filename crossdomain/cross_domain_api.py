"""
Cross-Domain Marine Data Integration API
Integrates Oceanography, Taxonomy, eDNA, Otolith, and Biodiversity data
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
import json
import csv
import os
from datetime import datetime
from collections import defaultdict
import re

app = Flask(__name__)
CORS(app)

# Data storage paths
METADATA_DIR = "/mnt/project"
DATA_DIR = "/home/claude/Datasets"

class CrossDomainIntegrator:
    def __init__(self):
        self.metadata_cache = {}
        self.otolith_data = []
        self.oceanographic_data = []
        self.taxonomy_data = []
        self.load_all_metadata()
        self.load_otolith_data()
        
    def load_all_metadata(self):
        """Load all metadata files from project"""
        for filename in os.listdir(METADATA_DIR):
            if filename.endswith('_metadata.json'):
                filepath = os.path.join(METADATA_DIR, filename)
                try:
                    with open(filepath, 'r') as f:
                        data = json.load(f)
                        dataset_id = data.get('dataset_id', filename.replace('_metadata.json', ''))
                        self.metadata_cache[dataset_id] = data
                except Exception as e:
                    print(f"Error loading {filename}: {e}")
    
    def load_otolith_data(self):
        """Load otolith catalog data"""
        otolith_file = "/mnt/user-data/uploads/indobis_otolith_full_details.csv"
        if os.path.exists(otolith_file):
            try:
                with open(otolith_file, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    self.otolith_data = list(reader)
            except Exception as e:
                print(f"Error loading otolith data: {e}")
    
    def get_datasets_by_domain(self, domain):
        """Get all datasets for a specific domain"""
        datasets = []
        for dataset_id, metadata in self.metadata_cache.items():
            if metadata.get('domain', '').lower() == domain.lower():
                datasets.append({
                    'dataset_id': dataset_id,
                    'title': metadata.get('title', 'Untitled'),
                    'domain': metadata.get('domain'),
                    'spatial_coverage': metadata.get('spatial_coverage', {}),
                    'temporal_coverage': metadata.get('temporal_coverage', {}),
                    'processing_status': metadata.get('processing_stages', [])[-1] if metadata.get('processing_stages') else None
                })
        return datasets
    
    def find_related_datasets(self, dataset_id, primary_domain):
        """Find related datasets across domains based on spatial/temporal overlap"""
        if dataset_id not in self.metadata_cache:
            return {}
        
        primary_metadata = self.metadata_cache[dataset_id]
        primary_spatial = primary_metadata.get('spatial_coverage', {})
        primary_temporal = primary_metadata.get('temporal_coverage', {})
        
        related = {
            'oceanographic': [],
            'taxonomy': [],
            'edna': [],
            'biodiversity': [],
            'otolith': []
        }
        
        # Check spatial/temporal overlap with other datasets
        for other_id, other_metadata in self.metadata_cache.items():
            if other_id == dataset_id:
                continue
                
            other_domain = other_metadata.get('domain', '').lower()
            if other_domain not in related:
                continue
            
            overlap_score = self.calculate_overlap(primary_spatial, primary_temporal,
                                                   other_metadata.get('spatial_coverage', {}),
                                                   other_metadata.get('temporal_coverage', {}))
            
            if overlap_score > 0:
                related[other_domain].append({
                    'dataset_id': other_id,
                    'title': other_metadata.get('title', 'Untitled'),
                    'overlap_score': overlap_score,
                    'spatial_coverage': other_metadata.get('spatial_coverage', {}),
                    'temporal_coverage': other_metadata.get('temporal_coverage', {})
                })
        
        # Sort by overlap score
        for domain in related:
            related[domain] = sorted(related[domain], key=lambda x: x['overlap_score'], reverse=True)[:5]
        
        return related
    
    def calculate_overlap(self, spatial1, temporal1, spatial2, temporal2):
        """Calculate spatial and temporal overlap between datasets"""
        score = 0
        
        # Spatial overlap
        if all([spatial1.get('lat_min'), spatial1.get('lat_max'), 
                spatial2.get('lat_min'), spatial2.get('lat_max')]):
            lat_overlap = self.calculate_range_overlap(
                spatial1['lat_min'], spatial1['lat_max'],
                spatial2['lat_min'], spatial2['lat_max']
            )
            score += lat_overlap * 50
        
        if all([spatial1.get('lon_min'), spatial1.get('lon_max'), 
                spatial2.get('lon_min'), spatial2.get('lon_max')]):
            lon_overlap = self.calculate_range_overlap(
                spatial1['lon_min'], spatial1['lon_max'],
                spatial2['lon_min'], spatial2['lon_max']
            )
            score += lon_overlap * 50
        
        # Temporal overlap
        if temporal1.get('start_time') and temporal2.get('start_time'):
            try:
                start1 = datetime.fromisoformat(temporal1['start_time'].replace('Z', '+00:00'))
                end1 = datetime.fromisoformat(temporal1['end_time'].replace('Z', '+00:00')) if temporal1.get('end_time') else start1
                start2 = datetime.fromisoformat(temporal2['start_time'].replace('Z', '+00:00'))
                end2 = datetime.fromisoformat(temporal2['end_time'].replace('Z', '+00:00')) if temporal2.get('end_time') else start2
                
                overlap_start = max(start1, start2)
                overlap_end = min(end1, end2)
                
                if overlap_start <= overlap_end:
                    score += 30
            except:
                pass
        
        return score
    
    def calculate_range_overlap(self, min1, max1, min2, max2):
        """Calculate overlap between two ranges (0-1)"""
        try:
            min1, max1, min2, max2 = float(min1), float(max1), float(min2), float(max2)
            overlap_start = max(min1, min2)
            overlap_end = min(max1, max2)
            
            if overlap_start <= overlap_end:
                overlap = overlap_end - overlap_start
                range1 = max1 - min1
                range2 = max2 - min2
                return overlap / max(range1, range2)
        except:
            pass
        return 0
    
    def search_by_species(self, species_name):
        """Search for data related to a species across all domains"""
        results = {
            'taxonomy': [],
            'otolith': [],
            'edna': [],
            'biodiversity': []
        }
        
        # Search in otolith data
        for otolith in self.otolith_data:
            if species_name.lower() in otolith.get('scientific_name', '').lower():
                results['otolith'].append({
                    'otolith_id': otolith.get('otolithID'),
                    'scientific_name': otolith.get('scientific_name'),
                    'family': otolith.get('family'),
                    'image_url': otolith.get('image_url'),
                    'detail_url': otolith.get('detail_url'),
                    'location': otolith.get('Locality'),
                    'collection_date': otolith.get('Collection Date'),
                    'latitude': otolith.get('decimalLatitude'),
                    'longitude': otolith.get('decimalLongitude')
                })
        
        # Search in taxonomy datasets (would need to load actual data files)
        for dataset_id, metadata in self.metadata_cache.items():
            if metadata.get('domain') == 'taxonomy':
                results['taxonomy'].append({
                    'dataset_id': dataset_id,
                    'title': metadata.get('title', 'Untitled'),
                    'note': 'Full text search requires loading dataset'
                })
        
        return results
    
    def search_by_location(self, lat, lon, radius_km=50):
        """Search for datasets within a geographic radius"""
        results = {
            'oceanographic': [],
            'taxonomy': [],
            'biodiversity': [],
            'otolith': []
        }
        
        lat, lon = float(lat), float(lon)
        
        for dataset_id, metadata in self.metadata_cache.items():
            spatial = metadata.get('spatial_coverage', {})
            if spatial.get('lat_min') and spatial.get('lon_min'):
                # Check if point is within bounding box (simplified)
                lat_min, lat_max = float(spatial['lat_min']), float(spatial['lat_max'])
                lon_min, lon_max = float(spatial['lon_min']), float(spatial['lon_max'])
                
                if lat_min <= lat <= lat_max and lon_min <= lon <= lon_max:
                    domain = metadata.get('domain', '').lower()
                    if domain in results:
                        results[domain].append({
                            'dataset_id': dataset_id,
                            'title': metadata.get('title', 'Untitled'),
                            'spatial_coverage': spatial
                        })
        
        # Search otolith data
        for otolith in self.otolith_data:
            try:
                oto_lat = float(otolith.get('decimalLatitude', 0))
                oto_lon = float(otolith.get('decimalLongitude', 0))
                
                # Simple distance check (approximate)
                lat_diff = abs(oto_lat - lat)
                lon_diff = abs(oto_lon - lon)
                if lat_diff <= 0.5 and lon_diff <= 0.5:  # Roughly 50km
                    results['otolith'].append({
                        'otolith_id': otolith.get('otolithID'),
                        'scientific_name': otolith.get('scientific_name'),
                        'image_url': otolith.get('image_url'),
                        'latitude': oto_lat,
                        'longitude': oto_lon,
                        'location': otolith.get('Locality')
                    })
            except:
                pass
        
        return results
    
    def get_integration_summary(self):
        """Get summary of all available data and integration possibilities"""
        summary = {
            'total_datasets': len(self.metadata_cache),
            'by_domain': defaultdict(int),
            'spatial_coverage_available': 0,
            'temporal_coverage_available': 0,
            'otolith_records': len(self.otolith_data),
            'integration_keys': []
        }
        
        for metadata in self.metadata_cache.values():
            domain = metadata.get('domain', 'unknown')
            summary['by_domain'][domain] += 1
            
            if metadata.get('spatial_coverage', {}).get('lat_min'):
                summary['spatial_coverage_available'] += 1
            
            if metadata.get('temporal_coverage', {}).get('start_time'):
                summary['temporal_coverage_available'] += 1
        
        summary['by_domain'] = dict(summary['by_domain'])
        
        # Common integration keys
        summary['integration_keys'] = [
            'spatial_grid', 'latitude', 'longitude', 'datetime', 
            'collection_date', 'species_name', 'scientific_name',
            'station_id', 'site_id', 'temporal_series'
        ]
        
        return summary

# Initialize integrator
integrator = CrossDomainIntegrator()

# API Routes
@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({'status': 'healthy', 'timestamp': datetime.now().isoformat()})

@app.route('/api/summary', methods=['GET'])
def get_summary():
    """Get integration summary"""
    return jsonify(integrator.get_integration_summary())

@app.route('/api/domains', methods=['GET'])
def get_domains():
    """Get list of available domains"""
    domains = set()
    for metadata in integrator.metadata_cache.values():
        domains.add(metadata.get('domain', 'unknown'))
    return jsonify(list(domains))

@app.route('/api/datasets/<domain>', methods=['GET'])
def get_datasets_by_domain(domain):
    """Get all datasets for a specific domain"""
    datasets = integrator.get_datasets_by_domain(domain)
    return jsonify(datasets)

@app.route('/api/dataset/<dataset_id>', methods=['GET'])
def get_dataset_details(dataset_id):
    """Get detailed information about a specific dataset"""
    if dataset_id in integrator.metadata_cache:
        return jsonify(integrator.metadata_cache[dataset_id])
    return jsonify({'error': 'Dataset not found'}), 404

@app.route('/api/related/<dataset_id>', methods=['GET'])
def get_related_datasets(dataset_id):
    """Find related datasets across all domains"""
    if dataset_id not in integrator.metadata_cache:
        return jsonify({'error': 'Dataset not found'}), 404
    
    primary_domain = integrator.metadata_cache[dataset_id].get('domain')
    related = integrator.find_related_datasets(dataset_id, primary_domain)
    
    return jsonify({
        'primary_dataset': dataset_id,
        'primary_domain': primary_domain,
        'related_datasets': related
    })

@app.route('/api/search/species', methods=['GET'])
def search_species():
    """Search by species name"""
    species_name = request.args.get('name', '')
    if not species_name:
        return jsonify({'error': 'Species name required'}), 400
    
    results = integrator.search_by_species(species_name)
    return jsonify(results)

@app.route('/api/search/location', methods=['GET'])
def search_location():
    """Search by geographic location"""
    lat = request.args.get('lat')
    lon = request.args.get('lon')
    radius = request.args.get('radius', 50)
    
    if not lat or not lon:
        return jsonify({'error': 'Latitude and longitude required'}), 400
    
    try:
        results = integrator.search_by_location(lat, lon, float(radius))
        return jsonify(results)
    except ValueError:
        return jsonify({'error': 'Invalid coordinates'}), 400

@app.route('/api/otolith/all', methods=['GET'])
def get_all_otoliths():
    """Get all otolith records"""
    limit = int(request.args.get('limit', 100))
    offset = int(request.args.get('offset', 0))
    
    return jsonify({
        'total': len(integrator.otolith_data),
        'limit': limit,
        'offset': offset,
        'data': integrator.otolith_data[offset:offset+limit]
    })

@app.route('/api/otolith/species/<species_name>', methods=['GET'])
def get_otolith_by_species(species_name):
    """Get otolith records for a specific species"""
    results = [o for o in integrator.otolith_data 
               if species_name.lower() in o.get('scientific_name', '').lower()]
    return jsonify(results)

if __name__ == '__main__':
    print("Starting Cross-Domain Integration API...")
    print(f"Loaded {len(integrator.metadata_cache)} datasets")
    print(f"Loaded {len(integrator.otolith_data)} otolith records")
    app.run(host='0.0.0.0', port=5000, debug=True)
