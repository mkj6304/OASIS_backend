"""
Google Drive Uploader — CMLRE Pipeline
=======================================
Drop-in replacement for cloud_uploader.py when S3 is unavailable.
Mirrors the exact same folder structure as the S3 uploader:
    processed/{file_type}/{domain}/{filename}

Authentication: Google Service Account (JSON key file)
Target Drive Folder: configured via gdrive.env

HOW TO SET UP (one-time, free):
---------------------------------
1. Go to https://console.cloud.google.com/
2. Create a project (or use an existing one)
3. Enable "Google Drive API":
   - Search "Google Drive API" in the search bar
   - Click "Enable"
4. Create a Service Account:
   - Go to IAM & Admin → Service Accounts
   - Click "Create Service Account"
   - Give it any name (e.g. "cmlre-drive-uploader")
   - Click "Done" (no need to assign roles here)
5. Download the JSON key:
   - Click on the service account you just created
   - Go to "Keys" tab → "Add Key" → "Create New Key" → JSON
   - Download and save it as "service_account.json" in the pipeline-etl/ folder
6. Share your Google Drive folder with the service account:
   - Open the JSON file, copy the "client_email" value
   - Go to your Drive folder → Right-click → Share
   - Paste the client_email and give it "Editor" access
7. Set GDRIVE_SERVICE_ACCOUNT_JSON=service_account.json in gdrive.env

That's it — no billing required.
"""

import os
import io
import json
import time
import logging
from typing import Dict, Any, List

from dotenv import load_dotenv

# Load Google Drive config from gdrive.env
load_dotenv("gdrive.env")

# =============================
#   LOAD CONFIG FROM .env
# =============================
GDRIVE_FOLDER_ID = os.getenv("GDRIVE_FOLDER_ID", "1SfQ7gLNlRBBXY8up9ZMG_Q22ImpDlFKA")
GDRIVE_PREFIX = os.getenv("GDRIVE_PREFIX", "processed")          # top-level folder name inside Drive folder
SERVICE_ACCOUNT_JSON = os.getenv("GDRIVE_SERVICE_ACCOUNT_JSON", "service_account.json")
LOCAL_PROCESSED_FOLDER = os.getenv("LOCAL_PROCESSED_FOLDER", "data_storage")
DELETE_AFTER_UPLOAD = os.getenv("DELETE_AFTER_UPLOAD", "False") == "True"

# =============================
#   LOGGING SETUP
# =============================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)
logger = logging.getLogger("cmlre-drive-uploader")

# =============================
#   GOOGLE DRIVE CLIENT
# =============================
def create_drive_service():
    """
    Creates an authenticated Google Drive API service using a Service Account.
    Requires: google-auth, google-api-python-client (see requirements below)
    Install: pip install google-auth google-auth-httplib2 google-api-python-client
    """
    try:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
    except ImportError:
        raise ImportError(
            "Google Drive dependencies not installed.\n"
            "Run: pip install google-auth google-auth-httplib2 google-api-python-client"
        )

    if not os.path.exists(SERVICE_ACCOUNT_JSON):
        raise FileNotFoundError(
            f"Service account key not found: {SERVICE_ACCOUNT_JSON}\n"
            "See setup instructions at the top of this file."
        )

    SCOPES = ["https://www.googleapis.com/auth/drive"]
    creds = service_account.Credentials.from_service_account_file(
        SERVICE_ACCOUNT_JSON, scopes=SCOPES
    )
    service = build("drive", "v3", credentials=creds, cache_discovery=False)
    logger.info("Google Drive service initialized successfully")
    return service


# =============================
#   FOLDER MANAGEMENT
# =============================

# Cache folder IDs to avoid redundant API calls
_folder_cache: Dict[str, str] = {}


