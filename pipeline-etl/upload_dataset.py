#!/usr/bin/env python3
"""
Dataset Upload Script for Ocean Data Ingestion Pipeline
"""
import sys
import os
import shutil
import argparse
import json
from pathlib import Path

sys.path.append('packages')
from ocean_etl import ingest
from ocean_etl.ingest import accept_input, validate_file_format, classify_dataset
from ocean_etl.metadata_extractor import ComprehensiveMetadataExtractor
from ocean_etl.quality_control import DomainSpecificQC
from ocean_etl.standardization import DomainStandardizer
from ocean_etl.enrichment import metadata_enricher
from ocean_etl.analysis_transformer import AnalysisTransformationCoordinator
from ocean_etl.final_validator import FinalValidator
from ocean_etl.data_storage import DataStorageManager
from ocean_etl.workflow_triggers import WorkflowTriggerManager
from ocean_etl.report_generator import ReportGenerator

def upload_and_process(file_path, description=""):
    """Upload and process a new dataset through the pipeline"""
    
    if not os.path.exists(file_path):
        print(f"❌ Error: File not found: {file_path}")
        return False
    
    file_name = os.path.basename(file_path)
    print(f"🌊 Processing: {file_name}")
    if description:
        print(f"📝 Description: {description}")
    print("=" * 60)
    
    try:
        # Run the full pipeline
        print("1. Accepting input...")
        record = ingest.accept_input(file_path)
        
        print("2. Validating format...")
        ok, errs = ingest.validate_file_format(record["staging_path"])
        if not ok:
            print(f"   ❌ Validation failed: {errs}")
            return False
        
        print("3. Classifying dataset...")
        classification = ingest.classify_dataset(record["staging_path"])
        print(f"   📊 Type: {classification['file_type']}")
        print(f"   🏷️  Tags: {classification['domain_tags']}")
        
        print("4. Extracting metadata...")
        raw_meta = ingest.extract_raw_metadata(record["staging_path"], record)
        
        print("5. Quality control...")
        qc_result = ingest.perform_qc(record["staging_path"], classification)
        status = "✅ PASSED" if qc_result['passed'] else "❌ FAILED"
        print(f"   {status}")
        if qc_result['flags']:
            print(f"   ⚠️  Flags: {', '.join(qc_result['flags'])}")
        
        print("6. Standardizing...")
        std_path, std_meta = ingest.standardize(record["staging_path"], classification)
        
        print("7. Enriching metadata...")
        enriched = ingest.enrich_metadata(raw_meta, classification)
        
        print("8. Creating analysis artifacts...")
        artifacts = ingest.transform_analysis_ready(std_path, classification)
        print(f"   📁 Created {len(artifacts.get('artifacts', []))} artifact(s)")
        
        print("9. Final validation...")
        ok, errs = ingest.validate_final_structured(artifacts)
        if not ok:
            print(f"   ❌ Final validation failed: {errs}")
            return False
        
        print("10. Storing dataset...")
        storage = ingest.store_dataset(record["staging_path"], std_path, artifacts, enriched)
        print(f"    📂 Raw: {storage['raw']}")
        print(f"    📂 Curated: {storage['curated']}")
        
        print("11. Indexing...")
        index = ingest.index_for_search(enriched)
        
        print("12. Triggering downstream...")
        triggers = ingest.trigger_downstream(classification, storage)
        if triggers.get('triggers'):
            print(f"    🔄 Triggers: {', '.join(triggers['triggers'])}")
        
        print("13. Generating reports...")
        report = ingest.generate_reports(qc_result, enriched, storage)
        print(f"    📋 Report: {report['report_path']}")
        
        print(f"\n🎉 Successfully processed: {file_name}")
        print(f"🔍 Dataset ID: {index['id'][:16]}...")
        return True
        
    except Exception as e:
        print(f"\n❌ Processing failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def upload_and_process_enhanced(file_path, metadata):
    """Enhanced upload and process using the complete 13-stage pipeline"""
    
    if not os.path.exists(file_path):
        print(f"❌ Error: File not found: {file_path}")
        return False
    
    file_name = os.path.basename(file_path)
    print(f"🌊 CMLRE Ocean Data Pipeline")
    print(f"📁 Processing: {file_name}")
    if metadata.get('title'):
        print(f"📝 Title: {metadata['title']}")
    if metadata.get('description'):
        print(f"📄 Description: {metadata['description']}")
    print("=" * 60)
    
    pipeline_results = {}
    
    try:
        # Stage 1: Accept Input
        print("1️⃣  Accepting input...")
        input_result = accept_input(file_path)
        pipeline_results['input_acceptance'] = input_result
        job_id = input_result['job_id']
        staged_path = input_result['staging_path']
        print(f"   ✅ Job ID: {job_id[:8]}...")
        print(f"   📁 Staged: {os.path.basename(staged_path)}")
        
        # Stage 2: Validate Format
        print("2️⃣  Validating format...")
        is_valid, validation_errors = validate_file_format(staged_path)
        pipeline_results['validation'] = {
            'is_valid': is_valid,
            'validation_errors': validation_errors
        }
        if not is_valid:
            print(f"   ❌ Validation failed: {validation_errors}")
            return False
        print(f"   ✅ Valid: {is_valid}")
        
        # Stage 3: Classify Dataset
        print("3️⃣  Classifying dataset...")
        classification = classify_dataset(staged_path)
        pipeline_results['classification'] = classification
        domain = classification.get('primary_domain', 'unknown')
        confidence = classification.get('confidence', 0)
        print(f"   ✅ Domain: {domain}")
        print(f"   📊 Confidence: {confidence:.3f}")
        
        # Override domain if specified
        if metadata.get('domain'):
            domain = metadata['domain']
            print(f"   🔧 Domain override: {domain}")
        
        # Stage 4: Extract Metadata
        print("4️⃣  Extracting metadata...")
        metadata_extractor = ComprehensiveMetadataExtractor()
        extracted_metadata = metadata_extractor.extract_raw_metadata(staged_path, domain)
        pipeline_results['metadata_extraction'] = extracted_metadata.to_dict()
        print(f"   ✅ Metadata extracted")
        
        # Stage 5: Quality Control
        print("5️⃣  Quality control...")
        qc = DomainSpecificQC()
        qc_result = qc.perform_qc(staged_path, domain)
        pipeline_results['quality_control'] = qc_result.to_dict()
        print(f"   ✅ QC Status: {qc_result.overall_status}")
        print(f"   📊 Error flags: {len(qc_result.error_flags)}")
        print(f"   ⚠️  Warning flags: {len(qc_result.warning_flags)}")
        
        # Stage 6: Standardization
        print("6️⃣  Standardizing data...")
        standardizer = DomainStandardizer()
        std_result = standardizer.standardize(staged_path, domain)
        pipeline_results['standardization'] = std_result.to_dict()
        curated_path = std_result.output_file
        print(f"   ✅ Standardization: {std_result.success}")
        print(f"   🔧 Transformations: {len(std_result.transformations)}")
        
        # Stage 7: Metadata Enrichment
        print("7️⃣  Enriching metadata...")
        enrichment_data = {
            'latitude': extracted_metadata.spatial_coverage.lat_min if extracted_metadata.spatial_coverage else None,
            'longitude': extracted_metadata.spatial_coverage.lon_min if extracted_metadata.spatial_coverage else None,
            'datetime_utc': extracted_metadata.temporal_coverage.start_time if extracted_metadata.temporal_coverage else None
        }
        enrichment_result = metadata_enricher.enrich_metadata(enrichment_data, domain)
        pipeline_results['enrichment'] = enrichment_result.to_dict()
        print(f"   ✅ Enrichment: {enrichment_result.success}")
        print(f"   🔧 Applied: {len(enrichment_result.enrichments_applied)} enrichments")
        
        # Stage 8: Analysis Transformation
        print("8️⃣  Transforming to analysis-ready...")
        transformer = AnalysisTransformationCoordinator()
        analysis_dir = os.path.join(os.path.dirname(curated_path), 'analysis')
        os.makedirs(analysis_dir, exist_ok=True)
        transform_result = transformer.transform_to_analysis_ready(curated_path, domain, analysis_dir)
        pipeline_results['transformation'] = transform_result.to_dict()
        print(f"   ✅ Transformation: {transform_result.success}")
        print(f"   📊 Products: {len(transform_result.output_files)}")
        
        # Stage 9: Final Validation
        print("9️⃣  Final validation...")
        # Create temporary metadata and QC files for validation
        temp_metadata = {
            'dataset_id': job_id,
            'domain': domain,
            'title': metadata.get('title', ''),
            'spatial_coverage': extracted_metadata.spatial_coverage.to_dict() if extracted_metadata.spatial_coverage else {},
            'temporal_coverage': extracted_metadata.temporal_coverage.to_dict() if extracted_metadata.temporal_coverage else {},
            'processing_stages': [
                {'stage': 'standardization', 'status': 'completed' if std_result.success else 'failed'}
            ]
        }
        
        temp_metadata_file = os.path.join(analysis_dir, 'temp_metadata.json')
        with open(temp_metadata_file, 'w') as f:
            json.dump(temp_metadata, f)
        
        temp_qc_file = os.path.join(analysis_dir, 'temp_qc.json')
        with open(temp_qc_file, 'w') as f:
            json.dump(qc_result.to_dict(), f)
        
        validator = FinalValidator()
        validation_result = validator.validate_for_publication(
            curated_path, temp_metadata_file, temp_qc_file, domain, job_id
        )
        pipeline_results['final_validation'] = validation_result.to_dict()
        print(f"   ✅ Validation: {validation_result.overall_status}")
        print(f"   🔍 Critical issues: {len(validation_result.critical_issues)}")
        
        # Stage 10: Data Storage
        print("🔟 Storing data...")
        storage_manager = DataStorageManager()
        storage_result = storage_manager.store_dataset(
            dataset_id=job_id,
            raw_file_path=file_path,
            curated_file_path=curated_path,
            analysis_artifacts=transform_result.output_files,
            metadata_json=temp_metadata,
            domain=domain
        )
        pipeline_results['storage'] = storage_result.to_dict()
        print(f"   ✅ Storage: {storage_result.success}")
        print(f"   📁 Registry updated: {storage_result.registry_updated}")
        
        # Stage 11: Trigger Workflows
        print("1️⃣1️⃣  Triggering workflows...")
        try:
            workflow_manager = WorkflowTriggerManager()
            workflow_result = workflow_manager.trigger_workflows(
                job_id, domain, storage_result.curated_bucket_uri or curated_path, temp_metadata
            )
            pipeline_results['workflow_triggers'] = workflow_result.to_dict()
            print(f"   ✅ Workflows: {workflow_result.successful_triggers}/{workflow_result.total_triggers}")
        except Exception as e:
            print(f"   ⚠️  Workflow triggers: {e}")
            pipeline_results['workflow_triggers'] = {'error': str(e)}
        
        # Stage 12: Generate Reports
        print("1️⃣2️⃣  Generating reports...")
        report_generator = ReportGenerator()
        report_result = report_generator.generate_report(
            job_id, pipeline_results, temp_metadata, send_email=False
        )
        print(f"   ✅ Reports: {len(report_result.get('report_files', {}))}")
        
        # Stage 13: Final Summary
        print("1️⃣3️⃣  Processing complete!")
        print(f"\n🎉 SUCCESS: Dataset processed successfully!")
        print(f"📊 Dataset ID: {job_id}")
        print(f"🏷️  Domain: {domain}")
        print(f"📁 Storage locations:")
        if storage_result.raw_bucket_uri:
            print(f"   • Raw: {storage_result.raw_bucket_uri}")
        if storage_result.curated_bucket_uri:
            print(f"   • Curated: {storage_result.curated_bucket_uri}")
        if storage_result.analysis_bucket_uri:
            print(f"   • Analysis: {storage_result.analysis_bucket_uri}")
        
        print(f"\n📋 Reports generated:")
        for report_type, report_path in report_result.get('report_files', {}).items():
            print(f"   • {report_type}: {report_path}")
        
        # Clean up temporary files
        try:
            os.unlink(temp_metadata_file)
            os.unlink(temp_qc_file)
        except:
            pass
        
        return True
        
    except Exception as e:
        print(f"\n❌ Processing failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def list_datasets():
    """List all processed datasets"""
    print("📚 Processed Datasets")
    print("=" * 50)
    
    catalog_path = "/data/curated/catalog.jsonl"
    if not os.path.exists(catalog_path):
        print("No datasets found.")
        return
    
    import json
    with open(catalog_path, 'r') as f:
        for line_num, line in enumerate(f, 1):
            try:
                entry = json.loads(line.strip())
                print(f"{line_num}. {entry['file_name']} (ID: {entry['id'][:16]}...)")
            except:
                continue

def show_outputs():
    """Show where outputs are stored"""
    print("📁 Data Storage Locations")
    print("=" * 40)
    print("Raw Data:      /data/raw/")
    print("Curated Data:  /data/curated/")
    print("Staging:       /tmp/etl_staging/")
    print("Reports:       /data/curated/*.qc.json")
    print("Search Index:  /data/curated/catalog.jsonl")
    print()
    
    # Show current contents
    for directory in ["/data/raw", "/data/curated"]:
        if os.path.exists(directory):
            files = os.listdir(directory)
            print(f"{directory}: {len(files)} files")
            for f in files[:5]:  # Show first 5 files
                print(f"  - {f}")
            if len(files) > 5:
                print(f"  ... and {len(files) - 5} more")
            print()

def main():
    parser = argparse.ArgumentParser(description="Ocean Data Pipeline - Dataset Upload Tool")
    
    # Support both old format (with command) and new format (direct file)
    parser.add_argument('file_or_command', nargs='?', 
                       help='File path to upload or command (upload/list/outputs)')
    parser.add_argument('--file', '-f', help='File path to upload (alternative)')
    parser.add_argument('--title', '-t', help='Dataset title')
    parser.add_argument('--description', '-d', default='', help='Dataset description')
    parser.add_argument('--domain', help='Data domain (oceanographic, taxonomy, edna, otolith)')
    parser.add_argument('--contact', '-c', help='Contact email')
    
    args = parser.parse_args()
    
    # Determine if first argument is a file or command
    if args.file_or_command:
        if args.file_or_command in ['upload', 'list', 'outputs']:
            # Old format: command first
            command = args.file_or_command
            file_path = args.file
        elif os.path.exists(args.file_or_command) or args.file_or_command.endswith(('.csv', '.fasta', '.jpg', '.png', '.nc')):
            # New format: file path first
            command = 'upload'
            file_path = args.file_or_command
        else:
            print(f"❌ Error: File not found or invalid command: {args.file_or_command}")
            sys.exit(1)
    else:
        # No arguments provided
        command = None
        file_path = args.file
    
    if command == 'upload' or (file_path and command != 'list' and command != 'outputs'):
        if not file_path:
            print("❌ Error: File path is required for upload")
            print("Usage: python upload_dataset.py your_data.csv --title 'My Dataset'")
            sys.exit(1)
        
        # Create metadata from arguments
        metadata = {
            'title': args.title or f"Dataset from {os.path.basename(file_path)}",
            'description': args.description,
            'domain': args.domain,
            'contact_email': args.contact
        }
        
        success = upload_and_process_enhanced(file_path, metadata)
        sys.exit(0 if success else 1)
    
    elif command == 'list':
        list_datasets()
    
    elif command == 'outputs':
        show_outputs()
    
    else:
        # Show help
        print("🌊 Ocean Data Pipeline - Upload Tool")
        print("=" * 40)
        print("Usage examples:")
        print("  python upload_dataset.py my_data.csv --title 'My Dataset' --domain oceanographic")
        print("  python upload_dataset.py upload -f my_data.csv --description 'Sample data'")
        print("  python upload_dataset.py list")
        print("  python upload_dataset.py outputs")
        print()
        show_outputs()

if __name__ == "__main__":
    if len(sys.argv) == 1:
        print("🌊 Ocean Data Pipeline - Upload Tool")
        print("=" * 40)
        print("Usage examples:")
        print("  python upload_dataset.py upload -f my_data.csv")
        print("  python upload_dataset.py upload -f image.jpg -d 'Otolith sample'")
        print("  python upload_dataset.py list")
        print("  python upload_dataset.py outputs")
        print()
        show_outputs()
    else:
        main()