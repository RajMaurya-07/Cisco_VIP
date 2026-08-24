# NetSage AI - Model Audit Log Specification

## Overview
NetSage AI enforces complete transparency and human oversight. AI recommendations are treated as decision support, never as autonomous execution scripts.

## Audit Log Schema (`logs/audit_log.json`)

Each entry in `logs/audit_log.json` contains:

```json
{
  "timestamp": "2026-08-23T10:20:12Z",
  "case_id": "NET-002",
  "ai_diagnosis": "DHCP Relay helper address failure",
  "ai_confidence": 0.72,
  "human_action": "EDITED",
  "human_final_diagnosis": "DHCP Scope Pool Exhaustion on pool LAN_POOL",
  "reason": "Human reviewer corrected AI: Show output clearly states pool total 10 leased 10.",
  "expected_fault": "DHCP Scope Pool Exhaustion",
  "agreement": false
}
```

## Action Definitions
- **`ACCEPTED`**: The human reviewer agrees with the AI diagnosis and proposed remediation without modification.
- **`EDITED`**: The human reviewer modifies the root cause description, confidence, or fix steps.
- **`REJECTED`**: The human reviewer rejects the AI diagnosis and provides a corrected true diagnosis with rationale.

## Evaluation Metrics Formulations
- **AI Agreement Rate**: 
  $$\text{Agreement Rate} = \left( \frac{\text{Accepted Reviews}}{\text{Total Reviews}} \right) \times 100$$
- **Human Correction Rate**:
  $$\text{Correction Rate} = \left( \frac{\text{Edited Reviews} + \text{Rejected Reviews}}{\text{Total Reviews}} \right) \times 100$$
