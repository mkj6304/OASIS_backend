#!/usr/bin/env python3
"""
CMLRE Metadata Browser
Browse and analyze comprehensive metadata from the ocean data pipeline
"""
import sys
import os
import json
from datetime import datetime
from pathlib import Path

sys.path.append('packages')

def browse_all_metadata():
    """Browse all available metadata files"""
    metadata_dir = "/data/metadata"
    
    if not os.path.exists(metadata_dir):
        print("❌ No metadata directory found")
        return
    
    metadata_files = [f for f in os.listdir(metadata_dir) if f.endswith('.json')]
    
    if not metadata_files:
        print("❌ No metadata files found")
        return
    
    print("🔍 CMLRE Metadata Browser")
    print("=" * 50)
    print(f"📊 Found {len(metadata_files)} metadata records")
    print()
    
    for i, filename in enumerate(metadata_files, 1):
        filepath = os.path.join(metadata_dir, filename)
        
        try:
            with open(filepath, 'r') as f:
                metadata = json.load(f)
            
            print(f"{i}. 📄 {metadata['file_name']}")
            print(f"   🔗 Hash: {metadata['file_hash'][:16]}...")
            print(f"   📅 Ingested: {metadata['ingestion_timestamp']}")
            print(f"   🏷️  Domain: {metadata['domain_classification']['primary_domain']}")
            print(f"   ✅ QC Status: {metadata['quality_control']['status']}")
            print(f"   🌍 Marine Zone: {metadata['spatial_coverage'].get('marine_zone', 'Unknown')}")
            print(f"   📈 Processing Stages: {len(metadata['data_lineage']['processing_stages'])}")
            print()
            
        except Exception as e:
            print(f"   ❌ Error reading {filename}: {e}")

def browse_specific_metadata(file_hash_prefix):
    """Browse specific metadata by file hash prefix"""
    metadata_dir = "/data/metadata"
    
    if not os.path.exists(metadata_dir):
        print("❌ No metadata directory found")
        return
    
    # Find matching file
    matching_files = []
    for filename in os.listdir(metadata_dir):
        if filename.startswith(file_hash_prefix) and filename.endswith('.json'):
            matching_files.append(filename)
    
    if not matching_files:
        print(f"❌ No metadata found for hash prefix: {file_hash_prefix}")
        return
    
    if len(matching_files) > 1:
        print(f"⚠️  Multiple matches found for {file_hash_prefix}:")
        for f in matching_files:
            print(f"   - {f}")
        return
    
    filepath = os.path.join(metadata_dir, matching_files[0])
    
    try:
        with open(filepath, 'r') as f:
            metadata = json.load(f)
        
        print("🔍 Detailed Metadata View")
        print("=" * 60)
        
        # File Information
        print("📄 FILE INFORMATION")
        print("-" * 20)
        print(f"Name: {metadata['file_name']}")
        print(f"Size: {metadata['file_size']:,} bytes")
        print(f"Hash: {metadata['file_hash']}")
        print(f"Original Path: {metadata['original_path']}")
        print(f"Pipeline Version: {metadata['pipeline_version']}")
        print(f"Processing Status: {metadata['processing_status']}")
        print()
        
        # Timestamps
        print("⏰ TIMESTAMPS")
        print("-" * 15)
        print(f"Ingestion: {metadata['ingestion_timestamp']}")
        print(f"Last Updated: {metadata['last_updated']}")
        print()
        
        # Domain Classification
        print("🏷️  DOMAIN CLASSIFICATION")
        print("-" * 25)
        dc = metadata['domain_classification']
        print(f"Primary Domain: {dc['primary_domain']}")
        print(f"Data Type: {dc['data_type']}")
        print(f"Domain Tags: {', '.join(dc['domain_tags'])}")
        print(f"Confidence Score: {dc['confidence_score']}")
        print()
        
        # Spatial Coverage
        print("🌍 SPATIAL COVERAGE")
        print("-" * 20)
        sc = metadata['spatial_coverage']
        print(f"Marine Zone: {sc.get('marine_zone', 'Unknown')}")
        if sc.get('min_latitude'):
            print(f"Latitude Range: {sc['min_latitude']} to {sc['max_latitude']}")
        if sc.get('min_longitude'):
            print(f"Longitude Range: {sc['min_longitude']} to {sc['max_longitude']}")
        if sc.get('min_depth'):
            print(f"Depth Range: {sc['min_depth']} to {sc['max_depth']} m")
        print(f"Coordinate System: {sc['coordinate_system']}")
        print()
        
        # Temporal Coverage
        print("📅 TEMPORAL COVERAGE")
        print("-" * 20)
        tc = metadata['temporal_coverage']
        if tc.get('start_date'):
            print(f"Date Range: {tc['start_date']} to {tc['end_date']}")
        if tc.get('temporal_resolution'):
            print(f"Temporal Resolution: {tc['temporal_resolution']}")
        if tc.get('monsoon_season'):
            print(f"Monsoon Season: {tc['monsoon_season']}")
        print()
        
        # Quality Control
        print("✅ QUALITY CONTROL")
        print("-" * 18)
        qc = metadata['quality_control']
        print(f"Status: {qc['status']}")
        print(f"QC Timestamp: {qc['qc_timestamp']}")
        print(f"QC Version: {qc['qc_version']}")
        if qc['flags']:
            print(f"Flags: {', '.join(qc['flags'])}")
        else:
            print("Flags: None")
        print(f"Validation Rules: {', '.join(qc['validation_rules_applied'])}")
        print(f"Manual Review Required: {qc['manual_review_required']}")
        print()
        
        # Enrichment Information
        print("🔧 ENRICHMENT INFORMATION")
        print("-" * 28)
        enr = metadata['enrichment']
        if enr.get('station_id'):
            print(f"Station ID: {enr['station_id']}")
        if enr.get('cruise_id'):
            print(f"Cruise ID: {enr['cruise_id']}")
        if enr.get('project_id'):
            print(f"Project ID: {enr['project_id']}")
        if enr.get('habitat_type'):
            print(f"Habitat Type: {enr['habitat_type']}")
        
        # Institutional metadata
        inst_meta = enr.get('institutional_metadata', {})
        if inst_meta:
            print(f"Institution: {inst_meta.get('institution')}")
            print(f"Ministry: {inst_meta.get('ministry')}")
            print(f"Country: {inst_meta.get('country')}")
        
        # Environmental context
        env_context = enr.get('environmental_context', {})
        if env_context:
            print("Environmental Context:")
            for key, value in env_context.items():
                print(f"  - {key}: {value}")
        print()
        
        # Data Lineage
        print("📊 DATA LINEAGE")
        print("-" * 15)
        dl = metadata['data_lineage']
        print(f"Raw File: {dl.get('raw_file_path', 'N/A')}")
        print(f"Staging Path: {dl.get('staging_path', 'N/A')}")
        print(f"Standardized Path: {dl.get('standardized_path', 'N/A')}")
        
        if dl.get('transformed_paths'):
            print(f"Transformed Files: {len(dl['transformed_paths'])}")
            for path in dl['transformed_paths']:
                print(f"  - {path}")
        
        if dl.get('artifact_paths'):
            print(f"Artifacts: {len(dl['artifact_paths'])}")
            for path in dl['artifact_paths']:
                print(f"  - {path}")
        
        if dl.get('report_paths'):
            print(f"Reports: {len(dl['report_paths'])}")
            for path in dl['report_paths']:
                print(f"  - {path}")
        print()
        
        # Processing Stages
        print("⚙️  PROCESSING STAGES")
        print("-" * 20)
        stages = dl.get('processing_stages', [])
        for i, stage in enumerate(stages, 1):
            status_icon = "✅" if stage['status'] == 'completed' else "❌" if stage['status'] == 'failed' else "⏳"
            print(f"{i}. {status_icon} {stage['stage_name']}")
            print(f"   Timestamp: {stage['timestamp']}")
            print(f"   Status: {stage['status']}")
            if stage.get('processing_time_seconds'):
                print(f"   Processing Time: {stage['processing_time_seconds']:.2f}s")
            if stage.get('error_message'):
                print(f"   Error: {stage['error_message']}")
            print()
        
    except Exception as e:
        print(f"❌ Error reading metadata: {e}")

