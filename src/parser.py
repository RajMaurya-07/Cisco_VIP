import json
import re
from typing import Dict, Any, List

DEFAULT_DIAGNOSIS_SCHEMA = {
    "root_cause": "Unknown network fault",
    "osi_layer": "Unknown",
    "confidence": 0.5,
    "evidence": [],
    "alternative_hypotheses": [],
    "next_command": "show running-config",
    "next_command_reason": "Inspect overall device configuration for anomalies.",
    "fix_steps": ["Inspect device interface and protocol configurations."],
    "verification_command": "show ip interface brief",
    "uncertainties": ["Limited evidence provided in initial show output."]
}

def parse_llm_response(raw_text: str) -> Dict[str, Any]:
    """
    Parses and sanitizes LLM output into a strict structured diagnosis dictionary.
    Handles markdown code blocks, partial JSON, and missing fields gracefully.
    """
    cleaned_text = raw_text.strip()
    
    # Strip markdown code blocks if present
    json_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", cleaned_text, re.DOTALL)
    if json_match:
        cleaned_text = json_match.group(1).strip()
    else:
        # Try finding raw JSON object between braces
        brace_match = re.search(r"(\{.*\})", cleaned_text, re.DOTALL)
        if brace_match:
            cleaned_text = brace_match.group(1).strip()

    try:
        parsed = json.loads(cleaned_text)
    except Exception as e:
        # Return fallback with error note in uncertainties
        fallback = DEFAULT_DIAGNOSIS_SCHEMA.copy()
        fallback["uncertainties"] = [f"Failed to parse raw LLM JSON output: {str(e)}", "Raw response stored for review."]
        fallback["raw_llm_output"] = raw_text
        return fallback

    if not isinstance(parsed, dict):
        fallback = DEFAULT_DIAGNOSIS_SCHEMA.copy()
        fallback["uncertainties"] = ["LLM response was not a JSON object."]
        return fallback

    # Enforce and sanitize fields
    result = {}
    result["root_cause"] = str(parsed.get("root_cause", DEFAULT_DIAGNOSIS_SCHEMA["root_cause"]))
    result["osi_layer"] = str(parsed.get("osi_layer", DEFAULT_DIAGNOSIS_SCHEMA["osi_layer"]))
    
    # Clamp confidence
    try:
        conf = float(parsed.get("confidence", 0.5))
        result["confidence"] = max(0.0, min(1.0, conf))
    except (ValueError, TypeError):
        result["confidence"] = 0.5

    # Evidence list
    raw_ev = parsed.get("evidence", [])
    if isinstance(raw_ev, list):
        result["evidence"] = [str(item) for item in raw_ev if item]
    elif isinstance(raw_ev, str):
        result["evidence"] = [raw_ev]
    else:
        result["evidence"] = []

    # Alternative hypotheses
    raw_alt = parsed.get("alternative_hypotheses", [])
    sanitized_alt = []
    if isinstance(raw_alt, list):
        for item in raw_alt:
            if isinstance(item, dict):
                try:
                    c_val = max(0.0, min(1.0, float(item.get("confidence", 0.3))))
                except (ValueError, TypeError):
                    c_val = 0.3
                sanitized_alt.append({
                    "cause": str(item.get("cause", "Alternative Cause")),
                    "confidence": c_val,
                    "reason": str(item.get("reason", "No specific rationale provided."))
                })
    result["alternative_hypotheses"] = sanitized_alt

    result["next_command"] = str(parsed.get("next_command", DEFAULT_DIAGNOSIS_SCHEMA["next_command"]))
    result["next_command_reason"] = str(parsed.get("next_command_reason", DEFAULT_DIAGNOSIS_SCHEMA["next_command_reason"]))
    
    # Fix steps list
    raw_fix = parsed.get("fix_steps", [])
    if isinstance(raw_fix, list):
        result["fix_steps"] = [str(step) for step in raw_fix if step]
    elif isinstance(raw_fix, str):
        result["fix_steps"] = [raw_fix]
    else:
        result["fix_steps"] = DEFAULT_DIAGNOSIS_SCHEMA["fix_steps"]

    result["verification_command"] = str(parsed.get("verification_command", DEFAULT_DIAGNOSIS_SCHEMA["verification_command"]))
    
    # Uncertainties list
    raw_unc = parsed.get("uncertainties", [])
    if isinstance(raw_unc, list):
        result["uncertainties"] = [str(u) for u in raw_unc if u]
    elif isinstance(raw_unc, str):
        result["uncertainties"] = [raw_unc]
    else:
        result["uncertainties"] = []

    return result
