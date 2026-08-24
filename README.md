# NetSage AI
## Evidence-Driven Network Troubleshooting with Human-in-the-Loop AI

NetSage AI is an AI-assisted network troubleshooting system designed for Cisco-style network lab scenarios. It combines **deterministic Python rule checking**, **Gemini LLM reasoning**, **hypothesis utility scoring**, **falsification reasoning**, and an immutable **human-in-the-loop audit log**.

---

## 1. Problem Statement
Junior network engineers often struggle to connect multi-layer symptoms, complex topology notes, and lengthy Cisco `show` command outputs to the true root cause. Troubleshooting multi-vendor or Cisco networks involves layered domains such as:
- Inter-VLAN Routing & 802.1Q sub-interfaces
- OSPF & EIGRP dynamic routing adjacencies
- Access Control Lists (ACLs) & port filtering
- DHCP Scope Pool exhaustion & Relay Helper configurations
- NAT Overload / PAT misconfigurations
- Wireless Enterprise RADIUS authentication
- Layer 2 Trunking & VTP mismatches
- DAI, Port Security, and HSRP high availability

---

## 2. Solution
NetSage AI bridges this gap by offering an evidence-backed decision support assistant:
1. **Deterministic Rule Pre-Checker**: Detects explicit syntax errors (e.g. shutdown interfaces, timer mismatches, missing overload keywords).
2. **Gemini Reasoning Engine**: Analyzes topology, symptoms, and show outputs to formulate root cause diagnoses.
3. **Structured JSON AI Responses**: Guarantees typed fields for evidence, confidence, alternative hypotheses, next command, and remediation steps.
4. **Diagnostic Experiment Engine**: Calculates an explainable utility score for the next best diagnostic CLI command.
5. **Falsification Reasoning**: Explicitly defines what evidence would prove a hypothesis wrong.
6. **Human-in-the-Loop Gate**: Engineers must Accept, Edit, or Reject recommendations before recording to the audit log.
7. **Immutable Audit Logging**: Tracks human decisions, AI agreement rates, and accuracy metrics.

---

## 3. Core Architecture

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

---

## 4. Key Features
- **30 Cisco Troubleshooting Scenarios**: Integrated directly from ground-truth `data/cases.csv`.
- **Deterministic Python Rule Engine (`src/checker.py`)**: Instant high-precision regex detection.
- **Gemini LLM Integration (`src/llm.py`)**: Uses `gemini-2.5-flash` with fallback local reasoning for offline environments.
- **Diagnostic Command Utility Scoring**: Evaluates next command value using formula:
  $$\text{Score} = (\text{Diagnostic Value} + \text{Hypotheses Affected} + \text{Relevance}) - \text{Risk}$$
- **Falsification Feature**: Generates explicit conditions to challenge AI assumptions.
- **Human-in-the-Loop Review (`src/audit.py`)**: Gatekeeper form for `ACCEPT`, `EDIT`, and `REJECT`.
- **Interactive NetOps Streamlit Dashboard (`src/app.py`)**: Dark glassmorphism interface with Cisco terminal output syntax.

---

## 5. Tech Stack
- **Language**: Python 3.10+
- **Frontend Dashboard**: Streamlit
- **Data Manipulation**: Pandas
- **AI Model**: Google Gemini API (`gemini-2.5-flash`)
- **Testing**: pytest
- **Logging**: JSON Audit Log

---

## 6. Project Structure

```text
netsage-ai/
│
├── data/
│   └── cases.csv                # 30 Cisco Packet Tracer troubleshooting scenarios
│
├── prompts/
│   ├── diagnose_prompt.md       # Primary system prompt enforcing JSON schema
│   └── examples.md              # Few-shot diagnostic examples
│
├── src/
│   ├── __init__.py
│   ├── app.py                   # Main Streamlit dashboard
│   ├── checker.py               # Deterministic rule checking engine
│   ├── engine.py                # Diagnostic experiment & utility scoring engine
│   ├── llm.py                   # Gemini LLM integration with local fallback
│   ├── parser.py                # Structured JSON parser & validator
│   ├── dataset.py               # Dataset loading & schema validation
│   ├── audit.py                 # Human review logging & analytics computation
│   └── utils.py                 # Custom NetOps CSS styling & UI helpers
│
├── logs/
│   └── audit_log.json           # Immutable human review log
│
├── tests/
│   ├── test_checker.py          # Unit tests for rule checker
│   ├── test_parser.py           # Unit tests for JSON parser
│   ├── test_dataset.py          # Unit tests for dataset module
│   └── test_audit.py            # Unit tests for audit logger
│
├── docs/
│   ├── architecture.md          # Full architectural specification
│   └── model_audit_log.md       # Audit log & metric formulas
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 7. Quick Start & Installation

### Step 1: Create Virtual Environment
```bash
python -m venv .venv
```

Activate:
- **Windows**: `.venv\Scripts\activate`
- **Linux/macOS**: `source .venv/bin/activate`

### Step 2: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: Configure Environment Variables
Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```
Edit `.env` to set your Gemini API key:
```text
GEMINI_API_KEY=your_actual_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash
```
*(Note: If `GEMINI_API_KEY` is omitted, NetSage AI runs seamlessly using its local deterministic fallback engine).*

### Step 4: Run Application
```bash
streamlit run src/app.py
```

### Step 5: Run Test Suite
```bash
pytest
```

---

## 8. Example Workflow

1. **Select Case**: Choose `NET-001` (PC1 cannot reach Server1 in VLAN 30).
2. **Review Evidence**: Inspect topology notes and raw Cisco show output (`GigabitEthernet0/0.10 is administratively down line protocol is down`).
3. **Rule Checker**: `INTERFACE_ADMIN_DOWN` triggers with `ERROR_DETECTED` status.
4. **AI Diagnosis**: Gemini identifies root cause as administrative shutdown on sub-interface with 98% confidence.
5. **Next Diagnostic Action**: Recommends `show interface GigabitEthernet0/0` with utility score 9/11 (81.8%).
6. **Human Review**: Engineer inspects proposed fix (`interface GigabitEthernet0/0.10` / `no shutdown`) and clicks **ACCEPT**.
7. **Audit Log Updated**: Decision recorded in `logs/audit_log.json` and reflected on analytics dashboard.

---

## 9. Responsible AI Principles
- **No Auto-Execution**: Proposed CLI remediation commands are NEVER executed automatically on live hardware.
- **Evidence Requirement**: AI must extract exact quotes from show outputs; hallucinated evidence is rejected.
- **Ground Truth Isolation**: The expected fault is NEVER passed into the LLM prompt payload during inference.
- **Explicit Uncertainty**: AI reports confidence between 0.0 and 1.0, accompanied by alternative hypotheses and falsification tests.

---

## 10. Future Extensions
- Real-time Cisco Packet Tracer CLI API integration.
- Dynamic network topology graph visualization.
- Multi-device distributed trace route reasoning.
