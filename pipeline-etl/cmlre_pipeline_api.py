#!/usr/bin/env python3
"""
CMLRE Ocean Data Pipeline - Production API
Complete REST API for marine data processing pipeline
"""

import os
import sys
import json
import html
import tempfile
import time
import math
import re
from datetime import date, datetime
from dataclasses import asdict, is_dataclass
from enum import Enum
from collections.abc import Mapping
from pathlib import Path
from typing import Dict, Any, List, Optional

from flask import Flask, request, jsonify, send_file, render_template_string
from flask_cors import CORS
from werkzeug.utils import secure_filename
import logging

# Add packages to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "packages"))

# Import pipeline components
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

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Configure registration logging
def setup_registration_logging():
    """Setup enhanced logging for registration activities"""
    try:
        from ocean_etl.registration_config import get_registration_config

        config = get_registration_config()

        # Set registration log level
        registration_logger = logging.getLogger("ocean_etl.dataset_registration")
        registration_logger.setLevel(getattr(logging, config.log_level, logging.INFO))

        # Create registration log file handler
        os.makedirs("logs", exist_ok=True)
        registration_logger = logging.getLogger("ocean_etl.dataset_registration")
        existing_handler = next(
            (
                handler
                for handler in registration_logger.handlers
                if getattr(handler, "_oasis_registration_handler", False)
            ),
            None,
        )
        if existing_handler:
            return

        registration_handler = logging.FileHandler(
            "logs/dataset_registration.log", encoding="utf-8"
        )
        registration_handler._oasis_registration_handler = True
        registration_handler.setLevel(getattr(logging, config.log_level, logging.INFO))

        # Create formatter
        formatter = logging.Formatter(
            "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
        )
        registration_handler.setFormatter(formatter)

        # Add handler to registration loggers
        for logger_name in [
            "ocean_etl.dataset_registration",
            "ocean_etl.registration_config",
            "ocean_etl.file_categorization",
            "ocean_etl.presigned_url_generator",
            "ocean_etl.registration_api_client",
        ]:
            logger_obj = logging.getLogger(logger_name)
            logger_obj.addHandler(registration_handler)

        logger.info("Registration logging configured")
    except Exception as e:
        logger.warning(f"Failed to setup registration logging: {e}")


# Setup registration logging on startup
setup_registration_logging()

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Configuration
UPLOAD_FOLDER = "temp_uploads"
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE
ALLOWED_EXTENSIONS = {
    "csv",
    "tsv",
    "txt",
    "xlsx",
    "xls",  # Tabular data
    "fasta",
    "fa",
    "fastq",
    "fq",  # Sequence data
    "jpg",
    "jpeg",
    "png",
    "tiff",  # Images
    "nc",
    "netcdf",  # NetCDF files
}

# Ensure upload directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def allowed_file(filename):
    """Check whether a non-empty filename has an allowed extension."""
    if not isinstance(filename, str) or not filename or "." not in filename:
        return False
    return filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS



_DATASET_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_DOMAIN_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")


def _validate_dataset_id(dataset_id: Any) -> Optional[str]:
    """Return a safe dataset identifier, or None for invalid input."""
    value = str(dataset_id or "")
    if (
        not value
        or value in {".", ".."}
        or ".." in value
        or not _DATASET_ID_PATTERN.fullmatch(value)
    ):
        return None
    return value


def _normalize_domain(requested_domain: Any, detected_domain: Any) -> str:
    """Use a safe domain slug; fall back to classifier output if user input is unsafe."""
    for candidate in (requested_domain, detected_domain):
        value = str(candidate or "").strip()
        if _DOMAIN_PATTERN.fullmatch(value) and value not in {".", ".."}:
            return value.lower()
    return "unknown"


def make_json_serializable(obj):
    """Recursively convert common Python and scientific types to JSON values."""
    if obj is None or isinstance(obj, (str, bool, int)):
        return obj
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, (datetime, date)):
        return obj.isoformat()
    if isinstance(obj, Path):
        return str(obj)
    if isinstance(obj, Enum):
        return make_json_serializable(obj.value)
    if is_dataclass(obj) and not isinstance(obj, type):
        return make_json_serializable(asdict(obj))
    if isinstance(obj, Mapping):
        return {str(key): make_json_serializable(value) for key, value in obj.items()}
    if isinstance(obj, (list, tuple, set, frozenset)):
        return [make_json_serializable(value) for value in obj]

    # NumPy scalar values and similar scalar wrappers expose item().
    item_method = getattr(obj, "item", None)
    if callable(item_method):
        try:
            scalar = item_method()
            if scalar is not obj:
                return make_json_serializable(scalar)
        except (TypeError, ValueError):
            pass

    # Array-like objects may expose tolist().
    tolist_method = getattr(obj, "tolist", None)
    if callable(tolist_method):
        try:
            converted = tolist_method()
            if converted is not obj:
                return make_json_serializable(converted)
        except (TypeError, ValueError):
            pass

    return str(obj)


def _atomic_write_text(file_path: str, content: str) -> None:
    """Atomically replace a UTF-8 text file without truncating the old file."""
    destination = Path(file_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="",
            dir=str(destination.parent),
            prefix=f".{destination.name}.",
            suffix=".tmp",
            delete=False,
        ) as handle:
            temporary_path = handle.name
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())

        os.replace(temporary_path, destination)
        temporary_path = None
    finally:
        if temporary_path and os.path.exists(temporary_path):
            try:
                os.unlink(temporary_path)
            except OSError:
                logger.warning(
                    "Could not remove temporary report file: %s", temporary_path
                )


def _diagnostics_html_section(diagnostics: Dict[str, Any]) -> str:
    """Render rejection diagnostics as a safe HTML fragment."""
    decision = html.escape(str(diagnostics.get("decision", "UNKNOWN")))
    reasons = diagnostics.get("rejection_reasons", []) or []
    findings = diagnostics.get("findings", []) or []

    parts = [
        '<section id="rejection-diagnostics" class="rejection-diagnostics">',
        "<h2>Validation decision and diagnostics</h2>",
        f"<p><strong>Publication decision:</strong> {decision}</p>",
    ]

    if reasons:
        parts.append("<h3>Blocking reasons</h3><ul>")
        for item in reasons:
            if not isinstance(item, dict):
                continue
            rule_id = html.escape(str(item.get("rule_id", "VALIDATION_ISSUE")))
            message = html.escape(str(item.get("message", "Validation issue.")))
            action = html.escape(str(item.get("suggested_action", "")))
            parts.append(
                f"<li><strong>{rule_id}</strong>: {message}"
                + (f"<br><em>Suggested correction:</em> {action}" if action else "")
                + "</li>"
            )
        parts.append("</ul>")
    else:
        parts.append("<p>No blocking validation reasons were recorded.</p>")

    warnings = [
        item
        for item in findings
        if isinstance(item, dict) and not item.get("blocks_publication", False)
    ]
    if warnings:
        parts.append("<h3>Warnings and non-blocking findings</h3><ul>")
        for item in warnings:
            rule_id = html.escape(str(item.get("rule_id", "QC_WARNING")))
            message = html.escape(str(item.get("message", "")))
            parts.append(f"<li><strong>{rule_id}</strong>: {message}</li>")
        parts.append("</ul>")

    parts.append(
        "<p><em>Source records are not silently modified by this diagnostics "
        "summary. Correct the source or provide supporting metadata, then "
        "resubmit for validation.</em></p>"
    )
    parts.append("</section>")
    return "\n".join(parts)


