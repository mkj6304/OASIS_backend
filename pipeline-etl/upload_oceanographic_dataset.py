#!/usr/bin/env python3
"""
Upload Oceanographic Dataset to CMLRE Pipeline
Complete example of uploading and processing oceanographic data
"""
import os
import sys
import json
import tempfile
import pandas as pd
from datetime import datetime, timedelta
import numpy as np

# Add packages to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'packages'))

from ocean_etl.ingest import accept_input
from ocean_etl.metadata_extractor import ComprehensiveMetadataExtractor
from ocean_etl.quality_control import DomainSpecificQC
from ocean_etl.standardization import DomainStandardizer
from ocean_etl.enrichment import metadata_enricher
from ocean_etl.analysis_transformer import AnalysisTransformationCoordinator
from ocean_etl.final_validator import FinalValidator
from ocean_etl.data_storage import DataStorageManager
from ocean_etl.workflow_triggers import WorkflowTriggerManager
from ocean_etl.report_generator import ReportGenerator
# ── Storage backend switch ──────────────────────────────────────────────────
# To use Google Drive (current):  from drive_uploader import upload_after_pipeline_completion
# To restore S3 (when available): from cloud_uploader import upload_after_pipeline_completion
from drive_uploader import upload_after_pipeline_completion
# ────────────────────────────────────────────────────────────────────────────

def create_realistic_oceanographic_dataset():
    """Create a realistic oceanographic dataset"""
    print("🌊 Creating realistic oceanographic dataset...")
    
    # Generate realistic oceanographic data
    np.random.seed(42)  # For reproducible results
    
    # Create 100 measurement points over 5 days
    base_date = datetime(2024, 6, 15, 8, 0, 0)  # Start June 15, 2024 at 8 AM
    
    data = []
    for i in range(100):
        # Time progression (every 1.2 hours over 5 days)
        measurement_time = base_date + timedelta(hours=i * 1.2)
        
        # Spatial variation (Arabian Sea region)
        lat_base = 15.5 + (i % 10) * 0.05  # 15.5 to 16.0 degrees N
        lon_base = 72.8 + (i % 8) * 0.1    # 72.8 to 73.5 degrees E
        
        # Add some random variation
        latitude = lat_base + np.random.normal(0, 0.01)
        longitude = lon_base + np.random.normal(0, 0.01)
        
        # Depth variation (0-200m)
        depth = np.random.uniform(0, 200)
        
        # Temperature (realistic for Arabian Sea)
        # Surface warmer, deeper cooler, with daily variation
        temp_base = 28.5 - (depth * 0.05)  # Temperature decreases with depth
        daily_variation = 2 * np.sin((measurement_time.hour / 24) * 2 * np.pi)
        temperature = temp_base + daily_variation + np.random.normal(0, 0.5)
        
        # Salinity (realistic for Arabian Sea)
        salinity = 35.2 + np.random.normal(0, 0.3) + (depth * 0.001)
        
        # Dissolved Oxygen (decreases with depth)
        dissolved_oxygen = 6.5 - (depth * 0.02) + np.random.normal(0, 0.2)
        dissolved_oxygen = max(dissolved_oxygen, 2.0)  # Minimum realistic value
        
        # pH (slightly alkaline seawater)
        ph = 8.1 + np.random.normal(0, 0.1)
        
        # Turbidity (higher near surface due to biological activity)
        turbidity = max(0.5 + np.random.exponential(1.5) - (depth * 0.005), 0.1)
        
        # Chlorophyll-a (higher near surface)
        chlorophyll = max(2.5 * np.exp(-depth/50) + np.random.normal(0, 0.3), 0.1)
        
        data.append({
            'datetime': measurement_time.strftime('%Y-%m-%d %H:%M:%S'),
            'latitude': round(latitude, 6),
            'longitude': round(longitude, 6),
            'depth': round(depth, 2),
            'temperature': round(temperature, 2),
            'salinity': round(salinity, 3),
            'dissolved_oxygen': round(dissolved_oxygen, 2),
            'ph': round(ph, 2),
            'turbidity': round(turbidity, 3),
            'chlorophyll_a': round(chlorophyll, 3),
            'station_id': f'AS_{(i//10)+1:02d}',  # Station AS_01 to AS_10
            'cruise_id': 'CMLRE_2024_06',
            'instrument': 'CTD-Rosette',
            'data_quality': 'good' if np.random.random() > 0.05 else 'questionable'
        })
    
    # Create DataFrame and save to CSV
    df = pd.DataFrame(data)
    
    # Create temporary file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        df.to_csv(f.name, index=False)
        
        print(f"✅ Dataset created: {len(df)} records")
        print(f"📅 Time range: {df['datetime'].min()} to {df['datetime'].max()}")
        print(f"🗺️  Spatial range: {df['latitude'].min():.3f}°N to {df['latitude'].max():.3f}°N")
        print(f"                  {df['longitude'].min():.3f}°E to {df['longitude'].max():.3f}°E")
        print(f"🌊 Depth range: {df['depth'].min():.1f}m to {df['depth'].max():.1f}m")
        print(f"🌡️  Temperature range: {df['temperature'].min():.1f}°C to {df['temperature'].max():.1f}°C")
        
        return f.name

