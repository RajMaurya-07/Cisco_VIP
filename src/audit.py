import os
import json
import hashlib
from datetime import datetime, timezone
from typing import List, Dict, Any, Tuple
from src.classifier import categorize_semantic_fault

AUDIT_LOG_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs", "audit_log.json")
GENESIS_HASH = "0000000000000000000000000000000000000000000000000000000000000000"

def compute_record_hash(prev_hash: str, timestamp: str, case_id: str, human_action: str, final_diagnosis: str) -> str:
    """
    Computes a cryptographic SHA-256 hash for an audit log entry.
    Ensures tamper-resistance and hash-chain integrity verification.
    """
    raw_payload = f"{prev_hash}|{timestamp}|{case_id}|{human_action.upper()}|{final_diagnosis.strip()}"
    return hashlib.sha256(raw_payload.encode("utf-8")).hexdigest()

def ensure_audit_log_exists():
    """Ensures the logs directory and audit_log.json exist."""
    log_dir = os.path.dirname(AUDIT_LOG_PATH)
    os.makedirs(log_dir, exist_ok=True)
    
    if not os.path.exists(AUDIT_LOG_PATH):
        with open(AUDIT_LOG_PATH, "w", encoding="utf-8") as f:
            json.dump([], f, indent=2)

def load_audit_logs() -> List[Dict[str, Any]]:
    """Loads all recorded audit log entries."""
    ensure_audit_log_exists()
    try:
        with open(AUDIT_LOG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return []

def verify_audit_log_integrity() -> Tuple[bool, str]:
    """
    Verifies the cryptographic SHA-256 hash chain integrity of the audit log.
    Returns (Is_Valid: bool, Message: str).
    """
    logs = load_audit_logs()
    if not logs:
        return (True, "Audit log is empty. Chain integrity valid.")

    expected_prev_hash = GENESIS_HASH

    for idx, entry in enumerate(logs):
        stored_prev = entry.get("previous_hash", "")
        stored_hash = entry.get("record_hash", "")

        if stored_prev != expected_prev_hash:
            return (False, f"Tamper Alert: Previous hash mismatch at record index {idx} (Case {entry.get('case_id')}).")

        recalculated = compute_record_hash(
            prev_hash=stored_prev,
            timestamp=entry.get("timestamp", ""),
            case_id=entry.get("case_id", ""),
            human_action=entry.get("human_action", ""),
            final_diagnosis=entry.get("human_final_diagnosis", "")
        )

        if recalculated != stored_hash:
            return (False, f"Tamper Alert: Content hash signature failure at record index {idx} (Case {entry.get('case_id')}).")

        expected_prev_hash = stored_hash

    return (True, f"Hash Chain Verified: {len(logs)} records cryptographically secured.")

def record_human_review(
    case_id: str,
    ai_diagnosis: str,
    ai_confidence: float,
    human_action: str,  # ACCEPTED, EDITED, REJECTED
    human_final_diagnosis: str,
    reason: str,
    expected_fault: str
) -> Dict[str, Any]:
    """
    Appends a tamper-resistant hash-chained human review entry to the audit log.
    Calculates semantic fault category agreement.
    """
    ensure_audit_log_exists()
    logs = load_audit_logs()

    # Determine previous hash in chain
    prev_hash = logs[-1].get("record_hash", GENESIS_HASH) if logs else GENESIS_HASH
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # Semantic agreement evaluation
    expected_category = categorize_semantic_fault(expected_fault)
    ai_category = categorize_semantic_fault(ai_diagnosis)
    human_category = categorize_semantic_fault(human_final_diagnosis)

    # Agreement is True if human ACCEPTED or if AI category matches expected fault category
    agreement = (human_action.upper() == "ACCEPTED") or (ai_category == expected_category)

    record_hash = compute_record_hash(
        prev_hash=prev_hash,
        timestamp=timestamp,
        case_id=case_id,
        human_action=human_action,
        final_diagnosis=human_final_diagnosis
    )

    entry = {
        "timestamp": timestamp,
        "case_id": case_id,
        "ai_diagnosis": ai_diagnosis,
        "ai_confidence": round(ai_confidence, 2),
        "human_action": human_action.upper(),
        "human_final_diagnosis": human_final_diagnosis,
        "reason": reason,
        "expected_fault": expected_fault,
        "expected_category": expected_category,
        "ai_category": ai_category,
        "human_category": human_category,
        "agreement": agreement,
        "previous_hash": prev_hash,
        "record_hash": record_hash
    }

    logs.append(entry)

    with open(AUDIT_LOG_PATH, "w", encoding="utf-8") as f:
        json.dump(logs, f, indent=2)

    return entry

def compute_audit_metrics() -> Dict[str, Any]:
    """
    Computes overall audit statistics for the dashboard analytics view based on real human reviews.
    Excludes test records (case_id starting with 'NET-TEST-').
    """
    raw_logs = load_audit_logs()
    
    # Filter out test records
    logs = [log for log in raw_logs if not str(log.get("case_id", "")).startswith("NET-TEST-")]
    total_reviews = len(logs)
    
    if total_reviews == 0:
        return {
            "total_reviews": 0,
            "accepted_count": 0,
            "edited_count": 0,
            "rejected_count": 0,
            "agreement_rate": 0.0,
            "human_correction_rate": 0.0,
            "avg_ai_confidence": 0.0
        }

    accepted = sum(1 for log in logs if log.get("human_action") == "ACCEPTED")
    edited = sum(1 for log in logs if log.get("human_action") == "EDITED")
    rejected = sum(1 for log in logs if log.get("human_action") == "REJECTED")

    agreed = sum(1 for log in logs if log.get("agreement") is True)
    agreement_rate = round((agreed / total_reviews) * 100, 1)
    correction_rate = round(((edited + rejected) / total_reviews) * 100, 1)

    avg_conf = round(sum(log.get("ai_confidence", 0.0) for log in logs) / total_reviews, 2)

    return {
        "total_reviews": total_reviews,
        "accepted_count": accepted,
        "edited_count": edited,
        "rejected_count": rejected,
        "agreement_rate": agreement_rate,
        "human_correction_rate": correction_rate,
        "avg_ai_confidence": avg_conf
    }
