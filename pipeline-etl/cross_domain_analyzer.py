#!/usr/bin/env python3
"""
CMLRE Cross-Domain Data Analyzer
Practical tool for analyzing relationships between processed datasets
"""
import json
import pandas as pd
import numpy as np
from datetime import datetime
import os
from pathlib import Path
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Dict, List, Tuple, Any

class CMLRECrossDomainAnalyzer:
    """Analyzer for cross-domain relationships in CMLRE datasets"""
    
    def __init__(self, data_storage_path="data_storage"):
        self.data_path = Path(data_storage_path)
        self.registry_path = self.data_path / "dataset_registry.json"
        self.registry = self.load_registry()
        
    def load_registry(self) -> Dict:
        """Load the dataset registry"""
        try:
            with open(self.registry_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"❌ Registry not found at {self.registry_path}")
            return {"datasets": {}}
    
    def get_datasets_by_domain(self, domain: str) -> Dict:
        """Get all datasets for a specific domain"""
        return {k: v for k, v in self.registry['datasets'].items() 
                if v.get('domain') == domain}
    
    def list_all_datasets(self) -> pd.DataFrame:
        """Create a summary table of all datasets"""
        data = []
        for dataset_id, info in self.registry['datasets'].items():
            data.append({
                'dataset_id': dataset_id,
                'domain': info.get('domain', 'unknown'),
                'title': info.get('title', 'Untitled'),
                'description': info.get('description', '')[:50] + '...' if len(info.get('description', '')) > 50 else info.get('description', ''),
                'storage_timestamp': info.get('storage_timestamp', ''),
                'status': info.get('status', 'unknown')
            })
        
        df = pd.DataFrame(data)
        return df.sort_values(['domain', 'storage_timestamp'])
    
    def load_curated_data(self, dataset_id: str) -> pd.DataFrame:
        """Load curated data for a dataset"""
        dataset_info = self.registry['datasets'].get(dataset_id)
        if not dataset_info:
            raise ValueError(f"Dataset {dataset_id} not found in registry")
        
        domain = dataset_info['domain']
        curated_path = self.data_path / "curated_bucket" / domain / f"{dataset_id}_curated.csv"
        
        if curated_path.exists():
            return pd.read_csv(curated_path)
        else:
            raise FileNotFoundError(f"Curated data not found: {curated_path}")
    
    def load_metadata(self, dataset_id: str) -> Dict:
        """Load metadata for a dataset"""
        dataset_info = self.registry['datasets'].get(dataset_id)
        if not dataset_info:
            raise ValueError(f"Dataset {dataset_id} not found in registry")
        
        domain = dataset_info['domain']
        metadata_path = self.data_path / "metadata_bucket" / domain / f"{dataset_id}_metadata.json"
        
        if metadata_path.exists():
            with open(metadata_path, 'r') as f:
                return json.load(f)
        else:
            return {}
    
    def find_spatial_overlaps(self, buffer_degrees=0.1) -> List[Dict]:
        """Find datasets with overlapping spatial coverage"""
        overlaps = []
        datasets = list(self.registry['datasets'].items())
        
        for i, (id1, data1) in enumerate(datasets):
            for id2, data2 in datasets[i+1:]:
                if ('spatial_coverage' in data1 and 'spatial_coverage' in data2 and
                    data1['spatial_coverage'] and data2['spatial_coverage']):
                    
                    bbox1 = data1['spatial_coverage'].get('bounding_box', {})
                    bbox2 = data2['spatial_coverage'].get('bounding_box', {})
                    
                    if all(k in bbox1 for k in ['west', 'east', 'north', 'south']) and \
                       all(k in bbox2 for k in ['west', 'east', 'north', 'south']):
                        
                        # Check for overlap with buffer
                        if (bbox1['west'] - buffer_degrees <= bbox2['east'] and 
                            bbox1['east'] + buffer_degrees >= bbox2['west'] and
                            bbox1['south'] - buffer_degrees <= bbox2['north'] and 
                            bbox1['north'] + buffer_degrees >= bbox2['south']):
                            
                            overlaps.append({
                                'dataset1': {
                                    'id': id1, 
                                    'domain': data1['domain'], 
                                    'title': data1['title']
                                },
                                'dataset2': {
                                    'id': id2, 
                                    'domain': data2['domain'], 
                                    'title': data2['title']
                                },
                                'overlap_type': 'spatial',
                                'bbox1': bbox1,
                                'bbox2': bbox2
                            })
        return overlaps
    
    def find_temporal_overlaps(self, time_window_days=30) -> List[Dict]:
        """Find datasets with overlapping temporal coverage"""
        overlaps = []
        datasets = list(self.registry['datasets'].items())
        
        for i, (id1, data1) in enumerate(datasets):
            for id2, data2 in datasets[i+1:]:
                if ('temporal_coverage' in data1 and 'temporal_coverage' in data2 and
                    data1['temporal_coverage'] and data2['temporal_coverage']):
                    
                    try:
                        start1_str = data1['temporal_coverage'].get('start_time', '')
                        end1_str = data1['temporal_coverage'].get('end_time', '')
                        start2_str = data2['temporal_coverage'].get('start_time', '')
                        end2_str = data2['temporal_coverage'].get('end_time', '')
                        
                        if all([start1_str, end1_str, start2_str, end2_str]):
                            start1 = datetime.fromisoformat(start1_str.replace('Z', '+00:00'))
                            end1 = datetime.fromisoformat(end1_str.replace('Z', '+00:00'))
                            start2 = datetime.fromisoformat(start2_str.replace('Z', '+00:00'))
                            end2 = datetime.fromisoformat(end2_str.replace('Z', '+00:00'))
                            
                            # Check for temporal overlap
                            if start1 <= end2 and start2 <= end1:
                                overlaps.append({
                                    'dataset1': {
                                        'id': id1, 
                                        'domain': data1['domain'], 
                                        'title': data1['title']
                                    },
                                    'dataset2': {
                                        'id': id2, 
                                        'domain': data2['domain'], 
                                        'title': data2['title']
                                    },
                                    'overlap_type': 'temporal',
                                    'period1': f"{start1.date()} to {end1.date()}",
                                    'period2': f"{start2.date()} to {end2.date()}"
                                })
                    except (ValueError, TypeError) as e:
                        continue  # Skip datasets with invalid date formats
        
        return overlaps
    
    def create_spatial_join(self, ocean_id: str, taxonomy_id: str, buffer_km=10) -> pd.DataFrame:
        """Create spatially joined dataset from oceanographic and taxonomic data"""
        try:
            ocean_data = self.load_curated_data(ocean_id)
            taxonomy_data = self.load_curated_data(taxonomy_id)
            
            # Ensure required columns exist
            required_ocean = ['latitude', 'longitude']
            required_taxonomy = ['latitude', 'longitude']
            
            if not all(col in ocean_data.columns for col in required_ocean):
                print(f"❌ Ocean data missing required columns: {required_ocean}")
                return pd.DataFrame()
            
            if not all(col in taxonomy_data.columns for col in required_taxonomy):
                print(f"❌ Taxonomy data missing required columns: {required_taxonomy}")
                return pd.DataFrame()
            
            # Spatial join
            joined_data = []
            
            for _, tax_row in taxonomy_data.iterrows():
                # Find nearest oceanographic measurements
                distances = []
                for _, ocean_row in ocean_data.iterrows():
                    # Simple distance calculation (Haversine would be more accurate)
                    lat_diff = abs(tax_row['latitude'] - ocean_row['latitude'])
                    lon_diff = abs(tax_row['longitude'] - ocean_row['longitude'])
                    distance = (lat_diff**2 + lon_diff**2)**0.5 * 111  # Rough km conversion
                    distances.append((distance, ocean_row))
                
                if distances:
                    # Get closest oceanographic data within buffer
                    closest_distance, closest_ocean = min(distances)
                    if closest_distance <= buffer_km:
                        # Combine data
                        combined_row = tax_row.to_dict()
                        
                        # Add oceanographic data with prefix
                        for col, val in closest_ocean.items():
                            if col not in ['latitude', 'longitude']:  # Avoid duplicates
                                combined_row[f'ocean_{col}'] = val
                        
                        combined_row['spatial_distance_km'] = closest_distance
                        joined_data.append(combined_row)
            
            return pd.DataFrame(joined_data)
            
        except Exception as e:
            print(f"❌ Error creating spatial join: {e}")
            return pd.DataFrame()
    
    def analyze_species_environment_relationships(self, joined_df: pd.DataFrame) -> Dict:
        """Analyze relationships between species and environmental conditions"""
        if joined_df.empty:
            return {}
        
        # Check for required columns
        species_col = None
        for col in ['scientific_name', 'species', 'taxon']:
            if col in joined_df.columns:
                species_col = col
                break
        
        if not species_col:
            print("❌ No species column found")
            return {}
        
        # Find environmental columns
        env_cols = [col for col in joined_df.columns if col.startswith('ocean_')]
        
        if not env_cols:
            print("❌ No environmental columns found")
            return {}
        
        # Analyze species-environment relationships
        results = {}
        
        # Species environmental preferences
        species_env = joined_df.groupby(species_col)[env_cols].agg(['mean', 'std', 'count'])
        results['species_preferences'] = species_env
        
        # Environmental ranges per species
        env_ranges = {}
        for species in joined_df[species_col].unique():
            species_data = joined_df[joined_df[species_col] == species]
            env_ranges[species] = {}
            for col in env_cols:
                if col in species_data.columns and not species_data[col].isna().all():
                    env_ranges[species][col] = {
                        'min': species_data[col].min(),
                        'max': species_data[col].max(),
                        'mean': species_data[col].mean(),
                        'std': species_data[col].std()
                    }
        
        results['environmental_ranges'] = env_ranges
        
        return results
    
    def generate_cross_domain_report(self) -> str:
        """Generate a comprehensive cross-domain analysis report"""
        report = []
        report.append("# CMLRE Cross-Domain Analysis Report")
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        
        # Dataset summary
        datasets_df = self.list_all_datasets()
        report.append("## Dataset Summary")
        report.append(f"Total datasets: {len(datasets_df)}")
        
        domain_counts = datasets_df['domain'].value_counts()
        for domain, count in domain_counts.items():
            report.append(f"- {domain}: {count} datasets")
        report.append("")
        
        # Spatial overlaps
        spatial_overlaps = self.find_spatial_overlaps()
        report.append("## Spatial Relationships")
        report.append(f"Found {len(spatial_overlaps)} spatial overlaps:")
        
        for overlap in spatial_overlaps[:10]:  # Show first 10
            d1 = overlap['dataset1']
            d2 = overlap['dataset2']
            report.append(f"- {d1['domain']} ↔ {d2['domain']}: {d1['title'][:30]}... ↔ {d2['title'][:30]}...")
        
        if len(spatial_overlaps) > 10:
            report.append(f"... and {len(spatial_overlaps) - 10} more")
        report.append("")
        
        # Temporal overlaps
        temporal_overlaps = self.find_temporal_overlaps()
        report.append("## Temporal Relationships")
        report.append(f"Found {len(temporal_overlaps)} temporal overlaps:")
        
        for overlap in temporal_overlaps[:10]:  # Show first 10
            d1 = overlap['dataset1']
            d2 = overlap['dataset2']
            report.append(f"- {d1['domain']} ↔ {d2['domain']}: {overlap['period1']} ↔ {overlap['period2']}")
        
        if len(temporal_overlaps) > 10:
            report.append(f"... and {len(temporal_overlaps) - 10} more")
        report.append("")
        
        # Cross-domain opportunities
        report.append("## Cross-Domain Analysis Opportunities")
        
        # Find oceanographic + taxonomy combinations
        ocean_datasets = self.get_datasets_by_domain('oceanographic')
        taxonomy_datasets = self.get_datasets_by_domain('taxonomy')
        
        if ocean_datasets and taxonomy_datasets:
            report.append("### Species-Environment Analysis")
            report.append(f"Available combinations: {len(ocean_datasets)} oceanographic × {len(taxonomy_datasets)} taxonomy datasets")
            
            # Try one example
            ocean_id = list(ocean_datasets.keys())[0]
            taxonomy_id = list(taxonomy_datasets.keys())[0]
            
            try:
                joined_df = self.create_spatial_join(ocean_id, taxonomy_id)
                if not joined_df.empty:
                    analysis = self.analyze_species_environment_relationships(joined_df)
                    if analysis:
                        report.append(f"Example analysis: {len(joined_df)} spatially matched records")
                        if 'species_preferences' in analysis:
                            species_count = len(analysis['species_preferences'])
                            report.append(f"- {species_count} species with environmental data")
            except Exception as e:
                report.append(f"- Example analysis failed: {e}")
        
        # eDNA + taxonomy combinations
        edna_datasets = self.get_datasets_by_domain('edna')
        if edna_datasets and taxonomy_datasets:
            report.append("### eDNA-Taxonomy Validation")
            report.append(f"Available combinations: {len(edna_datasets)} eDNA × {len(taxonomy_datasets)} taxonomy datasets")
        
        # Otolith + other combinations
        otolith_datasets = self.get_datasets_by_domain('otolith')
        if otolith_datasets:
            report.append("### Otolith Morphometry Analysis")
            report.append(f"Available otolith datasets: {len(otolith_datasets)}")
            if taxonomy_datasets:
                report.append(f"- Can link with {len(taxonomy_datasets)} taxonomy datasets")
            if ocean_datasets:
                report.append(f"- Can link with {len(ocean_datasets)} oceanographic datasets")
        
        return "\\n".join(report)

