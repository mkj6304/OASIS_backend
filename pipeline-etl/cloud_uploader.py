"""
S3 uploader that runs AFTER the pipeline completes.
Loads credentials + settings from .env (never hardcoded).
Uploads all files from LOCAL_PROCESSED_FOLDER to:
s3://spaark-databucket/processed/
"""
import os
import time
import uuid
import logging
from typing import List, Dict, Any

# Load environment variables from .env
from dotenv import load_dotenv
load_dotenv("aws.env")

import boto3
from botocore.exceptions import ClientError, BotoCoreError
from boto3.s3.transfer import TransferConfig

# =============================
#   LOAD CONFIG FROM .env
# =============================
S3_BUCKET = os.getenv("S3_BUCKET")
S3_PREFIX = os.getenv("S3_PREFIX", "processed/")
LOCAL_PROCESSED_FOLDER = os.getenv("LOCAL_PROCESSED_FOLDER", "data_storage")
DELETE_AFTER_UPLOAD = os.getenv("DELETE_AFTER_UPLOAD", "False") == "True"
AWS_REGION = os.getenv("AWS_DEFAULT_REGION", "ap-south-1")

# =============================
#   MULTIPART UPLOAD CONFIG
# =============================
MB = 1024 * 1024
transfer_config = TransferConfig(
    multipart_threshold=8 * MB,     # files > 8MB use multipart upload
    multipart_chunksize=8 * MB,     # chunk size for multipart
    max_concurrency=4,              # upload threads
    use_threads=True
)

# =============================
#   LOGGING SETUP
# =============================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)
logger = logging.getLogger("cmlre-s3-uploader")

# =============================
#   S3 CLIENT
# =============================
def create_s3_client():
    """Creates boto3 S3 client.
    Credentials are NOT hardcoded — loaded from .env automatically."""
    return boto3.client("s3", region_name=AWS_REGION)

# =============================
#   KEY GENERATOR
# =============================
def generate_s3_key(local_file: str, dataset_id: str = None, file_type: str = None, original_filename: str = None) -> str:
    """Generates organized S3 key structure for CMLRE data:
    processed/{file_type}/{domain}/{filename}
    """
    base = os.path.basename(local_file)
    
    # Extract domain and file type from path if not provided
    path_parts = local_file.replace("\\", "/").split("/")
    
    # Find domain from path
    domain = "unknown"
    for i, part in enumerate(path_parts):
        if part in ['oceanographic', 'taxonomy', 'edna', 'otolith', 'biodiversity']:
            domain = part
            break
    
    # Determine file type from path
    if not file_type:
        if 'raw_bucket' in local_file:
            file_type = 'raw'
        elif 'curated_bucket' in local_file:
            file_type = 'curated'
        elif 'metadata_bucket' in local_file:
            file_type = 'metadata'
        elif 'analysis_bucket' in local_file:
            file_type = 'analysis'
        else:
            file_type = 'unknown'
    
    # Get original filename from registry if available
    if not original_filename and dataset_id:
        original_filename = get_original_filename(dataset_id)
    
    # Create S3 key with correct structure: processed/{file_type}/{domain}/{filename}
    if original_filename:
        # Remove extension from original filename
        name_without_ext = os.path.splitext(original_filename)[0]
        file_ext = os.path.splitext(base)[1]
        
        # For analysis files, preserve the original analysis filename and create subdirectory
        if file_type == "analysis":
            # Keep the original analysis file name
            analysis_filename = os.path.splitext(base)[0]  # e.g., "daily_means", "depth_profiles"
            s3_filename = f"{analysis_filename}{file_ext}"
            s3_key = f"{S3_PREFIX}{file_type}/{domain}/{name_without_ext}/{s3_filename}"
        else:
            # Create descriptive filename for other file types
            if file_type == "curated":
                s3_filename = f"{name_without_ext}_curated{file_ext}"
            elif file_type == "raw":
                s3_filename = f"{name_without_ext}_raw{file_ext}"
            elif file_type == "metadata":
                s3_filename = f"{name_without_ext}_metadata.json"
            else:
                s3_filename = f"{name_without_ext}_{file_type}{file_ext}"
            
            s3_key = f"{S3_PREFIX}{file_type}/{domain}/{s3_filename}"
    else:
        # Fallback to dataset_id if no original filename
        if file_type == "analysis":
            s3_key = f"{S3_PREFIX}{file_type}/{domain}/{dataset_id}/{base}"
        else:
            s3_key = f"{S3_PREFIX}{file_type}/{domain}/{dataset_id}_{file_type}_{base}"
    
    return s3_key

