import pytest
from src.parser import parse_llm_response

def test_parse_valid_json():
    raw_json = """
    {
      "root_cause": "VLAN 20 missing on trunk",
      "osi_layer": "Layer 2",
      "confidence": 0.95,
      "evidence": ["allowed vlan 10 30 40"],
      "alternative_hypotheses": [
        {"cause": "Physical cabling issue", "confidence": 0.1, "reason": "Link flapping"}
      ],
      "next_command": "show interfaces trunk",
      "next_command_reason": "Inspect trunk configuration",
      "fix_steps": ["switchport trunk allowed vlan add 20"],
      "verification_command": "show vlan brief",
      "uncertainties": []
    }
    """
    parsed = parse_llm_response(raw_json)
    assert parsed["root_cause"] == "VLAN 20 missing on trunk"
    assert parsed["osi_layer"] == "Layer 2"
    assert parsed["confidence"] == 0.95
    assert len(parsed["evidence"]) == 1
    assert len(parsed["alternative_hypotheses"]) == 1

def test_parse_markdown_wrapped_json():
    raw_text = """
    Here is the diagnosis:
    ```json
    {
      "root_cause": "Sub-interface admin down",
      "osi_layer": "Layer 3",
      "confidence": 0.98,
      "evidence": ["administratively down"],
      "next_command": "show ip interface brief",
      "next_command_reason": "Check interface status",
      "fix_steps": ["no shutdown"]
    }
    ```
    """
    parsed = parse_llm_response(raw_text)
    assert parsed["root_cause"] == "Sub-interface admin down"
    assert parsed["confidence"] == 0.98

def test_parse_malformed_json_fallback():
    raw_text = "This is not json at all."
    parsed = parse_llm_response(raw_text)
    assert "root_cause" in parsed
    assert "uncertainties" in parsed
    assert len(parsed["uncertainties"]) > 0

def test_confidence_clamping():
    raw_json = '{"root_cause": "Test", "confidence": 2.5}'
    parsed = parse_llm_response(raw_json)
    assert parsed["confidence"] == 1.0

    raw_json_neg = '{"root_cause": "Test", "confidence": -0.8}'
    parsed_neg = parse_llm_response(raw_json_neg)
    assert parsed_neg["confidence"] == 0.0