def main():
    """Demonstrate cross-domain analysis capabilities"""
    print("🌊 CMLRE Cross-Domain Data Analyzer")
    print("=" * 50)
    
    # Initialize analyzer
    analyzer = CMLRECrossDomainAnalyzer()
    
    # Show dataset summary
    print("\\n📊 Dataset Summary:")
    datasets_df = analyzer.list_all_datasets()
    print(datasets_df.to_string(index=False))
    
    # Find relationships
    print("\\n🔍 Finding Spatial Relationships...")
    spatial_overlaps = analyzer.find_spatial_overlaps()
    print(f"Found {len(spatial_overlaps)} spatial overlaps")
    
    for overlap in spatial_overlaps[:5]:  # Show first 5
        d1 = overlap['dataset1']
        d2 = overlap['dataset2']
        print(f"  • {d1['domain']} ↔ {d2['domain']}: {d1['title'][:40]}... ↔ {d2['title'][:40]}...")
    
    print("\\n⏰ Finding Temporal Relationships...")
    temporal_overlaps = analyzer.find_temporal_overlaps()
    print(f"Found {len(temporal_overlaps)} temporal overlaps")
    
    for overlap in temporal_overlaps[:5]:  # Show first 5
        d1 = overlap['dataset1']
        d2 = overlap['dataset2']
        print(f"  • {d1['domain']} ↔ {d2['domain']}: {overlap['period1']} ↔ {overlap['period2']}")
    
    # Try cross-domain analysis
    print("\\n🔬 Cross-Domain Analysis Example:")
    
    ocean_datasets = analyzer.get_datasets_by_domain('oceanographic')
    taxonomy_datasets = analyzer.get_datasets_by_domain('taxonomy')
    
    if ocean_datasets and taxonomy_datasets:
        ocean_id = list(ocean_datasets.keys())[0]
        taxonomy_id = list(taxonomy_datasets.keys())[0]
        
        print(f"Joining oceanographic ({ocean_id[:8]}...) with taxonomy ({taxonomy_id[:8]}...)")
        
        try:
            joined_df = analyzer.create_spatial_join(ocean_id, taxonomy_id)
            if not joined_df.empty:
                print(f"✅ Successfully joined {len(joined_df)} records")
                print(f"Columns: {', '.join(joined_df.columns[:10])}{'...' if len(joined_df.columns) > 10 else ''}")
                
                # Analyze relationships
                analysis = analyzer.analyze_species_environment_relationships(joined_df)
                if analysis and 'environmental_ranges' in analysis:
                    species_count = len(analysis['environmental_ranges'])
                    print(f"📈 Environmental analysis for {species_count} species")
            else:
                print("❌ No spatial matches found")
        except Exception as e:
            print(f"❌ Analysis failed: {e}")
    else:
        print("❌ Need both oceanographic and taxonomy datasets for cross-domain analysis")
    
    # Generate full report
    print("\\n📋 Generating Cross-Domain Report...")
    report = analyzer.generate_cross_domain_report()
    
    # Save report
    with open('cross_domain_analysis_report.md', 'w') as f:
        f.write(report)
    
    print("✅ Report saved to: cross_domain_analysis_report.md")
    
    print("\\n💡 Next Steps:")
    print("1. Review the generated report")
    print("2. Use the analyzer methods for specific research questions")
    print("3. Adapt the spatial/temporal matching parameters")
    print("4. Integrate with your analysis workflows")

if __name__ == "__main__":
    main()

# Alias for backward compatibility
CrossDomainAnalyzer = CMLRECrossDomainAnalyzer