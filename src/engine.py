from typing import Dict, Any, List
from src.checker import run_all_checks
from src.llm import query_gemini_diagnose
from src.classifier import (
    classify_command_safety,
    categorize_semantic_fault,
    map_concept_to_osi_layer,
    evaluate_evidence_strength,
    generate_verification_command
)

def calculate_diagnostic_score(next_command: str, root_cause: str, alternatives: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Computes a transparent utility score for the recommended next diagnostic command.
    Utility Score = Diagnostic Value (0-5) + Hypothesis Discrimination (0-3) + Evidence Relevance (0-3) - Execution Risk Penalty (0-2)
    """
    cmd = next_command.lower().strip()
    safety_info = classify_command_safety(next_command)
    
    # 1. Base Diagnostic Value (0 - 5)
    if cmd.startswith("show interface") or cmd.startswith("show ip interface"):
        diag_value = 5
    elif cmd.startswith("show ip route") or cmd.startswith("show ip ospf") or cmd.startswith("show access-lists"):
        diag_value = 4
    elif cmd.startswith("show ip dhcp") or cmd.startswith("show vlan") or cmd.startswith("show interfaces trunk"):
        diag_value = 4
    elif cmd.startswith("show"):
        diag_value = 3
    elif cmd.startswith("ping") or cmd.startswith("traceroute"):
        diag_value = 3
    else:
        diag_value = 1  # Non-inspection configuration command has low diagnostic value

    # 2. Hypothesis Discrimination (0 - 3)
    hyp_count = len(alternatives)
    if hyp_count >= 2:
        hyp_discrim = 3
    elif hyp_count == 1:
        hyp_discrim = 2
    else:
        hyp_discrim = 1

    # 3. Evidence Relevance (0 - 3)
    ev_relevance = 3 if any(kw in cmd for kw in ["interface", "vlan", "route", "dhcp", "ospf", "access-list", "nat", "trunk", "hsrp", "cdp"]) else 2

    # 4. Execution Risk Penalty (0 - 2)
    if safety_info["tier"] == "HIGH_RISK_DESTRUCTIVE":
        risk_penalty = 2
    elif safety_info["tier"] == "STATE_CHANGING":
        risk_penalty = 1
    else:
        risk_penalty = 0

    total_score = max(0, (diag_value + hyp_discrim + ev_relevance) - risk_penalty)
    max_possible = 11

    explanation = f"Diagnostic Value ({diag_value}/5) + Discrimination ({hyp_discrim}/3) + Relevance ({ev_relevance}/3) - Risk Penalty ({risk_penalty}/2)"

    return {
        "score": total_score,
        "max_score": max_possible,
        "percentage": round((total_score / max_possible) * 100, 1),
        "diag_value": diag_value,
        "hypothesis_discrimination": hyp_discrim,
        "evidence_relevance": ev_relevance,
        "risk_penalty": risk_penalty,
        "safety": safety_info,
        "score_explanation": explanation
    }

def generate_falsification_condition(root_cause: str, evidence: List[str]) -> str:
    """
    Generates a clear falsification statement: What observed evidence would prove this diagnosis wrong?
    """
    rc_lower = root_cause.lower()
    
    if "administratively down" in rc_lower or "shutdown" in rc_lower:
        return "If 'show ip interface brief' reveals line protocol is UP and status is UP, this interface shutdown hypothesis is falsified."
    elif "dhcp" in rc_lower and "pool" in rc_lower:
        return "If host successfully receives a valid IP lease from pool subnet upon issuing 'ipconfig /renew', pool exhaustion hypothesis is falsified."
    elif "vlan" in rc_lower or "trunk" in rc_lower:
        return "If 'show interfaces trunk' shows the target VLAN in allowed and active list, trunk pruning hypothesis is falsified."
    elif "ospf" in rc_lower:
        return "If OSPF neighbor state advances to FULL/DR or FULL/BDR on both routers, timer/adjacency mismatch hypothesis is falsified."
    elif "acl" in rc_lower:
        return "If match counters on deny statements remain at 0 while traffic transmits, ACL blockage hypothesis is falsified."
    elif "nat" in rc_lower:
        return "If 'show ip nat translations' creates active translations for host traffic, NAT misconfiguration hypothesis is falsified."
    elif "gateway" in rc_lower or "subnet" in rc_lower:
        return "If host can ping default gateway IP successfully, gateway misconfiguration hypothesis is falsified."
    else:
        return f"If verification command yields successful end-to-end ICMP ping or service response, diagnosis of '{root_cause}' is falsified."

def run_full_diagnosis(case_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Executes the full NetSage AI diagnostic pipeline:
    1. Deterministic Rule Checking
    2. Gemini LLM Reasoning
    3. Command Safety Classification & Utility Scoring
    4. Falsification Reasoning Generation
    """
    # Phase 1: Deterministic Rule Checks
    rule_results = run_all_checks(case_data)
    detected_errors = [r for r in rule_results if r.get("status") == "ERROR_DETECTED"]

    # Phase 2: Gemini LLM Query
    llm_diagnosis = query_gemini_diagnose(case_data, rule_results)

    # Phase 3: Evidence Strength Evaluation
    ev_rating, ev_score = evaluate_evidence_strength(
        llm_diagnosis.get("evidence", []),
        len(detected_errors)
    )

    # Phase 4: Compute Diagnostic Utility Score & Safety
    scoring = calculate_diagnostic_score(
        next_command=llm_diagnosis.get("next_command", "show running-config"),
        root_cause=llm_diagnosis.get("root_cause", ""),
        alternatives=llm_diagnosis.get("alternative_hypotheses", [])
    )

    # Phase 5: Classify Fix Steps Safety
    fix_steps = llm_diagnosis.get("fix_steps", [])
    fix_safety_list = [classify_command_safety(step) for step in fix_steps]
    has_high_risk_fix = any(s["tier"] == "HIGH_RISK_DESTRUCTIVE" for s in fix_safety_list)

    # Phase 6: Generate Falsification Reasoning
    falsification = generate_falsification_condition(
        root_cause=llm_diagnosis.get("root_cause", ""),
        evidence=llm_diagnosis.get("evidence", [])
    )

    # Phase 7: Verification Command
    verif_cmd, verif_reason = generate_verification_command(
        concept_tag=case_data.get("concept_tag", ""),
        root_cause=llm_diagnosis.get("root_cause", "")
    )

    return {
        "case_id": case_data.get("case_id", "LIVE-CUSTOM"),
        "symptom": case_data.get("symptom"),
        "topology_note": case_data.get("topology_note"),
        "show_outputs": case_data.get("show_outputs"),
        "expected_fault": case_data.get("expected_fault", ""),  # Retained for benchmark, NEVER sent to LLM
        "expected_category": categorize_semantic_fault(case_data.get("expected_fault", "")),
        "osi_layer": map_concept_to_osi_layer(case_data.get("concept_tag", "")),
        "concept_tag": case_data.get("concept_tag", "General Troubleshooting"),
        "severity": case_data.get("severity", "Medium"),
        
        "rule_results": rule_results,
        "ai_diagnosis": llm_diagnosis,
        "ai_category": categorize_semantic_fault(llm_diagnosis.get("root_cause", "")),
        "evidence_strength": {
            "rating": ev_rating,
            "score": ev_score
        },
        "diagnostic_score": scoring,
        "falsification": falsification,
        "verification_command": verif_cmd,
        "verification_reason": verif_reason,
        "fix_safety": fix_safety_list,
        "has_high_risk_fix": has_high_risk_fix
    }