def get_or_create_folder(service, folder_name: str, parent_id: str) -> str:
    """
    Gets the ID of a folder by name under a given parent, creating it if needed.
    Results are cached to minimize API calls.
    """
    cache_key = f"{parent_id}/{folder_name}"
    if cache_key in _folder_cache:
        return _folder_cache[cache_key]

    # Search for existing folder
    query = (
        f"name='{folder_name}' "
        f"and mimeType='application/vnd.google-apps.folder' "
        f"and '{parent_id}' in parents "
        f"and trashed=false"
    )
    results = service.files().list(
        q=query,
        spaces="drive",
        fields="files(id, name)"
    ).execute()

    files = results.get("files", [])
    if files:
        folder_id = files[0]["id"]
        logger.debug("Found existing folder '%s': %s", folder_name, folder_id)
    else:
        # Create the folder
        metadata = {
            "name": folder_name,
            "mimeType": "application/vnd.google-apps.folder",
            "parents": [parent_id]
        }
        folder = service.files().create(body=metadata, fields="id").execute()
        folder_id = folder["id"]
        logger.info("Created Drive folder '%s': %s", folder_name, folder_id)

    _folder_cache[cache_key] = folder_id
    return folder_id


def resolve_drive_path(service, path_parts: List[str], root_id: str) -> str:
    """
    Resolves (and creates if needed) a nested folder path inside the root Drive folder.
    Example: ["processed", "raw", "oceanographic"] → folder ID of deepest folder
    """
    current_id = root_id
    for part in path_parts:
        current_id = get_or_create_folder(service, part, current_id)
    return current_id


# =============================
#   KEY / PATH GENERATOR
# =============================

def get_original_filename(dataset_id: str):
    """Get original filename from dataset registry (mirrors cloud_uploader logic)"""
    registry_path = "data_storage/dataset_registry.json"
    if os.path.exists(registry_path):
        try:
            with open(registry_path, "r") as f:
                registry = json.load(f)
            dataset_info = registry.get("datasets", {}).get(dataset_id, {})
            title = dataset_info.get("title", "")
            if title and title != "My Dataset":
                safe_title = "".join(
                    c for c in title if c.isalnum() or c in (" ", "-", "_")
                ).rstrip()
                return safe_title.replace(" ", "_")
        except Exception as e:
            logger.warning("Could not get original filename for %s: %s", dataset_id, e)
    return None


def build_drive_path_and_filename(local_file: str, dataset_id: str = None, original_filename: str = None):
    """
    Mirrors generate_s3_key() from cloud_uploader.py.
    Returns (folder_parts, drive_filename) where:
      folder_parts = ["processed", "raw", "oceanographic"]
      drive_filename = "MyDataset_raw.csv"

    Structure mirrors S3:  processed/{file_type}/{domain}/{filename}
    """
    base = os.path.basename(local_file)
    normalized = local_file.replace("\\", "/")

    # Determine domain from path
    domain = "unknown"
    for part in normalized.split("/"):
        if part in ("oceanographic", "taxonomy", "edna", "otolith", "biodiversity"):
            domain = part
            break

    # Determine file type from path
    if "raw_bucket" in normalized:
        file_type = "raw"
    elif "curated_bucket" in normalized:
        file_type = "curated"
    elif "metadata_bucket" in normalized:
        file_type = "metadata"
    elif "analysis_bucket" in normalized:
        file_type = "analysis"
    else:
        file_type = "unknown"

    # Resolve original filename if not provided
    if not original_filename and dataset_id:
        original_filename = get_original_filename(dataset_id)

    file_ext = os.path.splitext(base)[1]

    if original_filename:
        name_without_ext = os.path.splitext(original_filename)[0]

        if file_type == "analysis":
            # e.g. processed/analysis/oceanographic/MyDataset/daily_means.csv
            analysis_name = os.path.splitext(base)[0]
            drive_filename = f"{analysis_name}{file_ext}"
            folder_parts = [GDRIVE_PREFIX, file_type, domain, name_without_ext]
        else:
            suffix_map = {
                "curated": f"{name_without_ext}_curated{file_ext}",
                "raw": f"{name_without_ext}_raw{file_ext}",
                "metadata": f"{name_without_ext}_metadata.json",
            }
            drive_filename = suffix_map.get(file_type, f"{name_without_ext}_{file_type}{file_ext}")
            folder_parts = [GDRIVE_PREFIX, file_type, domain]
    else:
        # Fallback: use dataset_id
        if file_type == "analysis":
            drive_filename = base
            folder_parts = [GDRIVE_PREFIX, file_type, domain, dataset_id or "unknown"]
        else:
            drive_filename = f"{dataset_id or 'unknown'}_{file_type}_{base}"
            folder_parts = [GDRIVE_PREFIX, file_type, domain]

    return folder_parts, drive_filename


# =============================
#   UPLOAD SINGLE FILE
# =============================

