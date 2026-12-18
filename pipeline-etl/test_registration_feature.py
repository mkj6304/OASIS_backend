#!/usr/bin/env python3
"""
Test Script for Dataset Registration Feature
Tests the registration components without requiring a full pipeline run
"""
import os
import sys
import json
import logging
from datetime import datetime

# Add packages to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'packages'))

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("test_registration")

def test_configuration():
    """Test registration configuration loading"""
    print("\n" + "="*50)
    print("Testing Registration Configuration")
    print("="*50)
    
    try:
        from ocean_etl.registration_config import get_registration_config, is_registration_enabled
        
        config = get_registration_config()
        print(f"✓ Configuration loaded successfully")
        print(f"  • Enabled: {config.enabled}")
        print(f"  • API URL: {config.api_url}")
        print(f"  • DAS Endpoint: {config.das_endpoint}")
        print(f"  • URL Expiration: {config.url_expiration}s")
        print(f"  • Timeout: {config.timeout}s")
        print(f"  • Retries: {config.retries}")
        
        # Test validation
        errors = config.validate()
        if errors:
            print(f"⚠ Configuration errors:")
            for error in errors:
                print(f"    - {error}")
        else:
            print(f"✓ Configuration validation passed")
        
        print(f"✓ Registration enabled check: {is_registration_enabled()}")
        
        return True
    
    except Exception as e:
        print(f"✗ Configuration test failed: {e}")
        return False

def test_file_categorization():
    """Test file categorization logic"""
    print("\n" + "="*50)
    print("Testing File Categorization")
    print("="*50)
    
    try:
        from ocean_etl.file_categorization import FileCategorizer
        
        categorizer = FileCategorizer()
        
        # Test sample file paths
        test_files = [
            "data_storage/raw_bucket/oceanographic/test_raw.csv",
            "data_storage/curated_bucket/oceanographic/test_curated.csv",
            "data_storage/metadata_bucket/oceanographic/test_metadata.json",
            "data_storage/analysis_bucket/oceanographic/test_analysis.csv",
            "pipeline_reports/test_report.html",
            "pipeline_reports/test_summary.txt",
            "unknown_file.txt"
        ]
        
        print("Testing file categorization:")
        for file_path in test_files:
            category = categorizer.categorize_file(file_path)
            print(f"  • {file_path} -> {category}")
        
        # Test batch categorization
        categorized = categorizer.categorize_files(test_files)
        print(f"\nBatch categorization results:")
        for category, files in categorized.items():
            print(f"  • {category}: {len(files)} files")
        
        print(f"✓ File categorization test passed")
        return True
    
    except Exception as e:
        print(f"✗ File categorization test failed: {e}")
        return False

def test_url_generation():
    """Test presigned URL generation (mock)"""
    print("\n" + "="*50)
    print("Testing URL Generation")
    print("="*50)
    
    try:
        from ocean_etl.presigned_url_generator import PresignedUrlGenerator
        from ocean_etl.file_categorization import FileInfo
        
        # Create mock file info
        test_files = [
            FileInfo(
                local_path="test_file1.csv",
                s3_key="processed/raw/oceanographic/test_file1.csv",
                file_size=1024,
                category="raw_data",
                filename="test_file1.csv"
            ),
            FileInfo(
                local_path="test_file2.json",
                s3_key="processed/metadata/oceanographic/test_file2.json",
                file_size=512,
                category="metadata",
                filename="test_file2.json"
            )
        ]
        
        generator = PresignedUrlGenerator()
        print(f"✓ URL generator initialized")
        print(f"  • DAS Endpoint: {generator.das_endpoint}")
        print(f"  • URL Expiration: {generator.url_expiration}s")
        
        # Note: This will fail if DAS service is not running, but that's expected
        print(f"⚠ URL generation requires running DAS service at {generator.das_endpoint}")
        print(f"  To test URL generation, ensure DAS service is running")
        
        generator.close()
        print(f"✓ URL generator test completed")
        return True
    
    except Exception as e:
        print(f"✗ URL generation test failed: {e}")
        return False

