"""
OASIS Google Drive uploader
---------------------------
Standalone replacement for the S3 uploader. It does not change the ETL
processing stages. It uploads files already produced by the pipeline.

Expected project layout (relative to this file):
    data_storage/
        raw_bucket/<domain>/
        curated_bucket/<domain>/
        metadata_bucket/<domain>/
        analysis_bucket/<domain>/
        dataset_registry.json
        upload_logs/
    pipeline_reports/<domain>/

OAuth:
    Download a Google OAuth Desktop app client JSON and save it as
    credentials.json beside this file. The first run opens a browser and
    creates token.json automatically.

Configuration:
    Optional gdrive.env beside this file. Supported variables:
        GDRIVE_ROOT_FOLDER_ID=
        GDRIVE_ROOT_FOLDER_NAME=OASIS Data
        GDRIVE_PREFIX=processed
        GDRIVE_CREDENTIALS_FILE=credentials.json
        GDRIVE_TOKEN_FILE=token.json
        GDRIVE_LOCAL_DATA_DIR=data_storage
        GDRIVE_REPORTS_DIR=pipeline_reports
        GDRIVE_DELETE_AFTER_UPLOAD=False

Install:
    py -m pip install google-api-python-client google-auth-httplib2
        google-auth-oauthlib python-dotenv

IMPORTANT:
- Keep credentials.json, token.json and gdrive.env out of Git.
- Files are NOT deleted locally after upload unless explicitly configured.
- This script updates a same-named file in the destination folder rather
  than creating another copy on every run.
"""

from __future__ import annotations

import json
import logging
import mimetypes
import os
import re
import time
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload

BASE_DIR = Path(__file__).resolve().parent

try:
    from dotenv import load_dotenv
    load_dotenv(BASE_DIR / "gdrive.env")
except ImportError:
    # Environment variables can also be set directly in the shell.
    pass

SCOPES = ["https://www.googleapis.com/auth/drive"]
DATA_DIR = Path(os.getenv("GDRIVE_LOCAL_DATA_DIR", "data_storage"))
if not DATA_DIR.is_absolute():
    DATA_DIR = BASE_DIR / DATA_DIR

REPORTS_DIR = Path(os.getenv("GDRIVE_REPORTS_DIR", "pipeline_reports"))
if not REPORTS_DIR.is_absolute():
    REPORTS_DIR = BASE_DIR / REPORTS_DIR

CREDENTIALS_FILE = Path(os.getenv("GDRIVE_CREDENTIALS_FILE", "credentials.json"))
if not CREDENTIALS_FILE.is_absolute():
    CREDENTIALS_FILE = BASE_DIR / CREDENTIALS_FILE

TOKEN_FILE = Path(os.getenv("GDRIVE_TOKEN_FILE", "token.json"))
if not TOKEN_FILE.is_absolute():
    TOKEN_FILE = BASE_DIR / TOKEN_FILE

ROOT_FOLDER_ID = os.getenv("GDRIVE_ROOT_FOLDER_ID", "").strip()
ROOT_FOLDER_NAME = os.getenv("GDRIVE_ROOT_FOLDER_NAME", "OASIS Data").strip()
DRIVE_PREFIX = os.getenv("GDRIVE_PREFIX", "processed").strip().strip("/")
DELETE_AFTER_UPLOAD = os.getenv("GDRIVE_DELETE_AFTER_UPLOAD", "False").lower() in {
    "1", "true", "yes", "on"
}

LOGGER = logging.getLogger("oasis_gdrive_uploader")
if not LOGGER.handlers:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
    )

FOLDER_MIME = "application/vnd.google-apps.folder"


def _safe_name(value: Optional[str]) -> str:
    """Return a filesystem/Drive-friendly name."""
    if not value:
        return ""
    value = str(value).strip()
    value = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip(" ._")