def upload_single_file(local_path: str, service, dataset_id: str = None, original_filename: str = None) -> dict:
    """
    Upload a single file to Google Drive, mirroring the S3 folder structure.
    Returns a result dict compatible with cloud_uploader.py output format.
    """
    from googleapiclient.http import MediaFileUpload

    if not os.path.isfile(local_path):
        return {"local_path": local_path, "status": "missing"}

    folder_parts, drive_filename = build_drive_path_and_filename(
        local_path, dataset_id, original_filename
    )

    try:
        # Resolve/create nested folders
        target_folder_id = resolve_drive_path(service, folder_parts, GDRIVE_FOLDER_ID)

        # Check if file already exists (overwrite instead of duplicate)
        query = (
            f"name='{drive_filename}' "
            f"and '{target_folder_id}' in parents "
            f"and trashed=false"
        )
        existing = service.files().list(q=query, fields="files(id)").execute().get("files", [])

        media = MediaFileUpload(local_path, resumable=True)

        if existing:
            # Update existing file
            file_id = existing[0]["id"]
            updated = service.files().update(
                fileId=file_id,
                media_body=media,
                fields="id, name, webViewLink"
            ).execute()
            drive_url = updated.get("webViewLink", f"https://drive.google.com/file/d/{file_id}/view")
            logger.info("Updated Drive file '%s': %s", drive_filename, drive_url)
        else:
            # Create new file
            metadata = {
                "name": drive_filename,
                "parents": [target_folder_id]
            }
            created = service.files().create(
                body=metadata,
                media_body=media,
                fields="id, name, webViewLink"
            ).execute()
            drive_url = created.get("webViewLink", "")
            logger.info(
                "Uploaded to Drive: '%s' → %s/%s",
                drive_filename,
                "/".join(folder_parts),
                drive_filename
            )

        result = {
            "local_path": local_path,
            "drive_path": "/".join(folder_parts) + "/" + drive_filename,
            "drive_url": drive_url,
            "status": "ok",
            "file_size": os.path.getsize(local_path)
        }

        if DELETE_AFTER_UPLOAD:
            try:
                os.remove(local_path)
                logger.info("Deleted local file: %s", local_path)
            except Exception as e:
                logger.warning("Could not delete %s: %s", local_path, e)

        return result

    except Exception as e:
        logger.error("Drive upload failed for %s: %s", local_path, e)
        return {"local_path": local_path, "status": "error", "error": str(e)}


# =============================
#   UPLOAD DATASET FILES
# =============================

def upload_dataset_files(dataset_id: str) -> Dict[str, Any]:
    """
    Upload all files for a specific dataset to Google Drive.
    Mirrors upload_dataset_files() from cloud_uploader.py.
    """
    results = {
        "dataset_id": dataset_id,
        "files": [],
        "summary": {"ok": 0, "error": 0, "missing": 0}
    }

    service = create_drive_service()

    file_locations = {
        "raw": "data_storage/raw_bucket",
        "curated": "data_storage/curated_bucket",
        "metadata": "data_storage/metadata_bucket",
        "analysis": "data_storage/analysis_bucket",
        "reports": "pipeline_reports"
    }

    # Get domain and original filename from registry
    registry_path = "data_storage/dataset_registry.json"
    domain = "unknown"
    original_filename = None

    if os.path.exists(registry_path):
        try:
            with open(registry_path, "r") as f:
                registry = json.load(f)
            dataset_info = registry.get("datasets", {}).get(dataset_id, {})
            domain = dataset_info.get("domain", "unknown")
            title = dataset_info.get("title", "")
            if title and title != "My Dataset":
                safe = "".join(c for c in title if c.isalnum() or c in (" ", "-", "_")).rstrip()
                original_filename = safe.replace(" ", "_")
        except Exception as e:
            logger.warning("Could not get dataset info for %s: %s", dataset_id, e)

    for file_type, base_path in file_locations.items():
        domain_path = os.path.join(base_path, domain)
        if not os.path.exists(domain_path):
            logger.warning("Domain path does not exist: %s", domain_path)
            continue

        logger.info("Processing %s files in %s", file_type, domain_path)

        for filename in os.listdir(domain_path):
            local_path = os.path.join(domain_path, filename)
            should_upload = (
                dataset_id in filename
                or (original_filename and original_filename in filename)
            )

            # Handle analysis subdirectories
            if file_type == "analysis" and os.path.isdir(local_path):
                if dataset_id in filename or (original_filename and original_filename in filename):
                    logger.info("Processing analysis directory: %s", filename)
                    try:
                        for analysis_file in os.listdir(local_path):
                            analysis_file_path = os.path.join(local_path, analysis_file)
                            if os.path.isfile(analysis_file_path):
                                result = upload_single_file(
                                    analysis_file_path, service, dataset_id, original_filename
                                )
                                results["files"].append(result)
                                results["summary"][result["status"]] += 1
                    except Exception as e:
                        logger.error("Error processing analysis directory %s: %s", filename, e)
                continue

            if should_upload and os.path.isfile(local_path):
                result = upload_single_file(local_path, service, dataset_id, original_filename)
                results["files"].append(result)
                results["summary"][result["status"]] += 1

    return results