def get_original_filename(dataset_id: str) -> str:
    """Get original filename from dataset registry"""
    registry_path = "data_storage/dataset_registry.json"
    
    if os.path.exists(registry_path):
        try:
            import json
            with open(registry_path, 'r') as f:
                registry = json.load(f)
            
            dataset_info = registry.get('datasets', {}).get(dataset_id, {})
            title = dataset_info.get('title', '')
            
            # Convert title to safe filename
            if title and title != 'My Dataset':
                safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_')).rstrip()
                safe_title = safe_title.replace(' ', '_')
                return safe_title
            
        except Exception as e:
            logger.warning(f"Could not get original filename for {dataset_id}: {e}")
    
    return None

# =============================
#   UPLOAD SINGLE FILE
# =============================
def upload_single_file(local_path: str, s3_client, dataset_id: str = None, original_filename: str = None) -> dict:
    """Upload single file to S3 with organized structure"""
    if not os.path.isfile(local_path):
        return {"local_path": local_path, "status": "missing"}
    
    s3_key = generate_s3_key(local_path, dataset_id, original_filename=original_filename)
    
    try:
        logger.info("Uploading %s -> s3://%s/%s", local_path, S3_BUCKET, s3_key)
        
        s3_client.upload_file(
            Filename=local_path,
            Bucket=S3_BUCKET,
            Key=s3_key,
            Config=transfer_config
        )
        
        logger.info("Uploaded successfully: s3://%s/%s", S3_BUCKET, s3_key)
        
        return {
            "local_path": local_path,
            "s3_key": s3_key,
            "s3_url": f"s3://{S3_BUCKET}/{s3_key}",
            "status": "ok",
            "file_size": os.path.getsize(local_path)
        }
        
    except (BotoCoreError, ClientError) as e:
        logger.error("Upload failed for %s: %s", local_path, e)
        return {"local_path": local_path, "status": "error", "error": str(e)}

# =============================
#   UPLOAD DATASET FILES
# =============================
def upload_dataset_files(dataset_id: str) -> Dict[str, Any]:
    """Upload all files for a specific dataset"""
    results = {
        "dataset_id": dataset_id,
        "files": [],
        "summary": {"ok": 0, "error": 0, "missing": 0}
    }
    
    s3_client = create_s3_client()
    
    # Define file types and their locations
    file_locations = {
        "raw": f"data_storage/raw_bucket",
        "curated": f"data_storage/curated_bucket", 
        "metadata": f"data_storage/metadata_bucket",
        "analysis": f"data_storage/analysis_bucket",
        "reports": f"pipeline_reports"  # Reports are stored in pipeline_reports directory
    }
    
    # Find domain and original filename for this dataset
    registry_path = "data_storage/dataset_registry.json"
    domain = "unknown"
    original_filename = None
    
    if os.path.exists(registry_path):
        try:
            import json
            with open(registry_path, 'r') as f:
                registry = json.load(f)
            
            dataset_info = registry.get('datasets', {}).get(dataset_id, {})
            domain = dataset_info.get('domain', 'unknown')
            
            # Get original filename from title
            title = dataset_info.get('title', '')
            if title and title != 'My Dataset':
                # Convert title to safe filename
                safe_title = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_')).rstrip()
                original_filename = safe_title.replace(' ', '_')
                
        except Exception as e:
            logger.warning(f"Could not get dataset info for {dataset_id}: {e}")
    
    # Upload files for each type
    for file_type, base_path in file_locations.items():
        domain_path = os.path.join(base_path, domain)
        
        if not os.path.exists(domain_path):
            logger.warning(f"Domain path does not exist: {domain_path}")
            continue
        
        logger.info(f"Processing {file_type} files in {domain_path}")
        
        # Look for files with this dataset_id OR original filename
        for filename in os.listdir(domain_path):
            should_upload = False
            local_path = os.path.join(domain_path, filename)
            
            # Check if file belongs to this dataset
            if dataset_id in filename:
                should_upload = True
                logger.info(f"Found dataset file by ID: {filename}")
            elif original_filename and original_filename in filename:
                should_upload = True
                logger.info(f"Found dataset file by title: {filename}")
            
            # Special handling for analysis files (directories)
            if file_type == "analysis" and os.path.isdir(local_path):
                # Check if directory belongs to this dataset
                if dataset_id in filename or (original_filename and original_filename in filename):
                    logger.info(f"Processing analysis directory: {filename}")
                    # Upload all files in analysis subdirectory
                    try:
                        for analysis_file in os.listdir(local_path):
                            analysis_file_path = os.path.join(local_path, analysis_file)
                            if os.path.isfile(analysis_file_path):
                                logger.info(f"Uploading analysis file: {analysis_file}")
                                result = upload_single_file(analysis_file_path, s3_client, dataset_id, original_filename)
                                results["files"].append(result)
                                results["summary"][result["status"]] += 1
                    except Exception as e:
                        logger.error(f"Error processing analysis directory {filename}: {e}")
                continue
            
            # Upload regular files
            if should_upload and os.path.isfile(local_path):
                logger.info(f"Uploading {file_type} file: {filename}")
                result = upload_single_file(local_path, s3_client, dataset_id, original_filename)
                results["files"].append(result)
                results["summary"][result["status"]] += 1
                
                # Delete local file if configured
                if result.get("status") == "ok" and DELETE_AFTER_UPLOAD:
                    try:
                        os.remove(local_path)
                        logger.info("Deleted local file: %s", local_path)
                    except Exception as e:
                        logger.error("Could not delete %s: %s", local_path, e)
    
    return results

