import pytest
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.classifier import (
    classify_command_safety,
    categorize_semantic_fault,
    map_concept_to_osi_layer,
    evaluate_evidence_strength,
    generate_verification_command,
    SAFETY_READ_ONLY,
    SAFETY_STATE_CHANGING,
    SAFETY_HIGH_RISK_DESTRUCTIVE
)

def test_classify_command_safety():
    # Read-Only Inspection
    show_info = classify_command_safety("show ip interface brief")
    assert show_info["tier"] == SAFETY_READ_ONLY
    
    # State-Changing Config
    ip_addr_info = classify_command_safety("ip address 192.168.1.1 255.255.255.0")
    assert ip_addr_info["tier"] == SAFETY_STATE_CHANGING
    
    # High-Risk Destructive
    clear_info = classify_command_safety("clear ip dhcp binding *")
    assert clear_info["tier"] == SAFETY_HIGH_RISK_DESTRUCTIVE

def test_categorize_semantic_fault():
    cat1 = categorize_semantic_fault("Sub-interface administratively down")
    assert cat1 == "INTERFACE_ADMIN_DOWN"
    
    cat2 = categorize_semantic_fault("DHCP Scope Pool Exhaustion on pool LAN_POOL")
    assert cat2 == "DHCP_POOL_EXHAUSTION"
    
    cat3 = categorize_semantic_fault("OSPF Hello Timer Mismatch between peers")
    assert cat3 == "OSPF_TIMER_MISMATCH"

def test_map_concept_to_osi_layer():
    assert map_concept_to_osi_layer("DHCP") == "Layer 7"
    assert map_concept_to_osi_layer("OSPF") == "Layer 3"
    assert map_concept_to_osi_layer("VLAN Trunking") == "Layer 2"
    assert map_concept_to_osi_layer("ACL") == "Layer 4"

def test_evaluate_evidence_strength():
    rating, score = evaluate_evidence_strength(["evidence 1"], 1)
    assert rating == "Very Strong"
    assert score == 0.95

def test_generate_verification_command():
    cmd, reason = generate_verification_command("DHCP", "DHCP scope pool exhaustion")
    assert "ipconfig /renew" in cmd or "show ip dhcp binding" in cmd
