#!/usr/bin/env python3
"""
Batch Processing Script for All Testing Data
Processes all files in test_data/, Testing Data/Datasets/, and all 37 otolith images
"""
import os
import sys
import json
import time
import requests
from pathlib import Path
from typing import List, Dict, Any

# Add packages to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'packages'))

def get_all_files_to_process() -> List[Dict[str, Any]]:
    """Get all files that need to be processed"""
    files_to_process = []
    
    # 1. Files from test_data folder
    test_data_dir = "test_data"
    if os.path.exists(test_data_dir):
        for filename in os.listdir(test_data_dir):
            file_path = os.path.join(test_data_dir, filename)
            if os.path.isfile(file_path):
                files_to_process.append({
                    'path': file_path,
                    'name': filename,
                    'category': 'test_data',
                    'domain': 'auto-detect'
                })
    
    # 2. Files from Testing Data/Datasets folder
    datasets_dir = "Testing Data/Datasets"
    if os.path.exists(datasets_dir):
        for filename in os.listdir(datasets_dir):
            file_path = os.path.join(datasets_dir, filename)
            if os.path.isfile(file_path):
                # Determine domain from filename
                domain = 'auto-detect'
                if 'taxonomy' in filename.lower() or 'fish' in filename.lower():
                    domain = 'taxonomy'
                elif 'otolith' in filename.lower():
                    domain = 'otolith'
                elif 'life_history' in filename.lower():
                    domain = 'biodiversity'
                
                files_to_process.append({
                    'path': file_path,
                    'name': filename,
                    'category': 'datasets',
                    'domain': domain
                })
    
    # 3. All 37 otolith images
    otolith_dir = "Testing Data/Otolith_Images"
    if os.path.exists(otolith_dir):
        for filename in os.listdir(otolith_dir):
            if filename.lower().endswith(('.jpg', '.jpeg', '.png', '.tiff')):
                file_path = os.path.join(otolith_dir, filename)
                files_to_process.append({
                    'path': file_path,
                    'name': filename,
                    'category': 'otolith_images',
                    'domain': 'otolith'
                })
    
    return files_to_process

def process_file_via_api(file_path: str, metadata: Dict[str, Any]) -> Dict[str, Any]:
    """Process a single file through the pipeline API"""
    api_url = "http://localhost:5001/api/upload"
    
    try:
        # Prepare file and metadata
        with open(file_path, 'rb') as f:
            files = {'file': (os.path.basename(file_path), f, 'application/octet-stream')}
            
            # Prepare form data
            form_data = {
                'title': metadata.get('title', ''),
                'description': metadata.get('description', ''),
                'domain': metadata.get('domain', ''),
                'contact_email': metadata.get('contact_email', 'test@cmlre.org'),
                'species': metadata.get('species', ''),
                'location': metadata.get('location', 'Indian Ocean'),
                'collection_date': metadata.get('collection_date', '2024-01-01')
            }
            
            print(f"📤 Uploading: {os.path.basename(file_path)}")
            
            # Make API request
            response = requests.post(
                api_url,
                files=files,
                data=form_data,
                timeout=300  # 5 minute timeout for large files
            )
            
            if response.status_code == 200:
                result = response.json()
                print(f"✅ Success: {result.get('dataset_id', 'Unknown ID')}")
                return result
            else:
                print(f"❌ Failed: HTTP {response.status_code}")
                print(f"   Error: {response.text[:200]}")
                return {'success': False, 'error': response.text}
    
    except Exception as e:
        print(f"❌ Exception: {str(e)}")
        return {'success': False, 'error': str(e)}

def create_metadata_for_file(file_info: Dict[str, Any]) -> Dict[str, Any]:
    """Create appropriate metadata for each file"""
    filename = file_info['name']
    category = file_info['category']
    domain = file_info['domain']
    
    # Base metadata
    metadata = {
        'contact_email': 'cmlre@test.org',
        'location': 'Indian Ocean',
        'collection_date': '2024-01-01'
    }
    
    # Category-specific metadata
    if category == 'test_data':
        if 'oceanographic' in filename:
            metadata.update({
                'title': f'Test Oceanographic Dataset - {filename}',
                'description': 'Test oceanographic data for pipeline validation',
                'domain': 'oceanographic',
                'species': '',
            })
        elif 'taxonomy' in filename:
            metadata.update({
                'title': f'Test Taxonomy Dataset - {filename}',
                'description': 'Test taxonomy data for pipeline validation',
                'domain': 'taxonomy',
                'species': 'Various marine species',
            })
        elif 'edna' in filename:
            metadata.update({
                'title': f'Test eDNA Dataset - {filename}',
                'description': 'Test eDNA sequence data for pipeline validation',
                'domain': 'edna',
                'species': 'Marine organisms',
            })
    
    elif category == 'datasets':
        if 'fish_taxonomy' in filename.lower():
            metadata.update({
                'title': 'Fish Taxonomy Dataset - 300 Entries',
                'description': 'Comprehensive fish taxonomy dataset with 300 species entries',
                'domain': 'taxonomy',
                'species': 'Various fish species',
            })
        elif 'otolith' in filename.lower():
            metadata.update({
                'title': 'IndOBIS Otolith Full Details Dataset',
                'description': 'Complete otolith morphometric dataset from IndOBIS',
                'domain': 'otolith',
                'species': 'Various fish species',
            })
        elif 'life_history' in filename.lower():
            metadata.update({
                'title': 'Life History Traits Dataset',
                'description': 'Marine species life history characteristics',
                'domain': 'biodiversity',
                'species': 'Marine organisms',
            })
    
    elif category == 'otolith_images':
        image_number = filename.replace('.jpg', '').replace('.jpeg', '').replace('.png', '')
        metadata.update({
            'title': f'Otolith Image Sample {image_number}',
            'description': f'Otolith morphometric image for analysis - Sample {image_number}',
            'domain': 'otolith',
            'species': 'Fish otolith specimen',
        })
    
    return metadata