def create_drive_service():
    """Authenticate the user and return an authorized Drive API v3 service."""
    creds = None

    if TOKEN_FILE.is_file():
        try:
            creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
        except Exception as exc:
            LOGGER.warning("Could not read saved OAuth token; re-authenticating: %s", exc)

    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
        except Exception as exc:
            LOGGER.warning("Saved token could not be refreshed; re-authenticating: %s", exc)
            creds = None

    if not creds or not creds.valid:
        if not CREDENTIALS_FILE.is_file():
            raise FileNotFoundError(
                f"OAuth client file not found: {CREDENTIALS_FILE}. "
                "Download the Desktop app OAuth JSON and save it as credentials.json."
            )
        flow = InstalledAppFlow.from_client_secrets_file(
            str(CREDENTIALS_FILE), SCOPES
        )
        creds = flow.run_local_server(
            host="localhost",
            port=0,
            access_type="offline",
            prompt="consent",
        )
        TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
        LOGGER.info("OAuth token saved to %s", TOKEN_FILE)

    return build("drive", "v3", credentials=creds, cache_discovery=False)


def _escape_query(value: str) -> str:
    return value.replace("\\", "\\\\").replace("'", "\\'")


def _find_folder(service, name: str, parent_id: str) -> Optional[str]:
    query = (
        f"mimeType = '{FOLDER_MIME}' and "
        f"name = '{_escape_query(name)}' and "
        f"'{parent_id}' in parents and trashed = false"
    )
    response = service.files().list(
        q=query,
        spaces="drive",
        fields="files(id,name)",
        pageSize=100,
    ).execute()
    folders = response.get("files", [])
    return folders[0]["id"] if folders else None


def _create_folder(service, name: str, parent_id: str) -> str:
    metadata = {
        "name": name,
        "mimeType": FOLDER_MIME,
        "parents": [parent_id],
    }
    created = service.files().create(
        body=metadata, fields="id"
    ).execute()
    return created["id"]


def _get_or_create_folder(service, name: str, parent_id: str) -> str:
    existing = _find_folder(service, name, parent_id)
    return existing or _create_folder(service, name, parent_id)


def get_root_folder_id(service) -> str:
    """Return configured root folder ID, or create/find 'OASIS Data'."""
    if ROOT_FOLDER_ID:
        # Validate that the configured folder is accessible.
        service.files().get(fileId=ROOT_FOLDER_ID, fields="id,name").execute()
        return ROOT_FOLDER_ID

    return _get_or_create_folder(service, ROOT_FOLDER_NAME, "root")


def _ensure_drive_path(service, root_id: str, parts: List[str]) -> str:
    parent_id = root_id
    for part in parts:
        if part:
            parent_id = _get_or_create_folder(service, part, parent_id)
    return parent_id