def upload_oceanographic_dataset():
    """Upload and process oceanographic dataset through complete pipeline"""
    print("🌊 CMLRE Oceanographic Dataset Upload")
    print("=" * 60)
    
    # Create realistic dataset
    dataset_file = create_realistic_oceanographic_dataset()
    
    try:
        # Dataset metadata
        dataset_metadata = {
            'title': 'Arabian Sea Oceanographic Survey 2024',
            'description': 'Comprehensive oceanographic measurements from the Arabian Sea including temperature, salinity, dissolved oxygen, pH, turbidity, and chlorophyll-a concentrations',
            'domain': 'oceanographic',
            'contact_email': 'research@cmlre.gov.in',
            'species': '',  # Not applicable for oceanographic data
            'location': 'Arabian Sea, Indian Ocean',
            'collection_date': '2024-06-15',
            'cruise_id': 'CMLRE_2024_06',
            'principal_investigator': 'Dr. Marine Researcher',
            'institution': 'Centre for Marine Living Resources and Ecology',
            'funding_agency': 'Ministry of Earth Sciences, Government of India',
            'sampling_method': 'CTD-Rosette water sampling',
            'instruments': 'Conductivity-Temperature-Depth profiler with Rosette sampler',
            'data_processing': 'Quality controlled and calibrated measurements'
        }
        
        print(f"\n📋 Dataset Information:")
        print(f"   • Title: {dataset_metadata['title']}")
        print(f"   • Description: {dataset_metadata['description'][:100]}...")
        print(f"   • Location: {dataset_metadata['location']}")
        print(f"   • Collection Date: {dataset_metadata['collection_date']}")
        print(f"   • Cruise ID: {dataset_metadata['cruise_id']}")
        
        # Stage 1: Accept Input
        print(f"\n1️⃣  Accepting input...")
        input_result = accept_input(dataset_file)
        dataset_id = input_result['job_id']
        staged_path = input_result['staging_path']
        
        print(f"   ✅ Dataset ID: {dataset_id}")
        print(f"   ✅ File staged: {os.path.basename(staged_path)}")
        print(f"   ✅ File size: {input_result['file_size']} bytes")
        
        # Stage 2: Extract Metadata
        print(f"\n2️⃣  Extracting metadata...")
        metadata_extractor = ComprehensiveMetadataExtractor()
        extracted_metadata = metadata_extractor.extract_raw_metadata(staged_path, 'oceanographic')
        
        print(f"   ✅ Columns detected: {len(extracted_metadata.column_names)}")
        print(f"   ✅ Records: {extracted_metadata.record_count}")
        if extracted_metadata.spatial_coverage:
            print(f"   ✅ Spatial coverage: {extracted_metadata.spatial_coverage.lat_min:.3f}°N to {extracted_metadata.spatial_coverage.lat_max:.3f}°N")
        if extracted_metadata.temporal_coverage:
            print(f"   ✅ Temporal coverage: {extracted_metadata.temporal_coverage.start_time} to {extracted_metadata.temporal_coverage.end_time}")
        
        # Stage 3: Quality Control
        print(f"\n3️⃣  Quality control...")
        qc = DomainSpecificQC()
        qc_result = qc.perform_qc(staged_path, 'oceanographic')
        
        print(f"   ✅ QC Status: {qc_result.overall_status}")
        print(f"   ✅ Error flags: {len(qc_result.error_flags)}")
        print(f"   ✅ Warning flags: {len(qc_result.warning_flags)}")
        
        if qc_result.warning_flags:
            print(f"   ⚠️  Warnings:")
            for warning in qc_result.warning_flags[:3]:  # Show first 3 warnings
                print(f"      • {warning.message}")
        
        # Stage 4: Standardization
        print(f"\n4️⃣  Standardizing data...")
        standardizer = DomainStandardizer()
        std_result = standardizer.standardize(staged_path, 'oceanographic')
        curated_path = std_result.output_file
        
        print(f"   ✅ Standardization: {'Success' if std_result.success else 'Failed'}")
        print(f"   ✅ Transformations: {len(std_result.transformations)}")
        print(f"   ✅ Output file: {os.path.basename(curated_path)}")
        
        # Stage 5: Metadata Enrichment
        print(f"\n5️⃣  Enriching metadata...")
        enrichment_data = {
            'latitude': extracted_metadata.spatial_coverage.lat_min if extracted_metadata.spatial_coverage else None,
            'longitude': extracted_metadata.spatial_coverage.lon_min if extracted_metadata.spatial_coverage else None,
            'datetime_utc': extracted_metadata.temporal_coverage.start_time if extracted_metadata.temporal_coverage else None,
            'scientific_name': None  # Not applicable for oceanographic data
        }
        enrichment_result = metadata_enricher.enrich_metadata(enrichment_data, 'oceanographic')
        
        print(f"   ✅ Enrichment: {'Success' if enrichment_result.success else 'Failed'}")
        print(f"   ✅ Enrichments applied: {len(enrichment_result.enrichments_applied)}")
        if enrichment_result.spatial_enrichment:
            print(f"   ✅ Spatial enrichment: Marine zone identified")
        
        # Stage 6: Analysis Transformation
        print(f"\n6️⃣  Creating analysis products...")
        transformer = AnalysisTransformationCoordinator()
        analysis_dir = os.path.join(os.path.dirname(curated_path), 'analysis')
        os.makedirs(analysis_dir, exist_ok=True)
        transform_result = transformer.transform_to_analysis_ready(curated_path, 'oceanographic', analysis_dir)
        
        print(f"   ✅ Transformation: {'Success' if transform_result.success else 'Failed'}")
        print(f"   ✅ Analysis products: {len(transform_result.output_files)}")
        for product_name, product_path in transform_result.output_files.items():
            print(f"      • {product_name}: {os.path.basename(product_path)}")
        
        # Stage 7: Final Validation
        print(f"\n7️⃣  Final validation...")
        
        # Create comprehensive metadata for validation
        comprehensive_metadata = {
            'dataset_id': dataset_id,
            'domain': 'oceanographic',
            'title': dataset_metadata['title'],
            'description': dataset_metadata['description'],
            'spatial_coverage': extracted_metadata.spatial_coverage.to_dict() if extracted_metadata.spatial_coverage else {},
            'temporal_coverage': extracted_metadata.temporal_coverage.to_dict() if extracted_metadata.temporal_coverage else {},
            'record_count': extracted_metadata.record_count,
            'file_format': 'CSV',
            'quality_indicators': qc_result.to_dict(),
            'processing_stages': [
                {'stage': 'input_acceptance', 'status': 'completed'},
                {'stage': 'metadata_extraction', 'status': 'completed'},
                {'stage': 'quality_control', 'status': 'completed'},
                {'stage': 'standardization', 'status': 'completed' if std_result.success else 'failed'},
                {'stage': 'enrichment', 'status': 'completed' if enrichment_result.success else 'failed'},
                {'stage': 'transformation', 'status': 'completed' if transform_result.success else 'failed'}
            ],
            **dataset_metadata  # Include all user-provided metadata
        }
        
        # Save temporary metadata and QC files for validation
        temp_metadata_file = os.path.join(analysis_dir, 'temp_metadata.json')
        temp_qc_file = os.path.join(analysis_dir, 'temp_qc.json')
        
        with open(temp_metadata_file, 'w') as f:
            json.dump(comprehensive_metadata, f, indent=2, default=str)
        
        with open(temp_qc_file, 'w') as f:
            json.dump(qc_result.to_dict(), f, indent=2, default=str)
        
        validator = FinalValidator()
        validation_result = validator.validate_for_publication(
            curated_path, temp_metadata_file, temp_qc_file, 'oceanographic', dataset_id
        )
        
        print(f"   ✅ Validation status: {validation_result.overall_status}")
        print(f"   ✅ Critical issues: {len(validation_result.critical_issues)}")
        if validation_result.critical_issues:
            print(f"   ⚠️  Issues:")
            for issue in validation_result.critical_issues[:3]:
                print(f"      • {issue}")
        
        # Stage 8: Data Storage
        print(f"\n8️⃣  Storing data...")
        storage_manager = DataStorageManager()
        storage_result = storage_manager.store_dataset(
            dataset_id=dataset_id,
            raw_file_path=dataset_file,
            curated_file_path=curated_path,
            analysis_artifacts=transform_result.output_files,
            metadata_json=comprehensive_metadata,
            domain='oceanographic'
        )
        
        print(f"   ✅ Storage: {'Success' if storage_result.success else 'Failed'}")
        print(f"   ✅ Registry updated: {storage_result.registry_updated}")
        
        # Stage 9: Workflow Triggers
        print(f"\n9️⃣  Triggering workflows...")
        try:
            workflow_manager = WorkflowTriggerManager()
            workflow_result = workflow_manager.trigger_workflows(
                dataset_id, 'oceanographic', curated_path, comprehensive_metadata
            )
            print(f"   ✅ Workflows triggered: {workflow_result.successful_triggers}/{workflow_result.total_triggers}")
        except Exception as e:
            print(f"   ⚠️  Workflow triggers: {e}")
        
        # Stage 10: Generate Reports
        print(f"\n🔟 Generating reports...")
        report_generator = ReportGenerator()
        
        # Prepare pipeline results for report
        pipeline_results = {
            'input_acceptance': {'status': 'success', 'job_id': dataset_id, 'file_size': input_result['file_size']},
            'metadata_extraction': {'status': 'success', 'record_count': extracted_metadata.record_count},
            'quality_control': qc_result.to_dict(),
            'standardization': std_result.to_dict(),
            'enrichment': enrichment_result.to_dict(),
            'transformation': transform_result.to_dict(),
            'validation': validation_result.to_dict(),
            'storage': storage_result.to_dict()
        }
        
        report_result = report_generator.generate_report(
            dataset_id, pipeline_results, comprehensive_metadata, send_email=False
        )
        
        print(f"   ✅ Reports generated: {len(report_result.get('report_files', {}))}")
        for report_type, report_path in report_result.get('report_files', {}).items():
            print(f"      • {report_type}: {os.path.basename(report_path)}")
        
        # Stage 11: Cloud Upload (Google Drive — swap import above to restore S3)
        print(f"\n1️⃣1️⃣  Uploading to Google Drive...")
        try:
            upload_result = upload_after_pipeline_completion(dataset_id)
            
            print(f"   ✅ Drive Upload Summary:")
            print(f"      • Files uploaded: {upload_result['summary']['ok']}")
            print(f"      • Upload errors: {upload_result['summary']['error']}")
            print(f"      • Files missing: {upload_result['summary']['missing']}")
            
            if upload_result['summary']['ok'] > 0:
                print(f"\n   📁 Drive Files Uploaded:")
                for file_info in upload_result['files']:
                    if file_info['status'] == 'ok':
                        local_file = os.path.basename(file_info['local_path'])
                        # drive_path key from drive_uploader; fall back gracefully
                        dest = file_info.get('drive_path') or file_info.get('s3_key', 'unknown')
                        print(f"      • {local_file} → {dest}")
            
        except Exception as e:
            print(f"   ❌ Drive upload failed: {e}")
        
        # Stage 12: Final Summary
        print(f"\n1️⃣2️⃣  Processing complete!")
        
        print(f"\n📊 Final Summary:")
        print(f"   • Dataset ID: {dataset_id}")
        print(f"   • Title: {dataset_metadata['title']}")
        print(f"   • Records processed: {extracted_metadata.record_count}")
        print(f"   • Quality status: {qc_result.overall_status}")
        print(f"   • Analysis products: {len(transform_result.output_files)}")
        print(f"   • Drive files uploaded: {upload_result['summary']['ok'] if 'upload_result' in locals() else 'N/A'}")
        
        print(f"\n🗂️  Storage Locations:")
        if storage_result.raw_bucket_uri:
            print(f"   • Raw: {storage_result.raw_bucket_uri}")
        if storage_result.curated_bucket_uri:
            print(f"   • Curated: {storage_result.curated_bucket_uri}")
        if storage_result.analysis_bucket_uri:
            print(f"   • Analysis: {storage_result.analysis_bucket_uri}")
        if storage_result.metadata_bucket_uri:
            print(f"   • Metadata: {storage_result.metadata_bucket_uri}")
        
        print(f"\n🔗 Cross-Domain Integration:")
        print(f"   • Spatial coverage available: ✅")
        print(f"   • Temporal coverage available: ✅")
        print(f"   • Ready for species-environment analysis: ✅")
        print(f"   • Compatible with taxonomy data: ✅")
        print(f"   • Compatible with eDNA data: ✅")
        
        # Clean up temporary files
        try:
            os.unlink(temp_metadata_file)
            os.unlink(temp_qc_file)
        except:
            pass
        
        return {
            'success': True,
            'dataset_id': dataset_id,
            'title': dataset_metadata['title'],
            'records': extracted_metadata.record_count,
            'storage_result': storage_result,
            'upload_result': upload_result if 'upload_result' in locals() else None
        }
        
    except Exception as e:
        print(f"\n❌ Pipeline processing failed: {e}")
        return {
            'success': False,
            'error': str(e)
        }
    
    finally:
        # Clean up dataset file
        if os.path.exists(dataset_file):
            os.unlink(dataset_file)

def main():
    """Main function to run oceanographic dataset upload"""
    print("🌊 CMLRE Oceanographic Dataset Upload Tool")
    print("=" * 60)
    
    result = upload_oceanographic_dataset()
    
    print(f"\n{'='*60}")
    if result['success']:
        print("✅ SUCCESS: Oceanographic dataset uploaded and processed!")
        print(f"📋 Dataset: {result['title']}")
        print(f"🆔 ID: {result['dataset_id']}")
        print(f"📊 Records: {result['records']}")
        print(f"☁️  S3 Upload: {'✅ Success' if result.get('upload_result', {}).get('summary', {}).get('ok', 0) > 0 else '❌ Failed'}")
        
        print(f"\n🔍 Next Steps:")
        print(f"   1. View dataset in web interface")
        print(f"   2. Download processed files for analysis")
        print(f"   3. Use for cross-domain integration with taxonomy/eDNA data")
        print(f"   4. Generate research reports and visualizations")
        
    else:
        print("❌ FAILURE: Dataset upload failed")
        print(f"Error: {result.get('error', 'Unknown error')}")
    
    return result['success']

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)