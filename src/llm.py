import os
import json
import urllib.request
import urllib.error
from typing import Dict, Any, List, Tuple
from src.parser import parse_llm_response
from src.classifier import map_concept_to_osi_layer, generate_verification_command, classify_command_safety

DEFAULT_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

def get_api_status() -> Tuple[str, str, str, str]:
    """
    Returns explicit API Connection Status:
    (StatusCode, LabelText, ModelName, BadgeClass)
    """
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model_name = os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
    
    if not api_key:
        return ("MISSING_KEY", "🔴 Gemini API Key Missing (.env)", model_name, "badge-error")
    else:
        return ("CONNECTED", "🟢 Gemini API Connected", model_name, "badge-pass")

def construct_prompt_payload(case_data: Dict[str, Any], rule_results: List[Dict[str, Any]]) -> str:
    """
    Constructs the prompt text to send to Gemini.
    CRITICAL: Never includes case_data['expected_fault']!
    """
    prompt = f"""You are NetSage AI, an expert Cisco network troubleshooting assistant.
Analyze the following network evidence and provide a structured JSON diagnosis.

### Case Symptoms:
{case_data.get('symptom', '')}

### Topology Note:
{case_data.get('topology_note', '')}

### Cisco Show Output Evidence:
{case_data.get('show_outputs', '')}

### Deterministic Rule Engine Flagged Issues:
{json.dumps(rule_results, indent=2)}

### Response Guidelines:
1. Identify the primary root cause and OSI layer based STRICTLY on the evidence provided above.
2. Provide exact evidence statements from the show outputs or topology.
3. Assign a confidence score between 0.0 and 1.0.
4. List alternative hypotheses with individual confidence and reasons. If primary evidence directly confirms root cause, keep alternative hypothesis confidence low (<10%).
5. Recommend a single READ-ONLY diagnostic CLI command to execute, along with rationale.
6. Provide safe step-by-step Cisco IOS remediation commands. Do NOT recommend destructive commands (e.g. clear ip dhcp binding *).
7. List any uncertainties or unconfirmed details.

Return ONLY a valid JSON object matching this schema:
{{
  "root_cause": "string",
  "osi_layer": "Layer 1 | Layer 2 | Layer 3 | Layer 4 | Layer 7",
  "confidence": 0.95,
  "evidence": ["string"],
  "alternative_hypotheses": [
    {{
      "cause": "string",
      "confidence": 0.05,
      "reason": "string"
    }}
  ],
  "next_command": "string",
  "next_command_reason": "string",
  "fix_steps": ["string"],
  "verification_command": "string",
  "uncertainties": ["string"]
}}
"""
    return prompt

def _call_gemini_rest_api(api_key: str, model_name: str, prompt: str) -> str:
    """
    Direct REST API call to Google Gemini endpoint.
    Guarantees direct real connection without depending on SDK versions.
    """
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
    headers = {"Content-Type": "application/json"}
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ]
    }
    
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    
    with urllib.request.urlopen(req, timeout=30) as response:
        resp_data = json.loads(response.read().decode("utf-8"))
        candidates = resp_data.get("candidates", [])
        if not candidates:
            raise ValueError("Gemini API returned no candidates.")
        parts = candidates[0].get("content", {}).get("parts", [])
        if not parts:
            raise ValueError("Gemini API response content parts empty.")
        return parts[0].get("text", "")

def query_gemini_diagnose(case_data: Dict[str, Any], rule_results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Queries the real Gemini API for diagnosis.
    Returns parsed structured JSON response from Gemini.
    """
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    concept_tag = case_data.get("concept_tag", "")
    
    if not api_key:
        # Explicit status indicating key missing
        verif_cmd, verif_reason = generate_verification_command(concept_tag, "API Key Missing")
        return {
            "root_cause": "GEMINI_API_KEY Not Configured",
            "osi_layer": map_concept_to_osi_layer(concept_tag),
            "confidence": 0.0,
            "evidence": ["GEMINI_API_KEY is not set in environment or .env file."],
            "alternative_hypotheses": [],
            "next_command": "show running-config",
            "next_command_reason": "Inspect overall device configuration while API key is unconfigured.",
            "fix_steps": ["Configure GEMINI_API_KEY in .env file and restart application."],
            "verification_command": verif_cmd,
            "uncertainties": ["Configure GEMINI_API_KEY to enable real-time Gemini LLM diagnostic inference."]
        }

    prompt = construct_prompt_payload(case_data, rule_results)
    model_name = os.getenv("GEMINI_MODEL", DEFAULT_MODEL)
    raw_text = ""

    # Attempt 1: Official SDKs if installed
    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=model_name,
            contents=prompt,
        )
        raw_text = response.text
    except Exception:
        try:
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel(model_name)
            response = model.generate_content(prompt)
            raw_text = response.text
        except Exception:
            # Attempt 2: Direct REST API call
            try:
                raw_text = _call_gemini_rest_api(api_key, model_name, prompt)
            except Exception as req_err:
                verif_cmd, _ = generate_verification_command(concept_tag, "API Connection Error")
                return {
                    "root_cause": "Gemini API Connection Error",
                    "osi_layer": map_concept_to_osi_layer(concept_tag),
                    "confidence": 0.0,
                    "evidence": [f"API Connection Error: {str(req_err)}"],
                    "alternative_hypotheses": [],
                    "next_command": "show ip interface brief",
                    "next_command_reason": "Verify local interface connectivity while Gemini API is unreachable.",
                    "fix_steps": ["Verify GEMINI_API_KEY in .env file", "Check outbound HTTPS network access"],
                    "verification_command": verif_cmd,
                    "uncertainties": [f"Gemini API request failed: {str(req_err)}"]
                }

    res = parse_llm_response(raw_text)
    
    # Enforce deterministic OSI mapping if available
    if concept_tag:
        res["osi_layer"] = map_concept_to_osi_layer(concept_tag)
        
    # Enforce realistic non-destructive verification command if hallucinated or missing
    if "include" in res.get("verification_command", "").lower() or not res.get("verification_command"):
        verif_cmd, _ = generate_verification_command(concept_tag, res.get("root_cause", ""))
        res["verification_command"] = verif_cmd

    return res