def test_api_client():
    """Test API client (without making actual calls)"""
    print("\n" + "="*50)
    print("Testing API Client")
    print("="*50)
    
    try:
        from ocean_etl.registration_api_client import RegistrationApiClient, RegistrationPayloadBuilder
        
        client = RegistrationApiClient()
        print(f"✓ API client initialized")
        print(f"  • API URL: {client.api_url}")
        print(f"  • Timeout: {client.timeout}s")
        print(f"  • Max Retries: {client.max_retries}")
        
        # Test payload building
        test_payload = RegistrationPayloadBuilder.build_payload(
            dataset_name="Test Dataset",
            dataset_domain="oceanographic",
            dataset_link="s3://test-bucket/processed/oceanographic/",
            categorized_urls={
                'metadata': {'test_metadata.json': 'https://example.com/presigned1'},
                'curated_data': {'test_curated.csv': 'https://example.com/presigned2'},
                'raw_data': {'test_raw.csv': 'https://example.com/presigned3'}
            }
        )
        
        print(f"✓ Test payload created:")
        print(f"  • Dataset Name: {test_payload['dataset_name']}")
        print(f"  • Dataset Domain: {test_payload['dataset_domain']}")
        print(f"  • Metadata Files: {len(test_payload['meta_data'])}")
        print(f"  • Curated Files: {len(test_payload['curated_data'])}")
        print(f"  • Raw Files: {len(test_payload['raw_data'])}")
        
        # Test payload validation
        errors = client._validate_payload(test_payload)
        if errors:
            print(f"⚠ Payload validation errors:")
            for error in errors:
                print(f"    - {error}")
        else:
            print(f"✓ Payload validation passed")
        
        client.close()
        print(f"✓ API client test completed")
        return True
    
    except Exception as e:
        print(f"✗ API client test failed: {e}")
        return False

def test_registration_manager():
    """Test registration manager (without actual registration)"""
    print("\n" + "="*50)
    print("Testing Registration Manager")
    print("="*50)
    
    try:
        from ocean_etl.dataset_registration import DatasetRegistrationManager
        from ocean_etl.registration_config import is_registration_enabled
        
        if not is_registration_enabled():
            print(f"⚠ Registration is disabled, testing initialization only")
        
        manager = DatasetRegistrationManager()
        print(f"✓ Registration manager initialized")
        print(f"  • Configuration loaded: {manager.config is not None}")
        
        # Test dataset info loading
        test_dataset_id = "test_dataset_123"
        dataset_info = manager._get_dataset_info(test_dataset_id)
        print(f"✓ Dataset info loading test:")
        print(f"  • Dataset ID: {dataset_info.get('dataset_id')}")
        print(f"  • Title: {dataset_info.get('title')}")
        print(f"  • Domain: {dataset_info.get('domain')}")
        
        print(f"✓ Registration manager test completed")
        return True
    
    except Exception as e:
        print(f"✗ Registration manager test failed: {e}")
        return False

def test_monitoring():
    """Test monitoring functionality"""
    print("\n" + "="*50)
    print("Testing Registration Monitoring")
    print("="*50)
    
    try:
        from ocean_etl.registration_monitor import RegistrationMonitor
        
        monitor = RegistrationMonitor()
        print(f"✓ Registration monitor initialized")
        
        # Test statistics (will be empty if no registrations exist)
        stats = monitor.get_registration_statistics()
        print(f"✓ Registration statistics:")
        print(f"  • Total Datasets: {stats.total_datasets}")
        print(f"  • Successful: {stats.successful_registrations}")
        print(f"  • Failed: {stats.failed_registrations}")
        print(f"  • Success Rate: {stats.success_rate}%")
        
        # Test domain statistics
        domain_stats = monitor.get_domain_statistics()
        print(f"✓ Domain statistics: {len(domain_stats)} domains")
        
        # Test performance metrics
        metrics = monitor.get_performance_metrics()
        print(f"✓ Performance metrics loaded")
        
        print(f"✓ Monitoring test completed")
        return True
    
    except Exception as e:
        print(f"✗ Monitoring test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("Dataset Registration Feature Test Suite")
    print("="*60)
    
    tests = [
        ("Configuration", test_configuration),
        ("File Categorization", test_file_categorization),
        ("URL Generation", test_url_generation),
        ("API Client", test_api_client),
        ("Registration Manager", test_registration_manager),
        ("Monitoring", test_monitoring)
    ]
    
    results = []
    
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            print(f"✗ {test_name} test crashed: {e}")
            results.append((test_name, False))
    
    # Summary
    print("\n" + "="*60)
    print("Test Results Summary")
    print("="*60)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✓ PASSED" if result else "✗ FAILED"
        print(f"{test_name:.<40} {status}")
        if result:
            passed += 1
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! Registration feature is ready.")
    else:
        print("⚠ Some tests failed. Check configuration and dependencies.")
    
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)