def _attach_rejection_diagnostics_to_reports(
    dataset_id: str,
    report_files: Optional[Dict[str, Any]],
    final_validation: Dict[str, Any],
    diagnostics: Dict[str, Any],
):
    """Atomically attach authoritative validation diagnostics to generated reports.

    Returns (report_files, attachment_errors). Only paths generated in this run
    are considered; stale conventional filenames are deliberately not reused.
    """
    report_files = report_files if isinstance(report_files, dict) else {}
    final_validation = final_validation if isinstance(final_validation, dict) else {}
    diagnostics = diagnostics if isinstance(diagnostics, dict) else {}
    candidates = {}
    attachment_errors = {}

    for key, value in report_files.items():
        if str(key).lower() not in {"json", "html", "text"}:
            continue
        if not isinstance(value, (str, os.PathLike)) or not value:
            continue
        candidate = os.fspath(value)
        if os.path.isfile(candidate):
            candidates[str(key).lower()] = candidate

    # JSON is the canonical machine-readable report.
    json_path = candidates.get("json")
    if json_path:
        try:
            with open(json_path, "r", encoding="utf-8") as handle:
                report_data = json.load(handle)
            if not isinstance(report_data, dict):
                raise ValueError("Generated JSON report root must be an object.")

            safe_diagnostics = make_json_serializable(diagnostics)
            safe_final_validation = make_json_serializable(final_validation)
            report_data["rejection_diagnostics"] = safe_diagnostics
            report_data["publication_status"] = diagnostics.get("decision")
            report_data["final_validation"] = safe_final_validation
            stages = report_data.get("processing_stages")
            if isinstance(stages, dict):
                stages["final_validation"] = safe_final_validation

            serialized = json.dumps(
                make_json_serializable(report_data),
                indent=2,
                ensure_ascii=False,
                allow_nan=False,
            )
            _atomic_write_text(json_path, serialized + "\n")
        except Exception as exc:
            attachment_errors["json"] = str(exc)
            logger.exception(
                "Could not attach diagnostics to JSON report %s", json_path
            )

    html_path = candidates.get("html")
    if html_path:
        try:
            with open(html_path, "r", encoding="utf-8") as handle:
                report_html = handle.read()

            # Remove a previously injected section to keep repeated runs idempotent.
            start_tag = '<section id="rejection-diagnostics"'
            start = report_html.find(start_tag)
            if start >= 0:
                end = report_html.find("</section>", start)
                if end >= 0:
                    report_html = (
                        report_html[:start] + report_html[end + len("</section>") :]
                    )

            section = _diagnostics_html_section(diagnostics)
            body_close = report_html.lower().rfind("</body>")
            if body_close >= 0:
                report_html = (
                    report_html[:body_close] + section + "\n" + report_html[body_close:]
                )
            else:
                report_html += "\n" + section

            _atomic_write_text(html_path, report_html)
        except Exception as exc:
            attachment_errors["html"] = str(exc)
            logger.exception(
                "Could not attach diagnostics to HTML report %s", html_path
            )

    text_path = candidates.get("text")
    if text_path:
        try:
            with open(text_path, "r", encoding="utf-8") as handle:
                report_text = handle.read()

            marker = "\n\nVALIDATION DIAGNOSTICS\n"
            if marker in report_text:
                report_text = report_text.split(marker, 1)[0]

            summary = diagnostics.get("summary") or {}
            if not isinstance(summary, dict):
                summary = {}
            lines = [
                marker.rstrip(),
                f"Publication decision: {diagnostics.get('decision', 'UNKNOWN')}",
                "Blocking findings: " f"{summary.get('blocking_findings', 0)}",
            ]
            for item in diagnostics.get("rejection_reasons", []) or []:
                if not isinstance(item, dict):
                    continue
                lines.append(
                    f"- {item.get('rule_id', 'VALIDATION_ISSUE')}: "
                    f"{item.get('message', '')}"
                )
                if item.get("suggested_action"):
                    lines.append(f"  Suggested correction: {item['suggested_action']}")

            updated_text = report_text.rstrip() + "\n" + "\n".join(lines) + "\n"
            _atomic_write_text(text_path, updated_text)
        except Exception as exc:
            attachment_errors["text"] = str(exc)
            logger.exception(
                "Could not attach diagnostics to text report %s", text_path
            )

    return report_files, attachment_errors