def generate_metadata_report():
    """Generate a comprehensive metadata report"""
    metadata_dir = "/data/metadata"
    
    if not os.path.exists(metadata_dir):
        print("❌ No metadata directory found")
        return
    
    metadata_files = [f for f in os.listdir(metadata_dir) if f.endswith('.json')]
    
    if not metadata_files:
        print("❌ No metadata files found")
        return
    
    print("📋 CMLRE Metadata Report")
    print("=" * 40)
    print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Statistics
    total_files = len(metadata_files)
    domains = {}
    qc_status = {}
    marine_zones = {}
    total_size = 0
    
    for filename in metadata_files:
        filepath = os.path.join(metadata_dir, filename)
        
        try:
            with open(filepath, 'r') as f:
                metadata = json.load(f)
            
            # Collect statistics
            domain = metadata['domain_classification']['primary_domain']
            domains[domain] = domains.get(domain, 0) + 1
            
            qc = metadata['quality_control']['status']
            qc_status[qc] = qc_status.get(qc, 0) + 1
            
            zone = metadata['spatial_coverage'].get('marine_zone', 'Unknown')
            marine_zones[zone] = marine_zones.get(zone, 0) + 1
            
            total_size += metadata['file_size']
            
        except Exception:
            continue
    
    print(f"📊 SUMMARY STATISTICS")
    print(f"Total Datasets: {total_files}")
    print(f"Total Data Size: {total_size:,} bytes ({total_size/1024/1024:.2f} MB)")
    print()
    
    print("🏷️  DOMAIN DISTRIBUTION")
    for domain, count in sorted(domains.items()):
        percentage = (count / total_files) * 100
        print(f"  {domain}: {count} ({percentage:.1f}%)")
    print()
    
    print("✅ QUALITY CONTROL STATUS")
    for status, count in sorted(qc_status.items()):
        percentage = (count / total_files) * 100
        print(f"  {status}: {count} ({percentage:.1f}%)")
    print()
    
    print("🌍 MARINE ZONE COVERAGE")
    for zone, count in sorted(marine_zones.items()):
        percentage = (count / total_files) * 100
        print(f"  {zone}: {count} ({percentage:.1f}%)")
    print()

def main():
    """Main function"""
    if len(sys.argv) < 2:
        print("🔍 CMLRE Metadata Browser")
        print("Usage:")
        print("  python browse_metadata.py list                    # List all metadata")
        print("  python browse_metadata.py view <hash_prefix>      # View specific metadata")
        print("  python browse_metadata.py report                  # Generate summary report")
        return
    
    command = sys.argv[1]
    
    if command == "list":
        browse_all_metadata()
    elif command == "view" and len(sys.argv) > 2:
        browse_specific_metadata(sys.argv[2])
    elif command == "report":
        generate_metadata_report()
    else:
        print("❌ Invalid command. Use 'list', 'view <hash>', or 'report'")

if __name__ == "__main__":
    main()