# =============================
#   MAIN INTEGRATION FUNCTION
#   (same signature as cloud_uploader.py)
# =============================

def upload_after_pipeline_completion(dataset_id: str) -> Dict[str, Any]:
    """
    Drop-in replacement for cloud_uploader.upload_after_pipeline_completion().
    Call this at the END of pipeline processing for each dataset.

    Same return format as the S3 version so callers don't need changes.
    """
    logger.info("Starting Google Drive upload for completed dataset: %s", dataset_id)

    try:
        result = upload_dataset_files(dataset_id)

        summary = result["summary"]
        logger.info(
            "Dataset %s upload complete: OK=%d | ERROR=%d | MISSING=%d",
            dataset_id, summary["ok"], summary["error"], summary["missing"]
        )

        # Save upload log (same as S3 uploader)
        log_path = f"data_storage/upload_logs/{dataset_id}_gdrive_upload.json"
        os.makedirs(os.path.dirname(log_path), exist_ok=True)
        try:
            with open(log_path, "w") as f:
                json.dump(result, f, indent=2)
            logger.info("Saved upload log: %s", log_path)
        except Exception as e:
            logger.error("Could not save upload log: %s", e)

        return result

    except Exception as e:
        logger.error("Drive upload failed for dataset %s: %s", dataset_id, e)
        return {
            "dataset_id": dataset_id,
            "status": "error",
            "error": str(e),
            "files": [],
            "summary": {"ok": 0, "error": 1, "missing": 0}
        }


# =============================
#   BATCH UPLOAD
# =============================

def run_batch_upload():
    """Upload all processed data to Google Drive in batch mode"""
    logger.info("Starting batch Drive upload of all CMLRE processed data...")

    registry_path = "data_storage/dataset_registry.json"
    dataset_ids = []

    if os.path.exists(registry_path):
        try:
            with open(registry_path, "r") as f:
                registry = json.load(f)
            dataset_ids = list(registry.get("datasets", {}).keys())
            logger.info("Found %d datasets in registry", len(dataset_ids))
        except Exception as e:
            logger.error("Could not load dataset registry: %s", e)
            return []

    all_results = []
    for dataset_id in dataset_ids:
        logger.info("Uploading dataset: %s", dataset_id)
        result = upload_dataset_files(dataset_id)
        all_results.append(result)

    total_ok = sum(r["summary"]["ok"] for r in all_results)
    total_error = sum(r["summary"]["error"] for r in all_results)
    total_missing = sum(r["summary"]["missing"] for r in all_results)

    logger.info(
        "BATCH UPLOAD SUMMARY: OK=%d | ERROR=%d | MISSING=%d | DATASETS=%d",
        total_ok, total_error, total_missing, len(all_results)
    )

    # Save batch results
    try:
        batch_log_path = "data_storage/gdrive_batch_upload_results.json"
        with open(batch_log_path, "w") as f:
            json.dump({
                "timestamp": time.time(),
                "storage": "google_drive",
                "summary": {
                    "total_datasets": len(all_results),
                    "total_files_ok": total_ok,
                    "total_files_error": total_error,
                    "total_files_missing": total_missing
                },
                "results": all_results
            }, f, indent=2)
        logger.info("Saved batch upload results: %s", batch_log_path)
    except Exception as e:
        logger.error("Could not save batch results: %s", e)

    return all_results


# =============================
#   MAIN EXECUTION
# =============================
if __name__ == "__main__":
    run_batch_upload()