def _load_report_json(dataset_id: str) -> Optional[Dict[str, Any]]:
    """Load a dataset's canonical JSON report, if it exists."""
    safe_id = _validate_dataset_id(dataset_id)
    if safe_id is None:
        return None
    report_path = os.path.join("pipeline_reports", f"{safe_id}_report.json")
    if not os.path.isfile(report_path):
        return None
    try:
        with open(report_path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
        return payload if isinstance(payload, dict) else None
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("Could not read JSON report for %s: %s", dataset_id, exc)
        return None


def process_complete_pipeline(
    file_path: str, metadata: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Process file through complete 13-stage pipeline

    Args:
        file_path: Path to uploaded file
        metadata: User-provided metadata

    Returns:
        Complete processing results
    """
    pipeline_started_at = time.perf_counter()
    temp_metadata_file = None
    temp_qc_file = None
    current_stage = "initialization"
    results = {
        "success": False,
        "dataset_id": None,
        "processing_stages": {},
        "storage_locations": {},
        "reports": {},
        "errors": [],
        "warnings": [],
    }

    def _stop_and_quarantine(stage_name, reason, *, raw_path=None, curated_path=None,
                             domain_name="unknown", qc_payload=None, stage_details=None):
        """Stop downstream work, retain the submission in quarantine, and report failure."""
        results["processing_stages"].setdefault(stage_name, {
            "status": "failed", "reason": str(reason)
        })
        results["errors"].append(f"{stage_name} gate failed: {reason}")
        results["publication_status"] = "REJECTED"
        results["publication_approved"] = False
        validation_payload = {
            "overall_status": "REJECTED",
            "decision": "REJECTED",
            "reason": str(reason),
            "critical_issues": [{"stage": stage_name, "message": str(reason)}],
            "rejection_diagnostics": {
                "stage": stage_name,
                "reason": str(reason),
                "source_records_modified": False,
            },
        }
        results["final_validation"] = validation_payload
        results["rejection_diagnostics"] = validation_payload["rejection_diagnostics"]
        results["processing_stages"]["final_validation"] = {
            "status": "rejected",
            "execution_status": "completed",
            "approval_status": "REJECTED",
            "critical_issues": 1,
        }
        quarantine_metadata = {
            "dataset_id": results.get("dataset_id"),
            "domain": domain_name,
            "publication_status": "REJECTED",
            "final_validation": validation_payload,
            "quality_control": qc_payload or {},
            "processing_stages": results["processing_stages"],
            "source_records_modified": False,
        }
        try:
            storage = DataStorageManager().store_dataset(
                dataset_id=results.get("dataset_id"),
                raw_file_path=raw_path or file_path,
                curated_file_path=curated_path or raw_path or file_path,
                analysis_artifacts={},
                metadata_json=quarantine_metadata,
                domain=domain_name,
            )
            quarantined = bool(getattr(storage, "quarantined", False))
            storage_ok = bool(storage.success) and quarantined
            results["storage_success"] = storage_ok
            results["quarantined"] = quarantined
            results["publication_success"] = False
            results["processing_stages"]["storage"] = {
                "status": "success" if storage_ok else "failed",
                "storage_success": storage_ok,
                "registry_updated": bool(getattr(storage, "registry_updated", False)),
                "quarantined": quarantined,
            }
            results["storage_locations"] = getattr(storage, "storage_locations", {}) or {}
            if not storage_ok:
                results["errors"].append(
                    "Quarantine retention was not verified; the rejected upload was not considered safely stored."
                )
        except Exception:
            logger.exception("Failed to quarantine rejected dataset %s", results.get("dataset_id"))
            results["storage_success"] = False
            results["quarantined"] = False
            results["publication_success"] = False
            results["processing_stages"]["storage"] = {"status": "failed"}
            results["errors"].append("Quarantine storage failed.")

        # Rejection reports are generated even when processing stops at an
        # early gate. Report failure is recorded separately from quarantine
        # retention and never changes the publication decision.
        try:
            report_payload = {
                "input_acceptance": results["processing_stages"].get("input_acceptance", {}),
                "processing_time": round(time.perf_counter() - pipeline_started_at, 3),
                "validation": results["processing_stages"].get("validation", {}),
                "classification": results["processing_stages"].get("classification", {}),
                "metadata_extraction": results["processing_stages"].get("metadata_extraction", {}),
                "quality_control": qc_payload or {},
                "standardization": results["processing_stages"].get("standardization", {}),
                "enrichment": results["processing_stages"].get("enrichment", {}),
                "transformation": results["processing_stages"].get("transformation", {}),
                "final_validation": validation_payload,
                "rejection_diagnostics": validation_payload["rejection_diagnostics"],
                "publication_status": "REJECTED",
                "storage": results["processing_stages"].get("storage", {}),
                "workflow_triggers": {"status": "skipped", "reason": "Publication rejected."},
            }
            report_result = ReportGenerator().generate_report(
                results.get("dataset_id"), report_payload,
                {"dataset_id": results.get("dataset_id"), "domain": domain_name},
                send_email=False,
            )
            results["reports"] = report_result.get("report_files", {}) or {}
            results["processing_stages"]["report_generation"] = {
                "status": "success" if report_result.get("generation_status") == "SUCCESS" else "failed",
                "generation_status": report_result.get("generation_status", "FAILED"),
                "successful_formats": report_result.get("successful_formats", []),
                "failed_formats": report_result.get("failed_formats", []),
                "errors": report_result.get("report_errors", {}),
            }
            results["reports"], attachment_errors = _attach_rejection_diagnostics_to_reports(
                dataset_id=results.get("dataset_id"),
                report_files=results["reports"],
                final_validation=validation_payload,
                diagnostics=validation_payload["rejection_diagnostics"],
            )
            if attachment_errors:
                results["processing_stages"]["report_generation"]["status"] = "failed"
                results["processing_stages"]["report_generation"]["diagnostics_attachment_errors"] = attachment_errors
        except Exception as report_exc:
            logger.exception("Could not generate rejection reports for %s", results.get("dataset_id"))
            results["processing_stages"]["report_generation"] = {
                "status": "failed", "generation_status": "FAILED",
                "errors": {"report_generation": str(report_exc)},
            }
            results["warnings"].append("Rejection reports could not be generated; quarantine decision remains in metadata.")

        results["failed_stages"] = [
            name for name, detail in results["processing_stages"].items()
            if detail.get("status") in {"failed", "fail", "error", "rejected"}
        ]
        results["success"] = False
        results["processing_duration_seconds"] = round(
            time.perf_counter() - pipeline_started_at, 3
        )
        return results

    try:
        logger.info(f"Starting pipeline processing for: {file_path}")

        # Stage 1: Accept Input
        current_stage = "input_acceptance"
        logger.info("Stage 1: Accepting input...")
        input_result = accept_input(file_path)
        results["processing_stages"]["input_acceptance"] = {
            "status": "success",
            "success": True,
            "job_id": input_result["job_id"],
            "original_filename": os.path.basename(file_path),
            "staged_path": input_result["staging_path"],
            "file_size": input_result["file_size"],
            "file_hash": input_result.get("file_hash", ""),
            "ingestion_timestamp": datetime.utcnow().isoformat() + "Z",
        }

        job_id = input_result["job_id"]
        staged_path = input_result["staging_path"]
        results["dataset_id"] = job_id

        # Stage 2: Validate Format
        current_stage = "validation"
        logger.info("Stage 2: Validating format...")
        is_valid, validation_errors = validate_file_format(staged_path)
        results["processing_stages"]["validation"] = {
            "status": "success" if is_valid else "failed",
            "is_valid": is_valid,
            "errors": validation_errors,
        }

        if not is_valid:
            results["errors"].extend(validation_errors)
            return _stop_and_quarantine(
                "validation",
                "; ".join(str(item) for item in validation_errors) or "Input format validation failed.",
                raw_path=staged_path,
                curated_path=staged_path,
                domain_name="unknown",
            )

        # Stage 3: Classify Dataset
        current_stage = "classification"
        logger.info("Stage 3: Classifying dataset...")
        classification = classify_dataset(staged_path)
        detected_domain = classification.get("primary_domain", "unknown")
        domain = _normalize_domain(metadata.get("domain"), detected_domain)
        classifier_confidence = classification.get(
            "confidence", classification.get("confidence_score", 0)
        )
        results["processing_stages"]["classification"] = {
            "status": "success",
            "domain": domain,
            "detected_domain": detected_domain,
            "confidence": classifier_confidence,
            "confidence_score": classifier_confidence,
            "competing_scores": classification.get(
                "domain_scores", classification.get("scores", {})
            ),
            "reasoning": classification.get("reasoning", []),
            "evidence": classification.get("evidence", {}),
        }

        # Stage 4: Extract Metadata
        current_stage = "metadata_extraction"
        logger.info("Stage 4: Extracting metadata...")
        metadata_extractor = ComprehensiveMetadataExtractor()
        extracted_metadata = metadata_extractor.extract_raw_metadata(
            staged_path, domain
        )
        results["processing_stages"]["metadata_extraction"] = {
            "status": "success",
            "spatial_coverage": (
                extracted_metadata.spatial_coverage.to_dict()
                if extracted_metadata.spatial_coverage
                else {}
            ),
            "temporal_coverage": (
                extracted_metadata.temporal_coverage.to_dict()
                if extracted_metadata.temporal_coverage
                else {}
            ),
            "record_count": extracted_metadata.record_count,
        }

        # Stage 5: Quality Control
        current_stage = "quality_control"
        logger.info("Stage 5: Quality control...")
        qc = DomainSpecificQC()
        qc_result = qc.perform_qc(staged_path, domain)
        results["processing_stages"]["quality_control"] = {
            "status": qc_result.overall_status.lower(),
            "error_flags": len(qc_result.error_flags),
            "warning_flags": len(qc_result.warning_flags),
            "details": qc_result.to_dict(),
        }

        # Add QC warnings to results
        for warning in qc_result.warning_flags:
            results["warnings"].append(f"QC Warning: {warning.message}")

        qc_status = str(getattr(qc_result, "overall_status", "UNKNOWN")).strip().upper()
        if qc_status not in {"PASS", "WARN"}:
            return _stop_and_quarantine(
                "quality_control",
                f"QC status is {qc_status}; standardization and publication are blocked.",
                raw_path=staged_path,
                curated_path=staged_path,
                domain_name=domain,
                qc_payload=qc_result.to_dict(),
            )

        # Stage 6: Standardization
        current_stage = "standardization"
        logger.info("Stage 6: Standardizing data...")
        standardizer = DomainStandardizer()
        std_result = standardizer.standardize(staged_path, domain)
        results["processing_stages"]["standardization"] = {
            "status": "success" if std_result.success else "failed",
            "transformations_count": len(std_result.transformations),
            "output_file": std_result.output_file,
        }

        curated_path = std_result.output_file
        if not std_result.success or not curated_path or not os.path.isfile(curated_path):
            return _stop_and_quarantine(
                "standardization",
                "Standardization failed or did not produce a verified output file.",
                raw_path=staged_path,
                curated_path=staged_path,
                domain_name=domain,
                qc_payload=qc_result.to_dict(),
            )

        # Stage 7: Metadata Enrichment
        current_stage = "enrichment"
        logger.info("Stage 7: Enriching metadata...")
        enrichment_data = {
            "latitude": (
                extracted_metadata.spatial_coverage.lat_min
                if extracted_metadata.spatial_coverage
                else None
            ),
            "longitude": (
                extracted_metadata.spatial_coverage.lon_min
                if extracted_metadata.spatial_coverage
                else None
            ),
            "datetime_utc": (
                extracted_metadata.temporal_coverage.start_time
                if extracted_metadata.temporal_coverage
                else None
            ),
            "scientific_name": metadata.get("species"),
        }
        enrichment_result = metadata_enricher.enrich_metadata(enrichment_data, domain)
        results["processing_stages"]["enrichment"] = {
            "status": "success" if enrichment_result.success else "failed",
            "enrichments_applied": len(enrichment_result.enrichments_applied),
            "spatial_enrichment": bool(enrichment_result.spatial_enrichment),
            "taxonomic_enrichment": bool(enrichment_result.taxonomic_enrichment),
        }
        if not enrichment_result.success:
            return _stop_and_quarantine(
                "enrichment",
                "Metadata enrichment reported failure; downstream processing is blocked.",
                raw_path=staged_path,
                curated_path=curated_path,
                domain_name=domain,
                qc_payload=qc_result.to_dict(),
            )

        # Stage 8: Analysis Transformation
        current_stage = "transformation"
        logger.info("Stage 8: Transforming to analysis-ready...")
        transformer = AnalysisTransformationCoordinator()
        analysis_dir = os.path.join(os.path.dirname(curated_path), "analysis")
        os.makedirs(analysis_dir, exist_ok=True)
        transform_result = transformer.transform_to_analysis_ready(
            curated_path, domain, analysis_dir
        )
        results["processing_stages"]["transformation"] = {
            "status": "success" if transform_result.success else "failed",
            "products_count": len(transform_result.output_files),
            "output_files": list(transform_result.output_files.keys()),
        }
        if not transform_result.success:
            return _stop_and_quarantine(
                "transformation",
                "Analysis transformation reported failure; publication is blocked.",
                raw_path=staged_path,
                curated_path=curated_path,
                domain_name=domain,
                qc_payload=qc_result.to_dict(),
            )

        # Stage 9: Final Validation
        current_stage = "final_validation"
        logger.info("Stage 9: Final validation...")
        temp_metadata = {
            "dataset_id": job_id,
            "domain": domain,
            "title": metadata.get("title", ""),
            "spatial_coverage": (
                extracted_metadata.spatial_coverage.to_dict()
                if extracted_metadata.spatial_coverage
                else {}
            ),
            "temporal_coverage": (
                extracted_metadata.temporal_coverage.to_dict()
                if extracted_metadata.temporal_coverage
                else {}
            ),
            "processing_stages": [
                {
                    "stage": "standardization",
                    "status": "completed" if std_result.success else "failed",
                }
            ],
        }

        temp_metadata_file = os.path.join(analysis_dir, "temp_metadata.json")
        with open(temp_metadata_file, "w", encoding="utf-8") as f:
            json.dump(
                make_json_serializable(temp_metadata),
                f,
                ensure_ascii=False,
                allow_nan=False,
            )

        temp_qc_file = os.path.join(analysis_dir, "temp_qc.json")
        with open(temp_qc_file, "w", encoding="utf-8") as f:
            json.dump(
                make_json_serializable(qc_result.to_dict()),
                f,
                ensure_ascii=False,
                allow_nan=False,
            )

        validator = FinalValidator()
        validation_result = validator.validate_for_publication(
            curated_path, temp_metadata_file, temp_qc_file, domain, job_id
        )
        final_validation_payload = validation_result.to_dict()
        rejection_diagnostics = dict(
            final_validation_payload.get("rejection_diagnostics") or {}
        )
        classification_stage = results["processing_stages"]["classification"]
        rejection_diagnostics.update(
            {
                "detected_domain": classification_stage.get("detected_domain"),
                "effective_domain": domain,
                "qc_domain": getattr(qc_result, "domain", domain),
                "classifier_confidence": classification_stage.get(
                    "confidence_score", 0
                ),
                "competing_scores": classification_stage.get("competing_scores", {}),
                "classification_evidence": classification_stage.get("evidence", {}),
                "validation_timestamp": final_validation_payload.get(
                    "validation_timestamp"
                ),
                "source_artifact_id": job_id,
                "resubmission_guidance": (
                    "Correct the source data or supply the missing required evidence, "
                    "then upload the corrected dataset for a new validation run."
                ),
                "source_records_modified": False,
            }
        )
        final_validation_payload["rejection_diagnostics"] = rejection_diagnostics
        results["final_validation"] = final_validation_payload
        results["rejection_diagnostics"] = rejection_diagnostics
        results["publication_status"] = validation_result.overall_status
        results["publication_approved"] = validation_result.overall_status == "APPROVED"
        if validation_result.overall_status != "APPROVED":
            results["warnings"].append(
                f"Publication was not approved: {validation_result.overall_status}."
            )

        # A REJECTED publication decision does not mean that the validation
        # stage crashed. Keep execution status and scientific approval separate.
        results["processing_stages"]["final_validation"] = {
            "status": "success" if validation_result.overall_status == "APPROVED" else "rejected",
            "execution_status": "completed",
            "approval_status": validation_result.overall_status,
            "critical_issues": len(validation_result.critical_issues),
            "blocking_findings": rejection_diagnostics.get("summary", {}).get(
                "blocking_findings", 0
            ),
        }

        # Persist the authoritative decision and diagnostics with dataset metadata.
        temp_metadata["final_validation"] = final_validation_payload
        temp_metadata["rejection_diagnostics"] = rejection_diagnostics
        temp_metadata["publication_status"] = validation_result.overall_status
        temp_metadata["classification"] = classification_stage
        temp_metadata["quality_control"] = qc_result.to_dict()

        # Stage 10: Data Storage
        current_stage = "storage"
        logger.info("Stage 10: Storing data...")
        storage_manager = DataStorageManager()
        storage_result = storage_manager.store_dataset(
            dataset_id=job_id,
            raw_file_path=file_path,
            curated_file_path=curated_path,
            analysis_artifacts=transform_result.output_files,
            metadata_json=temp_metadata,
            domain=domain,
        )
        results["storage_success"] = bool(storage_result.success)
        results["quarantined"] = bool(getattr(storage_result, "quarantined", False))
        results["publication_success"] = bool(
            validation_result.overall_status == "APPROVED"
            and storage_result.success
            and storage_result.registry_updated
        )
        results["processing_stages"]["storage"] = {
            "status": "success" if storage_result.success else "failed",
            "storage_success": results["storage_success"],
            "quarantined": results["quarantined"],
            "registry_updated": storage_result.registry_updated,
        }

        # Include only locations actually returned by the storage provider.
        results["storage_locations"] = dict(
            getattr(storage_result, "storage_locations", {}) or {}
        )

        # Stage 11: Trigger Workflows only after publication approval.
        # A rejected or conditional dataset remains stored with diagnostics,
        # but is not sent into downstream publication workflows.
        current_stage = "workflow_triggers"
        logger.info("Stage 11: Evaluating workflow triggers...")
        if validation_result.overall_status == "APPROVED" and storage_result.success:
            try:
                workflow_manager = WorkflowTriggerManager()
                workflow_result = workflow_manager.trigger_workflows(
                    job_id,
                    domain,
                    storage_result.curated_bucket_uri or curated_path,
                    temp_metadata,
                )
                results["processing_stages"]["workflow_triggers"] = {
                    "status": "success",
                    "total_triggers": workflow_result.total_triggers,
                    "successful_triggers": workflow_result.successful_triggers,
                }
            except Exception as exc:
                logger.warning("Workflow triggers failed: %s", exc)
                results["processing_stages"]["workflow_triggers"] = {
                    "status": "failed",
                    "error": str(exc),
                }
        else:
            skip_reason = (
                f"Storage stage did not succeed (status={storage_result.success})."
                if not storage_result.success
                else (
                    "Downstream publication workflows were not triggered because "
                    f"final validation status is {validation_result.overall_status}."
                )
            )
            results["processing_stages"]["workflow_triggers"] = {
                "status": "skipped",
                "reason": skip_reason,
            }

        # Stage 12: Generate Reports
        current_stage = "report_generation"
        logger.info("Stage 12: Generating reports...")
        report_generator = ReportGenerator()

        # Prepare pipeline results for report
        pipeline_results_for_report = {
            "input_acceptance": results["processing_stages"]["input_acceptance"],
            "processing_time": round(time.perf_counter() - pipeline_started_at, 3),
            "validation": results["processing_stages"]["validation"],
            "classification": results["processing_stages"]["classification"],
            "metadata_extraction": extracted_metadata.to_dict(),
            "quality_control": results["processing_stages"]["quality_control"][
                "details"
            ],
            "standardization": std_result.to_dict(),
            "enrichment": enrichment_result.to_dict(),
            "transformation": transform_result.to_dict(),
            "final_validation": final_validation_payload,
            "rejection_diagnostics": rejection_diagnostics,
            "publication_status": validation_result.overall_status,
            "storage": storage_result.to_dict(),
            "workflow_triggers": results["processing_stages"]["workflow_triggers"],
        }

        report_result = report_generator.generate_report(
            job_id, pipeline_results_for_report, temp_metadata, send_email=False
        )
        report_generation_status = report_result.get("generation_status", "FAILED")
        successful_formats = report_result.get("successful_formats", [])
        failed_formats = report_result.get("failed_formats", [])
        report_errors = report_result.get("report_errors", {})

        # A report stage is complete only when every required format was written
        # and verified by ReportGenerator.
        results["processing_stages"]["report_generation"] = {
            "status": (
                "success" if report_generation_status == "SUCCESS" else "failed"
            ),
            "generation_status": report_generation_status,
            "successful_formats": successful_formats,
            "failed_formats": failed_formats,
            "report_files": len(successful_formats),
            "errors": report_errors,
        }

        # Attach the authoritative validation decision after report generation.
        results["reports"] = report_result.get("report_files", {})
        results["reports"], diagnostics_attachment_errors = (
            _attach_rejection_diagnostics_to_reports(
                dataset_id=job_id,
                report_files=results["reports"],
                final_validation=final_validation_payload,
                diagnostics=rejection_diagnostics,
            )
        )

        if diagnostics_attachment_errors:
            report_stage = results["processing_stages"]["report_generation"]
            report_stage["status"] = "failed"
            report_stage["diagnostics_attachment_errors"] = (
                diagnostics_attachment_errors
            )
            report_stage["generation_status"] = (
                "PARTIAL_SUCCESS"
                if report_stage.get("successful_formats")
                else "FAILED"
            )

        # Stage 13: Complete
        # A pipeline is successful only when its required processing stages
        # have not explicitly reported failure. Workflow triggers are optional
        # downstream actions and are recorded separately.
        current_stage = "pipeline_completion"
        logger.info("Stage 13: Evaluating pipeline completion...")
        required_stages = (
            "input_acceptance",
            "validation",
            "classification",
            "metadata_extraction",
            "quality_control",
            "standardization",
            "enrichment",
            "transformation",
            "final_validation",
            "storage",
            "report_generation",
        )
        failed_stages = [
            stage
            for stage in required_stages
            if results["processing_stages"].get(stage, {}).get("status")
            in {"failed", "fail", "error", "rejected"}
        ]
        results["failed_stages"] = failed_stages
        results["success"] = not failed_stages
        if failed_stages:
            results["errors"].append(
                "Required pipeline stages failed: " + ", ".join(failed_stages)
            )
        results["processing_duration_seconds"] = round(
            time.perf_counter() - pipeline_started_at, 3
        )

        logger.info(
            "Pipeline processing finished for dataset %s (success=%s, failed_stages=%s)",
            job_id, results["success"], failed_stages
        )

    except Exception as e:
        logger.exception("Pipeline processing failed during stage: %s", current_stage)
        results["errors"].append(
            f"Processing error during {current_stage}: {str(e)}"
        )
        results["failed_stages"] = list(
            dict.fromkeys(results.get("failed_stages", []) + [current_stage])
        )
        results["success"] = False

    finally:
        for temporary_file in (temp_metadata_file, temp_qc_file):
            if temporary_file:
                try:
                    os.unlink(temporary_file)
                except FileNotFoundError:
                    pass
                except OSError as cleanup_error:
                    logger.warning(
                        "Could not remove temporary pipeline file %s: %s",
                        temporary_file,
                        cleanup_error,
                    )

    if "processing_duration_seconds" not in results:
        results["processing_duration_seconds"] = round(
            time.perf_counter() - pipeline_started_at, 3
        )
    return results


# API Routes


@app.route("/", methods=["GET"])
def index():
    """API documentation and status"""
    return jsonify(
        {
            "service": "CMLRE Ocean Data Pipeline API",
            "version": "1.0",
            "status": "operational",
            "storage_provider": "google_drive",
            "external_registration": "deferred",
            "endpoints": {
                "POST /api/upload": "Upload and process dataset",
                "GET /api/datasets": "List all datasets",
                "GET /api/datasets/{id}": "Get dataset details",
                "GET /api/datasets/{id}/download/{type}": "Download dataset files",
                "GET /api/datasets/{id}/report/{format}": "Get processing reports",
                "GET /api/datasets/{id}/rejection-reasons": "Get structured validation findings",
                "GET /api/datasets/{id}/registration": "Get dataset registration status",
                "GET /api/registrations": "List all registered datasets",
                "GET /api/registrations/monitor": "Get registration monitoring report",
                "POST /api/datasets/{id}/registration/retry": "Retry dataset registration",
                "GET /api/health": "Health check",
            },
            "supported_formats": list(ALLOWED_EXTENSIONS),
            "max_file_size_mb": MAX_FILE_SIZE // (1024 * 1024),
        }
    )


@app.route("/api/health", methods=["GET"])
def health_check():
    """Health check endpoint"""
    health_data = {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "pipeline_components": {
            "input_acceptance": True,
            "validation": True,
            "classification": True,
            "quality_control": True,
            "standardization": True,
            "enrichment": True,
            "transformation": True,
            "storage": True,
            "reporting": True,
        },
    }

    # Add registration health information
    try:
        from ocean_etl.registration_config import (
            is_registration_enabled,
            get_registration_config,
        )
        from ocean_etl.dataset_registration import list_registered_datasets

        config = get_registration_config()
        registered_datasets = list_registered_datasets()

        # Calculate registration statistics
        total_registered = len(registered_datasets)
        successful_registrations = sum(
            1 for d in registered_datasets if d.get("success", False)
        )
        failed_registrations = total_registered - successful_registrations

        # Test API connectivity if registration is enabled
        api_connectivity = False
        if is_registration_enabled():
            try:
                from ocean_etl.registration_api_client import RegistrationApiClient

                client = RegistrationApiClient()
                try:
                    api_connectivity = client.test_connection()
                finally:
                    client.close()
            except Exception:
                api_connectivity = False

        health_data["dataset_registration"] = {
            "enabled": is_registration_enabled(),
            "api_url": config.api_url if config.api_url else None,
            "das_endpoint": config.das_endpoint,
            "api_connectivity": api_connectivity,
            "statistics": {
                "total_registered": total_registered,
                "successful": successful_registrations,
                "failed": failed_registrations,
                "success_rate": (
                    (successful_registrations / total_registered * 100)
                    if total_registered > 0
                    else 0
                ),
            },
        }

    except Exception as e:
        logger.error(f"Failed to get registration health info: {e}")
        health_data["dataset_registration"] = {
            "enabled": False,
            "status": "unavailable",
        }

    return jsonify(health_data)


@app.route("/api/upload", methods=["POST"])
def upload_dataset():
    """Upload, process, and store a dataset in Google Drive.

    External CMLRE dataset registration and DAS/presigned-URL generation are
    intentionally deferred. They will be reconnected after the Drive ingestion
    workflow and its access-control contract are verified.
    """
    request_started_at = time.perf_counter()
    file_path = None

    try:
        if "file" not in request.files:
            return jsonify({"success": False, "error": "No file provided"}), 400

        file = request.files["file"]
        if not file.filename:
            return jsonify({"success": False, "error": "No file selected"}), 400

        if not allowed_file(file.filename):
            return (
                jsonify(
                    {
                        "success": False,
                        "error": "File type not supported",
                        "supported_formats": sorted(ALLOWED_EXTENSIONS),
                    }
                ),
                400,
            )

        metadata = {
            "title": request.form.get("title", ""),
            "description": request.form.get("description", ""),
            "domain": request.form.get("domain", ""),
            "contact_email": request.form.get("contact_email", ""),
            "species": request.form.get("species", ""),
            "location": request.form.get("location", ""),
            "collection_date": request.form.get("collection_date", ""),
        }

        filename = secure_filename(file.filename)
        if not filename:
            return jsonify({"success": False, "error": "Invalid filename"}), 400

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        safe_filename = f"{timestamp}_{filename}"
        file_path = os.path.join(UPLOAD_FOLDER, safe_filename)
        file.save(file_path)

        logger.info("File uploaded to temporary staging: %s", file_path)

        # Run the existing ETL stages. The pipeline implementation and
        # DataStorageManager remain unchanged by this storage-provider switch.
        results = process_complete_pipeline(file_path, metadata)
        pipeline_success = bool(results.get("success"))
        results["pipeline_success"] = pipeline_success

        # Upload outputs to the user's Google Drive only after the local
        # pipeline has completed successfully.
        if pipeline_success and results.get("dataset_id"):
            drive_started_at = time.perf_counter()
            try:
                from gdrive_uploader import upload_after_pipeline_completion

                upload_result = upload_after_pipeline_completion(results["dataset_id"])
                summary = upload_result.get("summary") or {}
                uploaded = int(summary.get("ok", 0) or 0)
                upload_errors = int(summary.get("error", 0) or 0)
                missing = int(summary.get("missing", 0) or 0)

                if uploaded > 0 and upload_errors == 0 and missing == 0:
                    drive_status = "completed"
                elif uploaded > 0:
                    drive_status = "partial"
                else:
                    drive_status = "failed"

                results["drive_upload"] = {
                    "storage": upload_result.get("storage", "google_drive"),
                    "status": drive_status,
                    "files_uploaded": uploaded,
                    "upload_errors": upload_errors,
                    "missing_files": missing,
                    "files": upload_result.get("files", []),
                    "message": upload_result.get("message"),
                }
                logger.info(
                    "Google Drive upload for %s: status=%s, ok=%d, error=%d, missing=%d",
                    results["dataset_id"],
                    drive_status,
                    uploaded,
                    upload_errors,
                    missing,
                )

            except Exception as exc:
                logger.exception(
                    "Google Drive upload failed for dataset %s", results["dataset_id"]
                )
                results["drive_upload"] = {
                    "storage": "google_drive",
                    "status": "failed",
                    "files_uploaded": 0,
                    "upload_errors": 1,
                    "missing_files": 0,
                    "error": str(exc),
                }

            results["drive_upload"]["duration_seconds"] = round(
                time.perf_counter() - drive_started_at, 3
            )
        elif pipeline_success:
            results["drive_upload"] = {
                "storage": "google_drive",
                "status": "failed",
                "files_uploaded": 0,
                "upload_errors": 1,
                "missing_files": 0,
                "error": "Pipeline returned success without a dataset_id",
            }

        # Registration is intentionally NOT called during ingestion.
        # TODO(external-registration): adapt file discovery to the
        # *_gdrive_upload.json log format and confirm whether the external
        # CMLRE API/DAS accepts Drive-backed downloads or requires another
        # authenticated download/signing service.
        # TODO(role-based-access): enforce Supabase roles in the backend
        # before issuing time-limited download links to scientists.
        results["dataset_registration"] = {
            "enabled": False,
            "status": "deferred",
            "message": "External dataset registration and DAS URL generation are deferred.",
        }

        drive_complete = results.get("drive_upload", {}).get("status") == "completed"
        ingestion_success = pipeline_success and drive_complete
        results["success"] = ingestion_success
        results["ingestion_duration_seconds"] = round(
            time.perf_counter() - request_started_at, 3
        )

        response_data = make_json_serializable(
            {
                "success": ingestion_success,
                "pipeline_success": pipeline_success,
                "message": (
                    (
                        "Dataset processed and stored, but publication validation "
                        f"status is {results.get('publication_status', 'UNKNOWN')}"
                    )
                    if ingestion_success
                    and results.get("publication_status") != "APPROVED"
                    else (
                        "Dataset processed and uploaded to Google Drive successfully"
                        if ingestion_success
                        else (
                            "ETL processing completed but Google Drive upload was incomplete"
                            if pipeline_success
                            else "Dataset processing failed"
                        )
                    )
                ),
                "dataset_id": results.get("dataset_id"),
                "processing_stages": results.get("processing_stages", {}),
                "storage_locations": results.get("storage_locations", {}),
                "storage_success": results.get("storage_success", False),
                "quarantined": results.get("quarantined", False),
                "publication_success": results.get("publication_success", False),
                "reports": results.get("reports", {}),
                "publication_status": results.get("publication_status", "UNKNOWN"),
                "publication_approved": results.get("publication_approved", False),
                "final_validation": results.get("final_validation", {}),
                "rejection_diagnostics": results.get("rejection_diagnostics", {}),
                "warnings": results.get("warnings", []),
                "errors": results.get("errors", []),
                "drive_upload": results.get("drive_upload", {}),
                # Temporary compatibility alias. Remove after confirming the
                # frontend has switched from response.s3_upload to response.drive_upload.
                "s3_upload": results.get("drive_upload", {}),
                "dataset_registration": results["dataset_registration"],
                "metrics": {
                    "processing_duration_seconds": results.get(
                        "processing_duration_seconds"
                    ),
                    "drive_upload_duration_seconds": results.get(
                        "drive_upload", {}
                    ).get("duration_seconds"),
                    "total_ingestion_duration_seconds": results.get(
                        "ingestion_duration_seconds"
                    ),
                },
            }
        )

        if ingestion_success:
            return jsonify(response_data), 200
        if pipeline_success:
            # ETL succeeded, but final ingestion is incomplete because Drive
            # storage did not complete. The response keeps both facts explicit.
            return jsonify(response_data), 502
        return jsonify(response_data), 400

    except Exception as exc:
        logger.exception("Upload endpoint error")
        return jsonify({"success": False, "error": "Internal server error"}), 500

    finally:
        # Always remove the temporary HTTP upload copy. The ETL's own
        # raw_bucket/local storage is managed independently by DataStorageManager.
        if file_path and os.path.exists(file_path):
            try:
                os.unlink(file_path)
            except OSError:
                logger.warning("Could not remove temporary upload file: %s", file_path)


@app.route("/api/datasets", methods=["GET"])
def list_datasets():
    """List all processed datasets"""
    try:
        storage_manager = DataStorageManager()
        datasets = storage_manager.list_datasets()

        # Add query parameters for filtering
        domain = request.args.get("domain")
        limit = request.args.get("limit", type=int)

        if domain:
            datasets = [d for d in datasets if d.get("domain") == domain]

        if limit is not None:
            if limit < 1 or limit > 1000:
                return jsonify({"error": "Limit must be between 1 and 1000"}), 400
            datasets = datasets[:limit]

        return jsonify({"datasets": datasets, "total_count": len(datasets)})

    except Exception as e:
        logger.error(f"List datasets error: {e}")
        return jsonify({"error": "Internal server error"}), 500


@app.route("/api/datasets/<dataset_id>", methods=["GET"])
def get_dataset_details(dataset_id):
    """Get detailed information about a specific dataset"""
    safe_id = _validate_dataset_id(dataset_id)
    if safe_id is None:
        return jsonify({"error": "Invalid dataset identifier"}), 400
    try:
        storage_manager = DataStorageManager()
        dataset_info = storage_manager.get_dataset_info(safe_id)

        if not dataset_info:
            return jsonify({"error": "Dataset not found"}), 404

        report_data = _load_report_json(dataset_id)
        if report_data:
            diagnostics = report_data.get("rejection_diagnostics")
            if isinstance(diagnostics, dict):
                dataset_info["rejection_diagnostics"] = diagnostics
                dataset_info["publication_status"] = report_data.get(
                    "publication_status", diagnostics.get("decision")
                )

        return jsonify(make_json_serializable(dataset_info))

    except Exception as e:
        logger.error(f"Get dataset details error: {e}")
        return jsonify({"error": "Internal server error"}), 500


@app.route("/api/datasets/<dataset_id>/download/<file_type>", methods=["GET"])
def download_dataset_file(dataset_id, file_type):
    """Download dataset files (raw, curated, analysis, metadata)"""
    safe_id = _validate_dataset_id(dataset_id)
    if safe_id is None:
        return jsonify({"error": "Invalid dataset identifier"}), 400
    try:
        storage_manager = DataStorageManager()
        dataset_info = storage_manager.get_dataset_info(safe_id)

        if not dataset_info:
            return jsonify({"error": "Dataset not found"}), 404

        storage_locations = dataset_info.get("storage_locations", {})

        if file_type not in storage_locations:
            return (
                jsonify(
                    {
                        "error": f"File type not available",
                        "available_types": list(storage_locations.keys()),
                    }
                ),
                404,
            )

        file_uri = storage_locations[file_type]
        if not isinstance(file_uri, str) or not file_uri.startswith("file://"):
            return jsonify({"error": "File location not accessible"}), 400

        file_path = file_uri[len("file://") :]
        if os.path.isfile(file_path):
            return send_file(file_path, as_attachment=True)
        return jsonify({"error": "File not found on disk"}), 404

    except Exception as e:
        logger.error(f"Download file error: {e}")
        return jsonify({"error": "Internal server error"}), 500


@app.route("/api/datasets/<dataset_id>/rejection-reasons", methods=["GET"])
def get_dataset_rejection_reasons(dataset_id):
    """Return structured validation reasons and non-blocking findings."""
    safe_id = _validate_dataset_id(dataset_id)
    if safe_id is None:
        return jsonify({"error": "Invalid dataset identifier"}), 400
    try:
        report_data = _load_report_json(safe_id)
        if not report_data:
            return (
                jsonify(
                    {"error": "Validation report not found", "dataset_id": dataset_id}
                ),
                404,
            )

        diagnostics = report_data.get("rejection_diagnostics")
        if not isinstance(diagnostics, dict):
            final_validation = report_data.get("final_validation") or {}
            if not isinstance(final_validation, dict):
                final_validation = {}
            stages = report_data.get("processing_stages") or {}
            if isinstance(stages, dict):
                final_validation = stages.get("final_validation") or final_validation
            diagnostics = (
                final_validation.get("rejection_diagnostics")
                if isinstance(final_validation, dict)
                else None
            )

        if not isinstance(diagnostics, dict):
            return (
                jsonify(
                    {
                        "error": "This dataset report does not contain rejection diagnostics yet",
                        "dataset_id": dataset_id,
                        "publication_status": report_data.get("publication_status"),
                    }
                ),
                404,
            )

        return jsonify(diagnostics), 200

    except Exception as exc:
        logger.exception(
            "Could not retrieve rejection diagnostics for dataset %s", dataset_id
        )
        return jsonify({"error": "Internal server error"}), 500


@app.route("/api/datasets/<dataset_id>/report/<format>", methods=["GET"])
def get_dataset_report(dataset_id, format):
    """Get processing reports (html, json, text)"""
    try:
        # Resolve report paths using a sanitized dataset identifier.
        safe_dataset_id = _validate_dataset_id(dataset_id)
        if safe_dataset_id is None:
            return jsonify({"error": "Invalid dataset identifier"}), 400

        report_files = {
            "html": os.path.join("pipeline_reports", f"{safe_dataset_id}_report.html"),
            "json": os.path.join("pipeline_reports", f"{safe_dataset_id}_report.json"),
            "text": os.path.join("pipeline_reports", f"{safe_dataset_id}_summary.txt"),
        }

        if format not in report_files:
            return (
                jsonify(
                    {
                        "error": f"Report format not available",
                        "available_formats": list(report_files.keys()),
                    }
                ),
                404,
            )

        report_path = report_files[format]

        if os.path.exists(report_path):
            if format == "json":
                with open(report_path, "r", encoding="utf-8") as f:
                    report_data = json.load(f)
                return jsonify(make_json_serializable(report_data))
            else:
                return send_file(report_path, as_attachment=False)
        else:
            return jsonify({"error": "Report not found"}), 404

    except Exception as e:
        logger.error(f"Get report error: {e}")
        return jsonify({"error": "Internal server error"}), 500


@app.route("/api/datasets/<dataset_id>/registration", methods=["GET"])
def get_dataset_registration_status(dataset_id):
    """Get dataset registration status"""
    safe_id = _validate_dataset_id(dataset_id)
    if safe_id is None:
        return jsonify({"error": "Invalid dataset identifier"}), 400
    try:
        from ocean_etl.dataset_registration import get_registration_status

        registration_status = get_registration_status(safe_id)

        if registration_status:
            return jsonify(registration_status)
        else:
            return jsonify({"error": "Registration status not found"}), 404

    except Exception as e:
        logger.error(f"Get registration status error: {e}")
        return jsonify({"error": "Internal server error"}), 500


@app.route("/api/registrations", methods=["GET"])
def list_registered_datasets():
    """List all registered datasets"""
    try:
        from ocean_etl.dataset_registration import list_registered_datasets

        registered_datasets = list_registered_datasets()

        return jsonify(
            {
                "registered_datasets": registered_datasets,
                "total_count": len(registered_datasets),
            }
        )

    except Exception as e:
        logger.error(f"List registered datasets error: {e}")
        return jsonify({"error": "Internal server error"}), 500


@app.route("/api/registrations/monitor", methods=["GET"])
def get_registration_monitoring():
    """Get registration monitoring report"""
    try:
        from ocean_etl.registration_monitor import get_registration_monitoring_report

        # Get days parameter from query string
        days = request.args.get("days", default=30, type=int)

        # Validate days parameter
        if days < 1 or days > 365:
            return jsonify({"error": "Days parameter must be between 1 and 365"}), 400

        report = get_registration_monitoring_report(days)

        return jsonify(report)

    except Exception as e:
        logger.error(f"Registration monitoring error: {e}")
        return jsonify({"error": "Internal server error"}), 500


@app.route("/api/datasets/<dataset_id>/registration/retry", methods=["POST"])
def retry_dataset_registration(dataset_id):
    """Placeholder until the external registration contract is migrated.

    TODO(external-registration): update file discovery, URL generation and
    payload construction for Google Drive, then restore this manual retry.
    """
    safe_id = _validate_dataset_id(dataset_id)
    if safe_id is None:
        return jsonify({"error": "Invalid dataset identifier"}), 400
    logger.info(
        "Registration retry requested for %s, but integration is deferred", safe_id
    )
    return (
        jsonify(
            {
                "success": False,
                "status": "deferred",
                "message": (
                    "External dataset registration is temporarily deferred while "
                    "Google Drive ingestion is being completed."
                ),
            }
        ),
        501,
    )


@app.route("/api/datasets/<dataset_id>", methods=["DELETE"])
def delete_dataset(dataset_id):
    """Delete a dataset and all associated files"""
    safe_id = _validate_dataset_id(dataset_id)
    if safe_id is None:
        return jsonify({"error": "Invalid dataset identifier"}), 400
    try:
        storage_manager = DataStorageManager()
        success = storage_manager.delete_dataset(safe_id)

        if success:
            return jsonify({"message": "Dataset deleted successfully"})
        else:
            return jsonify({"error": "Dataset not found or deletion failed"}), 404

    except Exception as e:
        logger.error(f"Delete dataset error: {e}")
        return jsonify({"error": "Internal server error"}), 500


# Error handlers
@app.errorhandler(413)
def too_large(e):
    return (
        jsonify(
            {"error": "File too large", "max_size_mb": MAX_FILE_SIZE // (1024 * 1024)}
        ),
        413,
    )


@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Endpoint not found"}), 404


@app.errorhandler(500)
def internal_error(e):
    return jsonify({"error": "Internal server error"}), 500


if __name__ == "__main__":
    print("🌊 CMLRE Ocean Data Pipeline API")
    print("=" * 50)
    print("🚀 Starting API server...")
    print("📡 Endpoints available:")
    print("   • POST /api/upload - Upload and process datasets")
    print("   • GET /api/datasets - List all datasets")
    print("   • GET /api/datasets/{id} - Get dataset details")
    print("   • GET /api/datasets/{id}/download/{type} - Download files")
    print("   • GET /api/datasets/{id}/report/{format} - Get reports")
    print("   • GET /api/datasets/{id}/rejection-reasons - Get validation findings")
    print("   • GET /api/health - Health check")
    print("🌐 Access: http://localhost:5001")
    print("📚 Documentation: http://localhost:5001")

    debug_enabled = os.getenv("FLASK_DEBUG", "0").strip().lower() in {
        "1", "true", "yes"
    }
    host = os.getenv("FLASK_HOST", "127.0.0.1")
    port = int(os.getenv("FLASK_PORT", "5001"))
    app.run(host=host, port=port, debug=debug_enabled)
