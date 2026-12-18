#!/usr/bin/env python3
"""
Data Browser for Ocean Data Pipeline Outputs
"""
import os
import json
import pandas as pd
from pathlib import Path

def browse_dataset(dataset_id_prefix):
    """Browse a specific dataset by ID prefix"""
    catalog_path = "/data/curated/catalog.jsonl"
    if not os.path.exists(catalog_path):
        print("No datasets found.")
        return
    
    # Find matching dataset
    with open(catalog_path, 'r') as f:
        for line in f:
            entry = json.loads(line.strip())
            if entry['id'].startswith(dataset_id_prefix):
                print(f"📊 Dataset: {entry['file_name']}")
                print(f"🔍 ID: {entry['id']}")
                
                # Find and show QC report
                qc_file = f"/data/curated/{entry['file_name']}.qc.json"
                if os.path.exists(qc_file):
                    with open(qc_file, 'r') as qf:
                        qc_data = json.load(qf)
                        print(f"✅ QC Status: {'PASSED' if qc_data['qc']['passed'] else 'FAILED'}")
                        if qc_data['qc']['flags']:
                            print(f"⚠️  QC Flags: {', '.join(qc_data['qc']['flags'])}")
                        
                        # Show storage locations
                        storage = qc_data.get('storage', {})
                        print(f"📂 Raw: {storage.get('raw', 'N/A')}")
                        print(f"📂 Curated: {storage.get('curated', 'N/A')}")
                        
                        # Show artifacts
                        artifacts = storage.get('artifacts', [])
                        if artifacts:
                            print(f"📁 Artifacts ({len(artifacts)}):")
                            for artifact in artifacts:
                                print(f"   - {os.path.basename(artifact)}")
                
                return entry
    
    print(f"Dataset with ID prefix '{dataset_id_prefix}' not found.")
    return None

def show_summary():
    """Show summary of all datasets"""
    print("🌊 Ocean Data Pipeline - Dataset Summary")
    print("=" * 50)
    
    catalog_path = "/data/curated/catalog.jsonl"
    if not os.path.exists(catalog_path):
        print("No datasets found.")
        return
    
    datasets = []
    with open(catalog_path, 'r') as f:
        for line in f:
            entry = json.loads(line.strip())
            
            # Get file size and type
            raw_path = f"/data/raw/{entry['file_name']}"
            file_size = os.path.getsize(raw_path) if os.path.exists(raw_path) else 0
            file_ext = os.path.splitext(entry['file_name'])[1]
            
            # Get QC status
            qc_file = f"/data/curated/{entry['file_name']}.qc.json"
            qc_status = "UNKNOWN"
            if os.path.exists(qc_file):
                with open(qc_file, 'r') as qf:
                    qc_data = json.load(qf)
                    qc_status = "PASSED" if qc_data['qc']['passed'] else "FAILED"
            
            datasets.append({
                'File': entry['file_name'],
                'ID': entry['id'][:16] + '...',
                'Type': file_ext,
                'Size (bytes)': file_size,
                'QC Status': qc_status
            })
    
    if datasets:
        df = pd.DataFrame(datasets)
        print(df.to_string(index=False))
        print(f"\nTotal datasets: {len(datasets)}")
    else:
        print("No datasets found.")

def show_storage_stats():
    """Show storage statistics"""
    print("💾 Storage Statistics")
    print("=" * 30)
    
    for directory, name in [("/data/raw", "Raw Data"), ("/data/curated", "Curated Data")]:
        if os.path.exists(directory):
            files = os.listdir(directory)
            total_size = sum(os.path.getsize(os.path.join(directory, f)) for f in files if os.path.isfile(os.path.join(directory, f)))
            print(f"{name}: {len(files)} files, {total_size:,} bytes")
        else:
            print(f"{name}: Directory not found")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        command = sys.argv[1]
        if command == "browse" and len(sys.argv) > 2:
            browse_dataset(sys.argv[2])
        elif command == "stats":
            show_storage_stats()
        else:
            print("Usage: python browse_data.py [browse <id_prefix>|stats]")
    else:
        show_summary()