def main():
    """Main batch processing function"""
    print("🌊 CMLRE Pipeline - Batch Processing All Testing Data")
    print("=" * 60)
    
    # Get all files to process
    files_to_process = get_all_files_to_process()
    
    print(f"📁 Found {len(files_to_process)} files to process:")
    
    # Group by category
    categories = {}
    for file_info in files_to_process:
        category = file_info['category']
        if category not in categories:
            categories[category] = []
        categories[category].append(file_info)
    
    for category, files in categories.items():
        print(f"  • {category}: {len(files)} files")
    
    print("\n🚀 Starting batch processing...")
    
    # Process each file
    results = []
    successful = 0
    failed = 0
    
    for i, file_info in enumerate(files_to_process, 1):
        print(f"\n[{i}/{len(files_to_process)}] Processing: {file_info['name']}")
        print(f"   Category: {file_info['category']}")
        print(f"   Domain: {file_info['domain']}")
        
        # Create metadata
        metadata = create_metadata_for_file(file_info)
        
        # Process file
        result = process_file_via_api(file_info['path'], metadata)
        
        # Track results
        result['file_info'] = file_info
        results.append(result)
        
        if result.get('success', False):
            successful += 1
            
            # Show key information
            if 'dataset_id' in result:
                print(f"   Dataset ID: {result['dataset_id']}")
            if 'dataset_registration' in result:
                reg_info = result['dataset_registration']
                print(f"   Registration: {reg_info.get('status', 'unknown')}")
                if reg_info.get('urls_generated', 0) > 0:
                    print(f"   URLs Generated: {reg_info['urls_generated']}")
        else:
            failed += 1
        
        # Small delay between requests
        time.sleep(1)
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 BATCH PROCESSING SUMMARY")
    print("=" * 60)
    print(f"Total Files: {len(files_to_process)}")
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")
    print(f"Success Rate: {(successful/len(files_to_process)*100):.1f}%")
    
    # Category breakdown
    print("\n📋 Results by Category:")
    for category, files in categories.items():
        category_results = [r for r in results if r['file_info']['category'] == category]
        category_success = sum(1 for r in category_results if r.get('success', False))
        print(f"  • {category}: {category_success}/{len(files)} successful")
    
    # Save detailed results
    results_file = f"batch_processing_results_{int(time.time())}.json"
    try:
        with open(results_file, 'w') as f:
            json.dump({
                'timestamp': time.time(),
                'summary': {
                    'total_files': len(files_to_process),
                    'successful': successful,
                    'failed': failed,
                    'success_rate': successful/len(files_to_process)*100
                },
                'results': results
            }, f, indent=2)
        print(f"\n💾 Detailed results saved: {results_file}")
    except Exception as e:
        print(f"⚠️  Could not save results file: {e}")
    
    # Show failed files if any
    if failed > 0:
        print(f"\n❌ Failed Files ({failed}):")
        for result in results:
            if not result.get('success', False):
                file_info = result['file_info']
                error = result.get('error', 'Unknown error')
                print(f"  • {file_info['name']}: {error[:100]}")
    
    # Show registration summary
    registered_count = 0
    registration_failures = 0
    total_urls = 0
    
    for result in results:
        if result.get('success', False) and 'dataset_registration' in result:
            reg_info = result['dataset_registration']
            if reg_info.get('status') == 'completed':
                registered_count += 1
                total_urls += reg_info.get('urls_generated', 0)
            elif reg_info.get('status') == 'failed':
                registration_failures += 1
    
    if registered_count > 0:
        print(f"\n🔗 Dataset Registration Summary:")
        print(f"  • Successfully Registered: {registered_count}")
        print(f"  • Registration Failures: {registration_failures}")
        print(f"  • Total URLs Generated: {total_urls}")
        print(f"  • Average URLs per Dataset: {total_urls/registered_count:.1f}")
    
    print(f"\n🎉 Batch processing completed!")
    
    return successful == len(files_to_process)

if __name__ == "__main__":
    print("Starting batch processing of all testing data...")
    print("This will process:")
    print("  • 5 files from test_data/")
    print("  • 3 datasets from Testing Data/Datasets/")
    print("  • 37 otolith images from Testing Data/Otolith_Images/")
    print("  • Total: 45 files")
    print()
    
    # Check if API is running
    try:
        response = requests.get("http://localhost:5001/api/health", timeout=5)
        if response.status_code == 200:
            print("✅ Pipeline API is running")
        else:
            print("⚠️  Pipeline API returned unexpected status")
    except:
        print("❌ Pipeline API is not running!")
        print("Please start the pipeline API first:")
        print("  python cmlre_pipeline_api.py")
        sys.exit(1)
    
    input("\nPress Enter to start batch processing...")
    
    success = main()
    sys.exit(0 if success else 1)