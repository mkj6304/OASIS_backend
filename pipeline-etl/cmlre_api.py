#!/usr/bin/env python3
"""
CMLRE Marine Data API
RESTful API for accessing Indian marine living resources data
"""
import sys
import os
import json
import pandas as pd
from datetime import datetime
from typing import Dict, List, Any, Optional

sys.path.append('packages')

class CMLREDataAPI:
    """CMLRE Marine Data API Class"""
    
    def __init__(self):
        self.data_path = "/data/curated"
        self.catalog_path = "/data/curated/catalog.jsonl"
    
    def get_datasets(self, data_type: Optional[str] = None, zone: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get list of datasets with optional filtering"""
        datasets = []
        
        if not os.path.exists(self.catalog_path):
            return datasets
        
        with open(self.catalog_path, 'r') as f:
            for line in f:
                entry = json.loads(line.strip())
                
                # Apply filters
                if data_type:
                    if data_type.lower() not in entry['file_name'].lower():
                        continue
                
                if zone:
                    if zone.lower() not in entry['file_name'].lower():
                        continue
                
                # Add metadata
                qc_file = f"{self.data_path}/{entry['file_name']}.qc.json"
                if os.path.exists(qc_file):
                    with open(qc_file, 'r') as qf:
                        qc_data = json.load(qf)
                        entry['qc_status'] = 'PASSED' if qc_data['qc']['passed'] else 'FAILED'
                        entry['file_size'] = qc_data['meta']['file_size']
                        entry['processed_date'] = qc_data['generated_ts']
                
                datasets.append(entry)
        
        return datasets
    
    def get_dataset_data(self, dataset_id: str, format: str = 'json') -> Dict[str, Any]:
        """Get actual data from a dataset"""
        # Find dataset by ID
        dataset = None
        with open(self.catalog_path, 'r') as f:
            for line in f:
                entry = json.loads(line.strip())
                if entry['id'].startswith(dataset_id):
                    dataset = entry
                    break
        
        if not dataset:
            return {'error': 'Dataset not found'}
        
        # Load the curated data
        curated_file = f"{self.data_path}/{dataset['file_name']}.std.csv"
        if os.path.exists(curated_file):
            try:
                df = pd.read_csv(curated_file)
                
                if format.lower() == 'json':
                    return {
                        'dataset_id': dataset['id'],
                        'file_name': dataset['file_name'],
                        'data': df.to_dict('records'),
                        'columns': list(df.columns),
                        'row_count': len(df)
                    }
                elif format.lower() == 'csv':
                    return {'csv_data': df.to_csv(index=False)}
                
            except Exception as e:
                return {'error': f'Failed to load data: {str(e)}'}
        
        return {'error': 'Data file not found'}
    
    def get_species_data(self, species_name: Optional[str] = None) -> Dict[str, Any]:
        """Get species-specific data across all datasets"""
        species_data = {}
        
        datasets = self.get_datasets(data_type='biodiversity')
        
        for dataset in datasets:
            try:
                curated_file = f"{self.data_path}/{dataset['file_name']}.std.csv"
                if os.path.exists(curated_file):
                    df = pd.read_csv(curated_file)
                    
                    if 'species' in df.columns:
                        if species_name:
                            species_df = df[df['species'].str.contains(species_name, case=False, na=False)]
                        else:
                            species_df = df
                        
                        for _, row in species_df.iterrows():
                            sp_name = row.get('species', 'Unknown')
                            if sp_name not in species_data:
                                species_data[sp_name] = {
                                    'occurrences': 0,
                                    'locations': [],
                                    'abundance_data': [],
                                    'datasets': []
                                }
                            
                            species_data[sp_name]['occurrences'] += 1
                            species_data[sp_name]['datasets'].append(dataset['file_name'])
                            
                            if 'latitude' in row and 'longitude' in row:
                                species_data[sp_name]['locations'].append({
                                    'lat': row['latitude'],
                                    'lon': row['longitude']
                                })
                            
                            if 'abundance' in row:
                                species_data[sp_name]['abundance_data'].append(row['abundance'])
            
            except Exception:
                continue
        
        return species_data
    
    def get_oceanographic_summary(self, zone: Optional[str] = None) -> Dict[str, Any]:
        """Get oceanographic parameter summary"""
        datasets = self.get_datasets(data_type='oceanographic')
        
        if zone:
            datasets = [d for d in datasets if zone.lower() in d['file_name'].lower()]
        
        summary = {
            'temperature': {'values': [], 'stats': {}},
            'salinity': {'values': [], 'stats': {}},
            'chlorophyll': {'values': [], 'stats': {}},
            'depth': {'values': [], 'stats': {}}
        }
        
        for dataset in datasets:
            try:
                curated_file = f"{self.data_path}/{dataset['file_name']}.std.csv"
                if os.path.exists(curated_file):
                    df = pd.read_csv(curated_file)
                    
                    for param in summary.keys():
                        if param in df.columns:
                            values = df[param].dropna().tolist()
                            summary[param]['values'].extend(values)
            
            except Exception:
                continue
        
        # Calculate statistics
        for param, data in summary.items():
            if data['values']:
                values = data['values']
                data['stats'] = {
                    'mean': sum(values) / len(values),
                    'min': min(values),
                    'max': max(values),
                    'count': len(values),
                    'std': (sum((x - sum(values)/len(values))**2 for x in values) / len(values))**0.5
                }
        
        return summary
    
    def get_biodiversity_indices(self, zone: Optional[str] = None) -> Dict[str, Any]:
        """Calculate biodiversity indices"""
        species_data = self.get_species_data()
        
        if not species_data:
            return {'error': 'No species data available'}
        
        # Calculate Shannon diversity index
        total_occurrences = sum(data['occurrences'] for data in species_data.values())
        shannon_h = 0
        
        import math
        for species, data in species_data.items():
            if data['occurrences'] > 0:
                p = data['occurrences'] / total_occurrences
                shannon_h -= p * math.log(p)
        
        # Calculate Simpson diversity index
        simpson_d = sum((data['occurrences'] / total_occurrences)**2 for data in species_data.values())
        
        return {
            'species_richness': len(species_data),
            'total_occurrences': total_occurrences,
            'shannon_diversity': shannon_h,
            'simpson_diversity': 1 - simpson_d,
            'species_list': list(species_data.keys())
        }
    
    def search_datasets(self, query: str) -> List[Dict[str, Any]]:
        """Search datasets by keyword"""
        results = []
        datasets = self.get_datasets()
        
        for dataset in datasets:
            if query.lower() in dataset['file_name'].lower():
                results.append(dataset)
        
        return results
    
    def get_api_info(self) -> Dict[str, Any]:
        """Get API information and available endpoints"""
        return {
            'api_name': 'CMLRE Marine Data API',
            'version': '1.0.0',
            'institution': 'Centre for Marine Living Resources and Ecology',
            'ministry': 'Ministry of Earth Sciences, Government of India',
            'endpoints': {
                'GET /datasets': 'List all datasets with optional filtering',
                'GET /datasets/{id}': 'Get specific dataset data',
                'GET /species': 'Get species occurrence data',
                'GET /oceanographic': 'Get oceanographic parameter summary',
                'GET /biodiversity': 'Get biodiversity indices',
                'GET /search?q={query}': 'Search datasets by keyword'
            },
            'data_types_supported': [
                'Oceanographic data (temperature, salinity, chlorophyll)',
                'Biodiversity and taxonomy data',
                'Environmental DNA (eDNA) sequences',
                'Otolith morphometry images',
                'Fish abundance and distribution'
            ]
        }

def demo_api_usage():
    """Demonstrate API usage"""
    api = CMLREDataAPI()
    
    print("🌊 CMLRE Marine Data API Demo")
    print("=" * 40)
    
    # API Info
    print("📋 API Information:")
    info = api.get_api_info()
    print(f"  Name: {info['api_name']}")
    print(f"  Institution: {info['institution']}")
    print(f"  Available endpoints: {len(info['endpoints'])}")
    print()
    
    # List datasets
    print("📊 Available Datasets:")
    datasets = api.get_datasets()
    for i, dataset in enumerate(datasets, 1):
        print(f"  {i}. {dataset['file_name']} (ID: {dataset['id'][:16]}...)")
    print()
    
    # Species data
    print("🐟 Species Summary:")
    species_data = api.get_species_data()
    for species, data in list(species_data.items())[:5]:  # Show first 5
        print(f"  {species}: {data['occurrences']} occurrences")
    print()
    
    # Oceanographic summary
    print("🌡️  Oceanographic Summary:")
    ocean_summary = api.get_oceanographic_summary()
    for param, data in ocean_summary.items():
        if data['stats']:
            print(f"  {param.title()}: {data['stats']['mean']:.2f} (±{data['stats']['std']:.2f})")
    print()
    
    # Biodiversity indices
    print("📈 Biodiversity Indices:")
    biodiversity = api.get_biodiversity_indices()
    if 'error' not in biodiversity:
        print(f"  Species Richness: {biodiversity['species_richness']}")
        print(f"  Shannon Diversity: {biodiversity['shannon_diversity']:.3f}")
        print(f"  Simpson Diversity: {biodiversity['simpson_diversity']:.3f}")
    print()

if __name__ == "__main__":
    demo_api_usage()