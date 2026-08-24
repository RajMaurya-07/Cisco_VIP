import pytest
import os
import sys
import json

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.audit import record_human_review, compute_audit_metrics, load_audit_logs, verify_audit_log_integrity, AUDIT_LOG_PATH

def test_record_human_review():
    entry = record_human_review(
        case_id="NET-TEST-001",
        ai_diagnosis="Sub-interface administratively down",
        ai_confidence=0.9,
        human_action="ACCEPTED",
        human_final_diagnosis="Sub-interface administratively down",
        reason="Verified evidence",
        expected_fault="Sub-interface administratively down"
    )
    assert entry["case_id"] == "NET-TEST-001"
    assert entry["human_action"] == "ACCEPTED"
    assert entry["agreement"] is True
    assert "record_hash" in entry
    assert "previous_hash" in entry

def test_verify_audit_log_integrity():
    # Write a properly hash-chained entry first, then verify
    record_human_review(
        case_id="NET-TEST-INTEGRITY",
        ai_diagnosis="Test diagnosis for hash chain",
        ai_confidence=0.85,
        human_action="ACCEPTED",
        human_final_diagnosis="Test diagnosis for hash chain",
        reason="Integrity test entry",
        expected_fault="Test diagnosis for hash chain"
    )
    is_valid, msg = verify_audit_log_integrity()
    assert is_valid is True

def test_compute_audit_metrics():
    metrics = compute_audit_metrics()
    assert "total_reviews" in metrics
    assert "agreement_rate" in metrics
    assert "human_correction_rate" in metrics
    assert metrics["total_reviews"] >= 0
