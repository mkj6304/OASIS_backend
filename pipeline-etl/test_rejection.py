
from packages.ocean_etl.rejection_diagnostics import (
    build_validation_diagnostics
)


def test_blocking_qc_error_is_explained():
    validation = {
        "overall_status": "REJECTED",
        "critical_issues": [
            "Blocking QC errors found: MISSING_FISHERIES_MEASURE"
        ],
        "warnings": [],
        "blocking_qc_flag_ids": [
            "MISSING_FISHERIES_MEASURE"
        ]
    }

    qc = {
        "error_flags": [
            {
                "flag_id": "MISSING_FISHERIES_MEASURE",
                "severity": "ERROR",
                "category": "schema",
                "message": "No recognised fisheries measurement found.",
                "affected_records": [],
                "suggested_action": "Provide a fisheries measurement."
            }
        ],
        "warning_flags": []
    }

    result = build_validation_diagnostics(
        dataset_id="test-001",
        domain="fisheries",
        validation_result=validation,
        qc_results=qc
    )

    assert result["decision"] == "REJECTED"
    assert result["summary"]["blocking_findings"] >= 1

    reasons = result["rejection_reasons"]

    assert any(
        item["rule_id"] == "MISSING_FISHERIES_MEASURE"
        for item in reasons
    )


def test_warning_does_not_become_rejection():
    validation = {
        "overall_status": "CONDITIONAL",
        "critical_issues": [],
        "warnings": ["Review optional metadata"],
        "blocking_qc_flag_ids": []
    }

    qc = {
        "error_flags": [],
        "warning_flags": [
            {
                "flag_id": "HIGH_COLUMN_MISSINGNESS",
                "severity": "WARN",
                "category": "completeness",
                "message": "Some columns have high missingness.",
                "affected_records": [],
                "suggested_action": "Review column coverage."
            }
        ]
    }

    result = build_validation_diagnostics(
        dataset_id="test-002",
        domain="oceanographic",
        validation_result=validation,
        qc_results=qc
    )

    assert result["decision"] == "CONDITIONAL"
    assert result["summary"]["blocking_findings"] == 0
    assert result["summary"]["warning_findings"] >= 1


if __name__ == "__main__":
    test_blocking_qc_error_is_explained()
    test_warning_does_not_become_rejection()
    print("All rejection diagnostics tests passed.")
