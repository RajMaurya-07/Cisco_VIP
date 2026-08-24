# NetSage AI - Architectural Specification

## System Architecture Diagram

```text
                         cases.csv
                            |
                            v
                  +-------------------+
                  | Streamlit UI      |
                  | Case Selection    |
                  +---------+---------+
                            |
                            v
                  +-------------------+
                  | Evidence Builder  |
                  +---------+---------+
                            |
              +-------------+-------------+
              |                           |
              v                           v
     +-------------------+       +-------------------+
     | Deterministic     |       | Gemini LLM        |
     | Rule Checker      |       | Reasoning Engine  |
     | checker.py        |       | llm.py            |
     +---------+---------+       +---------+---------+
              |                           |
              +-------------+-------------+
                            |
                            v
                  +-------------------+
                  | Diagnosis Engine  |
                  | engine.py         |
                  +---------+---------+
                            |
                            v
              +---------------------------+
              | Structured Diagnosis      |
              |                           |
              | Root Cause | OSI Layer    |
              | Confidence | Evidence     |
              | Hypotheses | Next Command |
              | Fix Steps  | Falsification|
              +-------------+-------------+
                            |
                            v
                  +-------------------+
                  | Human Review Gate |
                  +---------+---------+
                            |
                  +---------+---------+
                  |         |         |
                  v         v         v
               ACCEPT     EDIT     REJECT
                  |         |         |
                  +---------+---------+
                            |
                            v
                    Audit Log / Metrics
```

## Component Roles & Responsibilities

### 1. Dataset Module (`src/dataset.py`)
- Reads `data/cases.csv` using Pandas.
- Validates the required schema: `case_id`, `symptom`, `topology_note`, `show_outputs`, `expected_fault`, `osi_layer`, `concept_tag`, `severity`.
- Provides lookup and filtering utilities for case selection in the UI.

### 2. Deterministic Rule Checker (`src/checker.py`)
- Runs pattern-matching rules (regular expressions, string pattern checks) against `show_outputs` and `topology_note`.
- Identifies syntax errors (e.g., administratively down interfaces, OSPF timer mismatches, ACL deny rules, DHCP pool exhaustions, NAT missing overload).
- Produces zero-hallucination deterministic evidence chips before LLM reasoning.

### 3. Gemini LLM Module & Prompt Engine (`src/llm.py`, `prompts/diagnose_prompt.md`)
- Formats evidence and rule check results into a structured prompt payload.
- Queries Gemini (`gemini-2.5-flash`).
- **CRITICAL DATA SANITIZATION**: Never passes `expected_fault` to the model.
- Parses LLM output into a strict JSON schema (`src/parser.py`).
- Provides a local deterministic fallback engine when API keys are absent or offline.

### 4. Diagnostic & Falsification Engine (`src/engine.py`)
- Computes **Diagnostic Utility Score** for the recommended next command:
  $$\text{Score} = (\text{Diagnostic Value} + \text{Hypotheses Affected} + \text{Evidence Relevance}) - \text{Command Risk}$$
- Generates **Falsification Statements**: Explicitly states what evidence would prove the AI diagnosis wrong.

### 5. Human-in-the-Loop Review & Audit Logger (`src/audit.py`)
- Provides `ACCEPT`, `EDIT`, and `REJECT` gates for human engineers.
- Records all actions, modifications, confidence levels, and rationale to `logs/audit_log.json`.
- Calculates live metrics: Agreement Rate, Human Correction Rate, Error Distribution by OSI layer and concept.