def get_dataset_info(dataset_id: str) -> Dict[str, Any]:
    """Read dataset metadata from data_storage/dataset_registry.json."""
    registry_path = DATA_DIR / "dataset_registry.json"
    if not registry_path.is_file():
        LOGGER.warning("Dataset registry not found: %s", registry_path)
        return {}

    try:
        registry = json.loads(registry_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        LOGGER.warning("Could not read dataset registry: %s", exc)
        return {}

    datasets = registry.get("datasets", {})
    if isinstance(datasets, dict):
        info = datasets.get(dataset_id, {})
        return info if isinstance(info, dict) else {}
    if isinstance(datasets, list):
        for item in datasets:
            if isinstance(item, dict) and str(item.get("dataset_id")) == dataset_id:
                return item
    return {}


def _dataset_title(info: Dict[str, Any]) -> str:
    for key in ("title", "dataset_name", "name", "original_filename", "filename"):
        value = info.get(key)
        if value:
            return str(value)
    return ""


def _domain_directory(base: Path, domain: str) -> Path:
    # Domain names in the registry may have spaces or punctuation.
    candidate = base / domain
    return candidate


def _iter_dataset_files(
    dataset_id: str,
    domain: str,
    original_filename: Optional[str],
) -> Iterator[Tuple[str, Path]]:
    """
    Find files produced for this dataset.

    Files are matched by dataset ID or the original dataset title/filename
    within the expected domain directories. Analysis subdirectories are
    searched recursively when their directory name matches the dataset.
    """
    title_token = Path(original_filename).stem if original_filename else None

    locations = {
        "raw": _domain_directory(DATA_DIR / "raw_bucket", domain),
        "curated": _domain_directory(DATA_DIR / "curated_bucket", domain),
        "metadata": _domain_directory(DATA_DIR / "metadata_bucket", domain),
        "analysis": _domain_directory(DATA_DIR / "analysis_bucket", domain),
        "reports": _domain_directory(REPORTS_DIR, domain),
    }

    seen = set()
    for file_type, directory in locations.items():
        if not directory.is_dir():
            LOGGER.info("Skipping absent directory: %s", directory)
            continue

        for item in directory.iterdir():
            belongs = dataset_id in item.name or bool(
                title_token and title_token in item.name
            )

            if file_type == "analysis" and item.is_dir() and belongs:
                for child in item.rglob("*"):
                    if child.is_file():
                        resolved = child.resolve()
                        if resolved not in seen:
                            seen.add(resolved)
                            yield "analysis", child
                continue

            if item.is_file() and belongs:
                resolved = item.resolve()
                if resolved not in seen:
                    seen.add(resolved)
                    yield file_type, item


def _find_existing_file(service, filename: str, parent_id: str) -> Optional[str]:
    query = (
        f"name = '{_escape_query(filename)}' and "
        f"'{parent_id}' in parents and trashed = false"
    )
    response = service.files().list(
        q=query,
        spaces="drive",
        fields="files(id,name)",
        pageSize=100,
    ).execute()
    files = response.get("files", [])
    return files[0]["id"] if files else None


def upload_single_file(
    path: Path,
    service,
    dataset_id: str,
    file_type: str,
    domain: str,
    original_filename: Optional[str] = None,
) -> Dict[str, Any]:
    """Upload one local file; update an existing same-named Drive file."""
    path = Path(path)
    result: Dict[str, Any] = {
        "local_path": str(path),
        "filename": path.name,
        "file_type": file_type,
        "status": "error",
    }

    if not path.is_file():
        result["status"] = "missing"
        result["error"] = "Local file does not exist"
        return result

    try:
        root_id = get_root_folder_id(service)
        folder_parts = [DRIVE_PREFIX, file_type, _safe_name(domain) or "unknown"]
        if file_type == "analysis":
            folder_parts.append(_safe_name(dataset_id))
        parent_id = _ensure_drive_path(service, root_id, folder_parts)

        mime_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        media = MediaFileUpload(
            str(path),
            mimetype=mime_type,
            resumable=True,
        )
        metadata = {"name": path.name, "parents": [parent_id]}

        existing_id = _find_existing_file(service, path.name, parent_id)
        if existing_id:
            uploaded = service.files().update(
                fileId=existing_id,
                body={"name": path.name},
                media_body=media,
                fields="id,name,mimeType,size,webViewLink",
            ).execute()
            result["action"] = "updated"
        else:
            uploaded = service.files().create(
                body=metadata,
                media_body=media,
                fields="id,name,mimeType,size,webViewLink",
            ).execute()
            result["action"] = "created"

        result.update({
            "status": "ok",
            "drive_file_id": uploaded.get("id"),
            "drive_url": uploaded.get("webViewLink")
                or f"https://drive.google.com/file/d/{uploaded.get('id')}/view",
            "size_bytes": path.stat().st_size,
            "mime_type": mime_type,
        })

        if DELETE_AFTER_UPLOAD:
            path.unlink()
            result["deleted_local"] = True

        LOGGER.info("Uploaded %s -> Drive (%s)", path, result["action"])

    except (HttpError, OSError, Exception) as exc:
        result["status"] = "error"
        result["error"] = str(exc)
        LOGGER.exception("Failed to upload %s", path)

    return result


def upload_dataset_files(dataset_id: str) -> Dict[str, Any]:
    """Upload all discovered files for one registered dataset."""
    info = get_dataset_info(dataset_id)
    domain = _safe_name(str(info.get("domain") or "unknown")) or "unknown"
    title = _dataset_title(info)
    original_filename = _safe_name(title) if title and title != "My Dataset" else None

    result: Dict[str, Any] = {
        "dataset_id": dataset_id,
        "domain": domain,
        "files": [],
        "summary": {"ok": 0, "error": 0, "missing": 0},
        "storage": "google_drive",
    }

    files_to_upload = list(
        _iter_dataset_files(dataset_id, domain, original_filename)
    )
    if not files_to_upload:
        result["summary"]["missing"] = 1
        result["message"] = (
            "No matching dataset files were found. Check dataset_registry.json "
            "and the raw/curated/metadata/analysis/reports folder names."
        )
        LOGGER.warning("No local files found for dataset %s", dataset_id)
        return result

    service = create_drive_service()
    for file_type, path in files_to_upload:
        item_result = upload_single_file(
            path, service, dataset_id, file_type, domain, original_filename
        )
        result["files"].append(item_result)
        status = item_result.get("status", "error")
        if status not in result["summary"]:
            status = "error"
        result["summary"][status] += 1

    return result


def upload_after_pipeline_completion(dataset_id: str) -> Dict[str, Any]:
    """Pipeline integration function; preserves the S3 summary contract."""
    LOGGER.info("Starting Google Drive upload for dataset %s", dataset_id)
    try:
        result = upload_dataset_files(dataset_id)
        summary = result["summary"]
        LOGGER.info(
            "Drive upload complete for %s: OK=%d ERROR=%d MISSING=%d",
            dataset_id, summary["ok"], summary["error"], summary["missing"]
        )

        log_path = DATA_DIR / "upload_logs" / f"{dataset_id}_gdrive_upload.json"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        return result

    except Exception as exc:
        LOGGER.exception("Google Drive upload failed for dataset %s", dataset_id)
        result = {
            "dataset_id": dataset_id,
            "status": "error",
            "error": str(exc),
            "files": [],
            "summary": {"ok": 0, "error": 1, "missing": 0},
            "storage": "google_drive",
        }
        try:
            log_path = DATA_DIR / "upload_logs" / f"{dataset_id}_gdrive_upload.json"
            log_path.parent.mkdir(parents=True, exist_ok=True)
            log_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
        except OSError:
            LOGGER.exception("Could not write Drive upload error log")
        return result


def run_batch_upload() -> List[Dict[str, Any]]:
    """Upload every dataset ID present in dataset_registry.json."""
    registry_path = DATA_DIR / "dataset_registry.json"
    if not registry_path.is_file():
        LOGGER.warning("Dataset registry not found: %s", registry_path)
        return []

    data = json.loads(registry_path.read_text(encoding="utf-8"))
    datasets = data.get("datasets", {})
    dataset_ids = (
        list(datasets.keys()) if isinstance(datasets, dict)
        else [str(x.get("dataset_id")) for x in datasets if isinstance(x, dict)]
    )

    results = [upload_dataset_files(dataset_id) for dataset_id in dataset_ids]
    totals = {
        "total_datasets": len(results),
        "total_files_ok": sum(r["summary"]["ok"] for r in results),
        "total_files_error": sum(r["summary"]["error"] for r in results),
        "total_files_missing": sum(r["summary"]["missing"] for r in results),
    }

    log_path = DATA_DIR / "gdrive_batch_upload_results.json"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text(json.dumps({
        "timestamp": time.time(),
        "storage": "google_drive",
        "summary": totals,
        "results": results,
    }, indent=2), encoding="utf-8")
    LOGGER.info("Batch upload summary: %s", totals)
    return results


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Upload OASIS pipeline outputs to Google Drive")
    parser.add_argument("--dataset-id", help="Upload one dataset by its registry ID")
    parser.add_argument("--batch", action="store_true", help="Upload all datasets in the registry")
    args = parser.parse_args()

    if args.dataset_id:
        print(json.dumps(upload_after_pipeline_completion(args.dataset_id), indent=2))
    elif args.batch:
        print(json.dumps(run_batch_upload(), indent=2))
    else:
        parser.error("Specify --dataset-id DATASET_ID or --batch")
