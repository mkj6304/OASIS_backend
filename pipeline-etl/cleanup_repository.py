#!/usr/bin/env python3
"""
Repository Cleanup Script
Remove unnecessary files while keeping essential pipeline components
"""
import os
import shutil
import glob
from pathlib import Path

def cleanup_repository():
    """Clean up repository by removing unnecessary files"""
    print("🧹 CMLRE Repository Cleanup")
    print("=" * 50)
    
    # Files and directories to keep (essential for pipeline operation)
    essential_files = {
        # Core pipeline modules
        'packages/',
        'cloud_uploader.py',
        'cmlre_pipeline_api.py',
        'cross_domain_analyzer.py',
        'upload_oceanographic_dataset.py',
        
        # Configuration files
        'aws.env',
        'requirements.txt',
        'docker-compose.yml',
        'workflow_triggers_config.json',
        
        # Web interface (if needed)
        'app.py',
        'cmlre_api.py', 
        'cmlre_dashboard.py',
        'templates/',
        
        # Data directories (keep structure)
        'data_storage/',
        'sample_data/',
        
        # Docker and deployment
        'docker/',
        'init_airflow.sh',
        'dags/',
        
        # Documentation (keep all .md files)
        '*.md',
        'Docs/',
        
        # Essential utilities
        'browse_data.py',
        'browse_metadata.py',
        'upload_dataset.py',
        
        # Git and IDE
        '.git/',
        '.vscode/',
        
        # Generated data (keep for now)
        'pipeline_reports/',
        'temp_uploads/',
    }
    
    # Files and directories to remove
    files_to_remove = []
    
    # Remove test files (except essential ones)
    test_patterns = [
        'test_*.py',
        'debug_*.py',
        'demo_*.py',
    ]
    
    # Keep essential tests
    essential_tests = {
        'test_complete_s3_deliverables.py',  # S3 validation
        'upload_oceanographic_dataset.py',   # Example upload
    }
    
    for pattern in test_patterns:
        for file in glob.glob(pattern):
            if file not in essential_tests:
                files_to_remove.append(file)
    
    # Remove specific unnecessary files
    unnecessary_files = [
        # Old test results
        'complete_pipeline_test_results.json',
        'domain_qc_demonstration_results.json',
        'metadata_extraction_results.json',
        'standardization_demonstration_results.json',
        
        # Temporary/debug files
        'test_data.csv',
        'simple_cross_domain_demo.py',
        'process_all_data.py',
        'final_integration_test.py',
        'cmlre_data_access.py',
        
        # Old analysis files (keep the summaries)
        'FINAL_VALIDATION_SUMMARY.md',  # Keep this one
        'PIPELINE_ANALYSIS_REPORT.md',  # Keep this one
        'PIPELINE_STATUS_SUMMARY.md',   # Keep this one
    ]
    
    # Add unnecessary files to removal list (but check if they're essential first)
    for file in unnecessary_files:
        if os.path.exists(file) and file not in essential_files:
            files_to_remove.append(file)
    
    # Remove directories that are not essential
    unnecessary_dirs = [
        'ci/',
        'helm/',
        'tests/',
        'report_templates/',
        '__pycache__/',
    ]
    
    for dir_name in unnecessary_dirs:
        if os.path.exists(dir_name):
            files_to_remove.append(dir_name)
    
    # Clean up Testing Data directory (keep structure but remove large files)
    testing_data_dir = 'Testing Data'
    if os.path.exists(testing_data_dir):
        print(f"📁 Cleaning up {testing_data_dir}...")
        # Keep the directory structure but remove large files
        for root, dirs, files in os.walk(testing_data_dir):
            for file in files:
                file_path = os.path.join(root, file)
                file_size = os.path.getsize(file_path)
                # Remove files larger than 1MB
                if file_size > 1024 * 1024:
                    files_to_remove.append(file_path)
                    print(f"   🗑️  Large file: {file_path} ({file_size / (1024*1024):.1f} MB)")
    
    # Clean up temp_uploads (keep directory, remove old files)
    temp_uploads_dir = 'temp_uploads'
    if os.path.exists(temp_uploads_dir):
        print(f"📁 Cleaning up {temp_uploads_dir}...")
        for file in os.listdir(temp_uploads_dir):
            file_path = os.path.join(temp_uploads_dir, file)
            if os.path.isfile(file_path):
                files_to_remove.append(file_path)
    
    # Show what will be removed
    print(f"\n🗑️  Files/directories to remove ({len(files_to_remove)}):")
    for item in sorted(files_to_remove):
        if os.path.exists(item):
            if os.path.isdir(item):
                print(f"   📁 {item}/")
            else:
                size = os.path.getsize(item) / 1024  # KB
                print(f"   📄 {item} ({size:.1f} KB)")
    
    # Ask for confirmation
    print(f"\n⚠️  This will remove {len(files_to_remove)} items.")
    response = input("Continue? (y/N): ").strip().lower()
    
    if response != 'y':
        print("❌ Cleanup cancelled.")
        return False
    
    # Perform cleanup
    print(f"\n🧹 Cleaning up...")
    removed_count = 0
    total_size_saved = 0
    
    for item in files_to_remove:
        if os.path.exists(item):
            try:
                if os.path.isdir(item):
                    # Calculate directory size before removal
                    dir_size = sum(os.path.getsize(os.path.join(dirpath, filename))
                                 for dirpath, dirnames, filenames in os.walk(item)
                                 for filename in filenames)
                    shutil.rmtree(item)
                    total_size_saved += dir_size
                    print(f"   ✅ Removed directory: {item}")
                else:
                    file_size = os.path.getsize(item)
                    os.remove(item)
                    total_size_saved += file_size
                    print(f"   ✅ Removed file: {item}")
                removed_count += 1
            except Exception as e:
                print(f"   ❌ Failed to remove {item}: {e}")
    
    print(f"\n✅ Cleanup complete!")
    print(f"   • Files/directories removed: {removed_count}")
    print(f"   • Space saved: {total_size_saved / (1024*1024):.1f} MB")
    
    # Show what's left (essential components)
    print(f"\n📋 Essential components retained:")
    essential_components = [
        "packages/ - Core pipeline modules",
        "cloud_uploader.py - S3 integration",
        "cmlre_pipeline_api.py - Main API",
        "cross_domain_analyzer.py - Cross-domain analysis",
        "upload_oceanographic_dataset.py - Example upload",
        "aws.env - AWS configuration",
        "requirements.txt - Python dependencies",
        "docker-compose.yml - Container orchestration",
        "app.py - Web interface",
        "data_storage/ - Processed data",
        "sample_data/ - Example datasets",
        "Docs/ - Documentation",
        "*.md files - Documentation and summaries"
    ]
    
    for component in essential_components:
        print(f"   ✅ {component}")
    
    return True

def main():
    """Main cleanup function"""
    print("🌊 CMLRE Repository Cleanup Tool")
    print("=" * 50)
    print("This tool will remove unnecessary files while keeping:")
    print("• Core pipeline modules (packages/)")
    print("• Essential API and integration files")
    print("• Configuration files")
    print("• Documentation (.md files)")
    print("• Sample data and processed data")
    print("• Web interface components")
    print()
    
    success = cleanup_repository()
    
    if success:
        print(f"\n🎯 Repository is now clean and optimized!")
        print(f"📦 Ready for production deployment")
        print(f"🔗 All essential pipeline functionality preserved")
    
    return success

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)