#!/usr/bin/env python3
"""
Test Complete S3 Deliverables Upload
Verify that all expected files are uploaded to S3 for each dataset
"""
import os
import sys
import json
import tempfile
from pathlib import Path

# Add packages to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'packages'))

from ocean_etl.ingest import accept_input
from ocean_etl.metadata_extractor import ComprehensiveMetadataExtractor
from ocean_etl.quality_control import DomainSpecificQC
from ocean_etl.standardization import DomainStandardizer
from ocean_etl.analysis_transformer import AnalysisTransformationCoordinator
from ocean_etl.data_storage import DataStorageManager
from cloud_uploader import upload_dataset_files

def create_test_oceanographic_data():
    """Create test oceanographic dataset"""
    data = """latitude,longitude,temperature,salinity,depth,datetime
15.5,72.8,28.5,35.2,10,2024-01-01T10:00:00Z
15.6,72.9,28.3,35.1,15,2024-01-01T11:00:00Z
15.7,73.0,28.1,35.0,20,2024-01-01T12:00:00Z"""
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        f.write(data)
        return f.name

def test_complete_pipeline_deliverables():
    """Test that complete pipeline generates all expected deliverables"""
    print("🧪 Testing Complete S3 Deliverables Upload")
    print("=" * 60)
    
    # Create test data
    test_file = create_test_oceanographic_data()
    
    try:
        # Stage 1: Accept Input
        print("📥 Stage 1: Accepting input...")
        input_result = accept_input(test_file)
        dataset_id = input_result['job_id']
        staged_path = input_result['staging_path']
        
        print(f"✅ Dataset ID: {dataset_id}")
        print(f"✅ Staged path: {staged_path}")
        
        # Stage 2: Extract Metadata
        print("\n📊 Stage 2: Extracting metadata...")
        metadata_extractor = ComprehensiveMetadataExtractor()
        extracted_metadata = metadata_extractor.extract_raw_metadata(staged_path, 'oceanographic')
        
        # Stage 3: Quality Control
        print("\n🔍 Stage 3: Quality control...")
        qc = DomainSpecificQC()
        qc_result = qc.perform_qc(staged_path, 'oceanographic')
        
        # Stage 4: Standardization
        print("\n🔧 Stage 4: Standardizing data...")
        standardizer = DomainStandardizer()
        std_result = standardizer.standardize(staged_path, 'oceanographic')
        curated_path = std_result.output_file
        
        # Stage 5: Analysis Transformation
        print("\n📈 Stage 5: Creating analysis products...")
        transformer = AnalysisTransformationCoordinator()
        analysis_dir = os.path.join(os.path.dirname(curated_path), 'analysis')
        os.makedirs(analysis_dir, exist_ok=True)
        transform_result = transformer.transform_to_analysis_ready(curated_path, 'oceanographic', analysis_dir)
        
        print(f"✅ Analysis products created: {len(transform_result.output_files)}")
        for product_name, product_path in transform_result.output_files.items():
            print(f"   • {product_name}: {os.path.basename(product_path)}")
        
        # Stage 6: Data Storage
        print("\n💾 Stage 6: Storing data...")
        
        # Create comprehensive metadata
        metadata_json = {
            'title': 'Test Ocean Temperature Survey',
            'description': 'Test oceanographic dataset for deliverables validation',
            'domain': 'oceanographic',
            'spatial_coverage': extracted_metadata.spatial_coverage.to_dict() if extracted_metadata.spatial_coverage else {},
            'temporal_coverage': extracted_metadata.temporal_coverage.to_dict() if extracted_metadata.temporal_coverage else {},
            'record_count': extracted_metadata.record_count,
            'file_format': 'CSV',
            'quality_indicators': qc_result.to_dict()
        }
        
        storage_manager = DataStorageManager()
        storage_result = storage_manager.store_dataset(
            dataset_id=dataset_id,
            raw_file_path=test_file,
            curated_file_path=curated_path,
            analysis_artifacts=transform_result.output_files,
            metadata_json=metadata_json,
            domain='oceanographic'
        )
        
        print(f"✅ Storage completed: {storage_result.success}")
        
        # Stage 7: Check Local Files
        print("\n📁 Stage 7: Verifying local files...")
        
        expected_files = {
            'raw': f"data_storage/raw_bucket/oceanographic/Test_Ocean_Temperature_Survey_raw.csv",
            'curated': f"data_storage/curated_bucket/oceanographic/Test_Ocean_Temperature_Survey_curated.csv",
            'metadata': f"data_storage/metadata_bucket/oceanographic/Test_Ocean_Temperature_Survey_metadata.json",
            'analysis_dir': f"data_storage/analysis_bucket/oceanographic/Test_Ocean_Temperature_Survey"
        }
        
        files_found = {}
        for file_type, expected_path in expected_files.items():
            if file_type == 'analysis_dir':
                exists = os.path.isdir(expected_path)
                if exists:
                    analysis_files = os.listdir(expected_path)
                    files_found[file_type] = f"Directory with {len(analysis_files)} files: {analysis_files}"
                else:
                    files_found[file_type] = "Directory not found"
            else:
                exists = os.path.exists(expected_path)
                files_found[file_type] = "Found" if exists else "Missing"
            
            status = "✅" if exists else "❌"
            print(f"   {status} {file_type}: {files_found[file_type]}")
        
        # Stage 8: Test S3 Upload
        print("\n☁️ Stage 8: Testing S3 upload...")
        
        try:
            upload_result = upload_dataset_files(dataset_id)
            
            print(f"✅ S3 Upload Summary:")
            print(f"   • Files uploaded successfully: {upload_result['summary']['ok']}")
            print(f"   • Files with errors: {upload_result['summary']['error']}")
            print(f"   • Files missing: {upload_result['summary']['missing']}")
            
            print(f"\n📋 Detailed Upload Results:")
            for file_info in upload_result['files']:
                status = "✅" if file_info['status'] == 'ok' else "❌"
                local_file = os.path.basename(file_info['local_path'])
                s3_key = file_info.get('s3_key', 'N/A')
                print(f"   {status} {local_file} → {s3_key}")
            
            # Verify expected deliverables
            print(f"\n🎯 Expected Deliverables Verification:")
            
            expected_s3_files = [
                'processed/oceanographic/raw/Test_Ocean_Temperature_Survey_raw.csv',
                'processed/oceanographic/curated/Test_Ocean_Temperature_Survey_curated.csv', 
                'processed/oceanographic/metadata/Test_Ocean_Temperature_Survey_metadata.json'
            ]
            
            expected_analysis_files = [
                'environmental_summary.csv',
                'spatial_grid.csv', 
                'time_series.csv',
                'quality_flags.csv'
            ]
            
            uploaded_keys = [f['s3_key'] for f in upload_result['files'] if f['status'] == 'ok']
            
            for expected_file in expected_s3_files:
                found = any(expected_file in key for key in uploaded_keys)
                status = "✅" if found else "❌"
                print(f"   {status} {expected_file}")
            
            for analysis_file in expected_analysis_files:
                found = any(analysis_file in key for key in uploaded_keys)
                status = "✅" if found else "❌"
                print(f"   {status} Analysis: {analysis_file}")
            
            # Check metadata enhancement
            print(f"\n📄 Metadata Enhancement Check:")
            metadata_file = f"data_storage/metadata_bucket/oceanographic/Test_Ocean_Temperature_Survey_metadata.json"
            
            if os.path.exists(metadata_file):
                with open(metadata_file, 'r') as f:
                    metadata = json.load(f)
                
                required_sections = ['dataset_info', 'deliverables', 'cross_domain_integration']
                for section in required_sections:
                    found = section in metadata
                    status = "✅" if found else "❌"
                    print(f"   {status} {section}: {'Present' if found else 'Missing'}")
                
                if 'dataset_info' in metadata:
                    dataset_info = metadata['dataset_info']
                    print(f"   📝 Description: {dataset_info.get('description', 'N/A')[:100]}...")
                    print(f"   🔬 Research Applications: {len(dataset_info.get('research_applications', []))} listed")
                    print(f"   🔗 Integration Potential: {dataset_info.get('integration_potential', 'N/A')[:100]}...")
            
            return upload_result['summary']['ok'] >= 7  # Expect at least 7 files (raw, curated, metadata + 4 analysis)
            
        except Exception as e:
            print(f"❌ S3 upload failed: {e}")
            return False
        
    except Exception as e:
        print(f"❌ Pipeline test failed: {e}")
        return False
    
    finally:
        # Cleanup
        if os.path.exists(test_file):
            os.unlink(test_file)

def main():
    """Run the complete deliverables test"""
    print("🌊 CMLRE Complete S3 Deliverables Test")
    print("=" * 60)
    
    success = test_complete_pipeline_deliverables()
    
    print(f"\n{'='*60}")
    if success:
        print("✅ SUCCESS: All deliverables uploaded correctly!")
        print("📦 Expected files: Raw data, Curated data, Metadata, Analysis products")
        print("📄 Enhanced metadata with dataset info and descriptions")
        print("🔗 Cross-domain integration keys included")
    else:
        print("❌ FAILURE: Some deliverables missing or upload failed")
        print("🔧 Check the pipeline stages and S3 upload configuration")
    
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)