# =============================
#   UPLOAD ALL PROCESSED DATA
# =============================
def upload_all_processed_data() -> List[Dict[str, Any]]:
    """Upload all processed datasets to S3"""
    logger.info("Starting upload of all processed CMLRE data...")
    
    # Load dataset registry to get all dataset IDs
    registry_path = "data_storage/dataset_registry.json"
    dataset_ids = []
    
    if os.path.exists(registry_path):
        try:
            import json
            with open(registry_path, 'r') as f:
                registry = json.load(f)
            
            dataset_ids = list(registry.get('datasets', {}).keys())
            logger.info("Found %d datasets in registry", len(dataset_ids))
        except Exception as e:
            logger.error("Could not load dataset registry: %s", e)
            return []
    
    # Upload each dataset
    all_results = []
    
    for dataset_id in dataset_ids:
        logger.info("Uploading dataset: %s", dataset_id)
        result = upload_dataset_files(dataset_id)
        all_results.append(result)
    
    # Upload registry file itself
    if os.path.exists(registry_path):
        s3_client = create_s3_client()
        registry_result = upload_single_file(registry_path, s3_client)
        logger.info("Registry upload: %s", registry_result.get("status"))
    
    return all_results

# =============================
#   INTEGRATION WITH PIPELINE
# =============================
def upload_after_pipeline_completion(dataset_id: str) -> Dict[str, Any]:
    """
    Call this function at the END of pipeline processing for each dataset.
    This is the main integration point with the CMLRE pipeline.
    """
    logger.info("Starting S3 upload for completed dataset: %s", dataset_id)
    
    try:
        # Upload all files for this dataset
        result = upload_dataset_files(dataset_id)
        
        # Log summary
        summary = result["summary"]
        logger.info(
            "Dataset %s upload complete: OK=%d | ERROR=%d | MISSING=%d", 
            dataset_id, summary["ok"], summary["error"], summary["missing"]
        )
        
        # Save upload log
        log_path = f"data_storage/upload_logs/{dataset_id}_upload.json"
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        
        try:
            import json
            with open(log_path, "w") as f:
                json.dump(result, f, indent=2)
            logger.info("Saved upload log: %s", log_path)
        except Exception as e:
            logger.error("Could not save upload log: %s", e)
        
        return result
        
    except Exception as e:
        logger.error("Upload failed for dataset %s: %s", dataset_id, e)
        return {
            "dataset_id": dataset_id,
            "status": "error",
            "error": str(e),
            "files": [],
            "summary": {"ok": 0, "error": 1, "missing": 0}
        }

# =============================
#   BATCH UPLOAD FUNCTION
# =============================
def run_batch_upload():
    """Upload all processed data in batch mode"""
    logger.info("Starting batch upload of all CMLRE processed data...")
    
    results = upload_all_processed_data()
    
    # Calculate totals
    total_ok = sum(r["summary"]["ok"] for r in results)
    total_error = sum(r["summary"]["error"] for r in results)
    total_missing = sum(r["summary"]["missing"] for r in results)
    
    logger.info(
        "BATCH UPLOAD SUMMARY: OK=%d | ERROR=%d | MISSING=%d | DATASETS=%d", 
        total_ok, total_error, total_missing, len(results)
    )
    
    # Save batch results
    try:
        import json
        batch_log_path = "data_storage/batch_upload_results.json"
        with open(batch_log_path, "w") as f:
            json.dump({
                "timestamp": time.time(),
                "summary": {
                    "total_datasets": len(results),
                    "total_files_ok": total_ok,
                    "total_files_error": total_error,
                    "total_files_missing": total_missing
                },
                "results": results
            }, f, indent=2)
        logger.info("Saved batch upload results: %s", batch_log_path)
    except Exception as e:
        logger.error("Could not save batch results: %s", e)
    
    return results

# =============================
#   MAIN EXECUTION
# =============================
if __name__ == "__main__":
    # If run directly, do batch upload of all data
    run_batch_upload()