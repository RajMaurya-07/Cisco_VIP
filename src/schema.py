from typing import Dict, Any, List

REQUIRED_KEYS = [
    "root_cause", "fault_code", "confidence", "evidence",
    "alternative_hypotheses", "next_command", "next_command_reason",
    "falsification_test", "fix_steps"
]


def normalize_diagnosis(raw: Dict[str, Any], source: str) -> Dict[str, Any]:
    """
    Coerces ANY diagnosis producer's output (rule engine or Gemini) into the
    one canonical schema below. Every field always exists, always the right
    type. Nothing downstream should ever need a defensive .get() again.

    {
      "root_cause": "...",
      "fault_code": "...",
      "confidence": 0.95,
      "evidence": ["...", "..."],
      "alternative_hypotheses": [
        {"cause": "...", "confidence": 0.05, "reason": "..."}
      ],
      "next_command": "...",
      "next_command_reason": "...",
      "falsification_test": "...",
      "fix_steps": ["...", "..."]
    }
    """
    def _s(v, default=""):
        return str(v).strip() if v not in (None, "") else default

    def _f(v, default=0.0):
        try:
            f = float(v)
        except (TypeError, ValueError):
            return default
        return max(0.0, min(1.0, f))

    def _list_str(v):
        if not isinstance(v, list):
            return []
        return [str(x).strip() for x in v if str(x).strip()]

    def _alts(v):
        if not isinstance(v, list):
            return []
        out = []
        for item in v:
            if not isinstance(item, dict):
                continue
            out.append({
                "cause": _s(item.get("cause"), "Unspecified alternative"),
                "confidence": _f(item.get("confidence"), 0.0),
                "reason": _s(item.get("reason"), "")
            })
        return out

    return {
        "root_cause": _s(raw.get("root_cause"), "Undetermined root cause"),
        "fault_code": _s(raw.get("fault_code") or raw.get("osi_layer"), "UNSPECIFIED"),
        "confidence": _f(raw.get("confidence"), 0.0),
        "evidence": _list_str(raw.get("evidence")),
        "alternative_hypotheses": _alts(raw.get("alternative_hypotheses")),
        "next_command": _s(raw.get("next_command"), "show running-config"),
        "next_command_reason": _s(
            raw.get("next_command_reason"),
            "General review; no specific rationale provided."
        ),
        "falsification_test": _s(
            raw.get("falsification_test") or raw.get("falsification"),
            "Not specified."
        ),
        "fix_steps": _list_str(raw.get("fix_steps")),
        # Provenance metadata — not part of the strict AI contract itself,
        # but attached here at the normalization boundary so downstream
        # code (dashboard, audit log) can trace which pipeline stage
        # produced a given diagnosis without re-deriving it.
        "source": source,
    }


def validate_diagnosis(d: Dict[str, Any]) -> List[str]:
    """Returns a list of contract violations. Empty list = valid."""
    problems = []
    for key in REQUIRED_KEYS:
        if key not in d:
            problems.append(f"Missing required key: {key}")
    if not isinstance(d.get("evidence"), list):
        problems.append("evidence must be a list")
    if not isinstance(d.get("fix_steps"), list):
        problems.append("fix_steps must be a list")
    if not isinstance(d.get("alternative_hypotheses"), list):
        problems.append("alternative_hypotheses must be a list")
    conf = d.get("confidence", -1)
    if not isinstance(conf, (int, float)) or not (0.0 <= conf <= 1.0):
        problems.append("confidence out of range [0,1]")
    return problems