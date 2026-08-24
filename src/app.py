import streamlit as st
import pandas as pd
import json
import os
import sys

# -------------------------------------------------------
# CRITICAL: Insert project root FIRST so our src/ package
# always takes precedence over any installed packages.
# -------------------------------------------------------
_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

# Load .env from project root (python-dotenv) so GEMINI_API_KEY is available
try:
    from dotenv import load_dotenv
    load_dotenv(os.path.join(_ROOT, ".env"), override=True)
except ImportError:
    pass  # dotenv is optional; env vars may be set externally


from src.dataset import load_cases, get_filtered_cases, get_case, validate_dataset
from src.engine import run_full_diagnosis
from src.audit import record_human_review, compute_audit_metrics, load_audit_logs, verify_audit_log_integrity
from src.llm import get_api_status
from src.utils import (
    apply_netops_theme,
    render_status_badge,
    render_safety_badge,
    render_metric_card,
    render_evidence_strength_meter
)

st.set_page_config(
    page_title="NetSage AI - Network Troubleshooting Assistant",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Apply Custom CSS Theme
apply_netops_theme()

# ----------------------------------------------------
# SIDEBAR & SYSTEM STATUS
# ----------------------------------------------------
st.sidebar.markdown("## ⚡ NetSage AI Controls")
st.sidebar.markdown("---")

# Explicit System Status
status_code, status_label, model_name, status_badge = get_api_status()
st.sidebar.markdown("### 🔌 System API Status")
st.sidebar.markdown(render_status_badge(status_label), unsafe_allow_html=True)
st.sidebar.caption(f"**Model**: `{model_name}`")

# Audit Hash Chain Verification Status
hash_valid, hash_msg = verify_audit_log_integrity()
if hash_valid:
    st.sidebar.caption("🔒 **Audit Chain**: `Verified SHA-256`")
else:
    st.sidebar.caption("⚠️ **Audit Chain**: `Tamper Detected`")

st.sidebar.markdown("---")

# Mode Switcher
mode = st.sidebar.radio(
    "Select Operating Mode:",
    ["🔬 Evaluation Benchmark Mode", "🛠️ Live Troubleshooting Mode"],
    index=0
)

st.sidebar.markdown("---")

# Load Dataset for Benchmark Mode
try:
    all_cases_df = load_cases()
except Exception as e:
    st.error(f"Error loading dataset: {str(e)}")
    st.stop()

# ----------------------------------------------------
# MAIN APP HEADER & TABS
# ----------------------------------------------------
st.markdown('<div class="netsage-title">⚡ NetSage AI</div>', unsafe_allow_html=True)
st.markdown("*Evidence-Driven Network Troubleshooting Assistant with Human-in-the-Loop Safeguards*")
st.markdown("")

tab_workspace, tab_analytics, tab_docs = st.tabs([
    "🔍 Diagnostic Workspace",
    "📊 Analytics & Audit Dashboard",
    "📖 Architecture & System Docs"
])

# Determine Case Data based on Selected Mode
case_data = None

if "Benchmark" in mode:
    # Benchmark Filters
    concept_options = ["All"] + sorted(list(all_cases_df["concept_tag"].unique()))
    severity_options = ["All"] + sorted(list(all_cases_df["severity"].unique()))
    osi_options = ["All"] + sorted(list(all_cases_df["osi_layer"].unique()))

    selected_concept = st.sidebar.selectbox("Filter by Concept Tag", concept_options)
    selected_severity = st.sidebar.selectbox("Filter by Severity", severity_options)
    selected_osi = st.sidebar.selectbox("Filter by OSI Layer", osi_options)

    filtered_df = get_filtered_cases(
        concept_filter=selected_concept,
        severity_filter=selected_severity,
        osi_filter=selected_osi
    )

    if filtered_df.empty:
        st.sidebar.warning("No benchmark cases match the selected filters.")
        st.stop()

    case_options = [f"{row['case_id']} - {row['symptom'][:45]}..." for _, row in filtered_df.iterrows()]
    selected_case_str = st.sidebar.selectbox("Select Troubleshooting Case", case_options)
    selected_case_id = selected_case_str.split(" - ")[0]
    case_data = get_case(selected_case_id)

else:
    # Live Troubleshooting Mode Inputs
    st.sidebar.markdown("### 📝 Live Case Context")
    live_symptom = st.sidebar.text_area("Symptom", "Host PC cannot reach external gateway 192.168.1.1")
    live_topology = st.sidebar.text_area("Topology Notes", "Host IP 192.168.1.50/24 connected to Switch SW1 Fa0/1")
    live_concept = st.sidebar.selectbox("Networking Concept", ["General Troubleshooting", "Inter-VLAN Routing", "DHCP", "DNS", "OSPF", "ACL", "NAT", "VLAN Trunking", "Switching", "Static Routing"])
    live_severity = st.sidebar.selectbox("Severity", ["High", "Medium", "Low"])

    case_data = {
        "case_id": "LIVE-CUSTOM",
        "symptom": live_symptom,
        "topology_note": live_topology,
        "show_outputs": "",  # Will be pasted in workspace
        "expected_fault": "",  # No expected fault for live mode!
        "osi_layer": "Layer 3",
        "concept_tag": live_concept,
        "severity": live_severity
    }


# ====================================================
# TAB 1: DIAGNOSTIC WORKSPACE
# ====================================================
with tab_workspace:
    if "Live" in mode:
        st.info("🛠️ **Live Troubleshooting Mode Active**: Paste raw Cisco `show` command outputs below to run real-time rule checks and Gemini AI reasoning.")
        user_show = st.text_area("Paste Cisco Show Command Output Evidence:", "interface GigabitEthernet0/1\n ip address 192.168.1.1 255.255.255.0\n shutdown", height=150)
        case_data["show_outputs"] = user_show

    # Execute Engine
    cache_key = f"diag_{case_data['case_id']}_{hash(case_data.get('show_outputs', ''))}"
    if cache_key not in st.session_state:
        with st.spinner("Executing rule engine and AI reasoning pipeline..."):
            st.session_state[cache_key] = run_full_diagnosis(case_data)

    diag_res = st.session_state[cache_key]
    ai_diag = diag_res["ai_diagnosis"]
    scoring = diag_res["diagnostic_score"]
    rule_results = diag_res["rule_results"]

    # STEP 1: CASE CONTEXT & EVIDENCE
    st.markdown('<div class="step-header"><div class="step-number">1</div><div class="step-title">Case Context & Network Evidence</div></div>', unsafe_allow_html=True)
    
    col_c1, col_c2, col_c3, col_c4 = st.columns([2, 1, 1, 1])
    with col_c1:
        st.markdown(f"**Case ID**: `{case_data['case_id']}`")
        st.markdown(f"**Symptom**: {case_data['symptom']}")
    with col_c2:
        st.markdown("**Concept Tag**")
        st.markdown(render_status_badge(case_data['concept_tag']), unsafe_allow_html=True)
    with col_c3:
        st.markdown("**Severity**")
        st.markdown(render_status_badge(case_data['severity']), unsafe_allow_html=True)
    with col_c4:
        st.markdown("**OSI Layer**")
        st.markdown(render_status_badge(diag_res['osi_layer']), unsafe_allow_html=True)

    col_topo, col_show = st.columns([1, 1])
    with col_topo:
        st.markdown("##### 🌐 Topology Context")
        st.info(case_data["topology_note"] or "No topology note provided.")
    with col_show:
        st.markdown("##### 📜 Network Show Output Evidence")
        st.markdown(f'<div class="cli-box">{case_data["show_outputs"] or "No show command output provided."}</div>', unsafe_allow_html=True)

    # STEP 2: DETERMINISTIC RULE CHECKER
    st.markdown('<div class="step-header"><div class="step-number">2</div><div class="step-title">Deterministic Python Rule Checker (`checker.py`)</div></div>', unsafe_allow_html=True)
    for r in rule_results:
        status_html = render_status_badge(r['status'])
        st.markdown(f"""
        <div class="net-card">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <strong style="font-size: 1.05rem; color: #00f2fe;">Rule ID: {r['rule_id']}</strong>
                <div>{status_html}</div>
            </div>
            <div style="margin-top: 0.4rem; font-size: 0.9rem;">
                <strong>Explanation:</strong> {r['explanation']}
            </div>
            <div style="margin-top: 0.3rem; font-size: 0.85rem; color: #9ca3af;">
                <strong>Matched Pattern Evidence:</strong> <code>{r['evidence']}</code>
            </div>
        </div>
        """, unsafe_allow_html=True)

    # Rule Checker JSON Display
    st.markdown("##### 🧾 Rule Checker Output")
    st.info("Deterministic rule engine results — shown as a parsed, browsable tree below.")

    with st.expander("View Parsed JSON", expanded=False):
        st.json(rule_results, expanded=2)

    # STEP 3: AI STRUCTURED DIAGNOSIS
    st.markdown('<div class="step-header"><div class="step-number">3</div><div class="step-title">AI Structured Diagnosis</div></div>', unsafe_allow_html=True)
    
    col_ai1, col_ai2 = st.columns([2, 1])
    with col_ai1:
        st.markdown(f"""
        <div class="net-card">
            <h4 style="color: #4facfe; margin-top:0;">Primary Root Cause</h4>
            <div style="font-size: 1.25rem; font-weight: 700; color: #f3f4f6;">
                {ai_diag['root_cause']}
            </div>
            <div style="margin-top: 0.75rem; font-size: 0.9rem; color: #9ca3af;">
                <strong>Standardized Category:</strong> <code>{diag_res['ai_category']}</code>
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col_ai2:
        conf_pct = int(ai_diag['confidence'] * 100)
        st.markdown(f"""
        <div class="net-card" style="text-align: center;">
            <h4 style="color: #4facfe; margin-top:0;">Model Confidence</h4>
            <div style="font-size: 2.2rem; font-weight: 800; color: #00f2fe;">{conf_pct}%</div>
            <div style="font-size: 0.75rem; color: #9ca3af; margin-top: 0.2rem;">Model self-reported confidence</div>
        </div>
        """, unsafe_allow_html=True)
        render_evidence_strength_meter(diag_res['evidence_strength']['rating'], diag_res['evidence_strength']['score'])

    col_ev, col_alt = st.columns([1, 1])
    # AI JSON Diagnosis Display
    st.markdown("##### 🧾 AI Diagnosis")
    st.info("Generated JSON diagnosis from the AI reasoning engine — shown as raw text and as a parsed, browsable tree below.")

    # st.text_area(
    #     "AI JSON diagnosis",
    #     value=json.dumps(ai_diag, indent=2),
    #     height=250,
    #     disabled=True
    # )

    with st.expander("View Parsed JSON", expanded=True):
        st.json(ai_diag, expanded=1)

    # STEP 4: DIAGNOSTIC EXPERIMENT (NEXT TEST)
    st.markdown('<div class="step-header"><div class="step-number">4</div><div class="step-number-title"></div><div class="step-title">Diagnostic Experiment & Command Utility Score</div></div>', unsafe_allow_html=True)
    
    col_exp1, col_exp2 = st.columns([2, 1])
    with col_exp1:
        safety_badge_html = render_safety_badge(scoring['safety'])
        st.markdown(f"""
        <div class="net-card">
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <h4 style="color: #00f2fe; margin:0;">Recommended Next Diagnostic Action</h4>
                <div>{safety_badge_html}</div>
            </div>
            <div class="cli-box" style="font-size: 1.1rem; margin-top: 0.5rem;">{ai_diag['next_command']}</div>
            <div style="margin-top: 0.75rem;">
                <strong>Why This Command?</strong><br>
                <span style="color: #d1d5db;">{ai_diag['next_command_reason']}</span>
            </div>
            <div style="margin-top: 0.75rem; border-top: 1px solid #2a364f; padding-top: 0.5rem;">
                <strong style="color: #ef4444;">What Would Falsify This Diagnosis?</strong><br>
                <span style="color: #fca5a5; font-size: 0.9rem;">{diag_res['falsification']}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

    with col_exp2:
        st.markdown(f"""
        <div class="net-card" style="text-align: center;">
            <h4 style="color: #00f2fe; margin-top:0;">Command Utility Score</h4>
            <div style="font-size: 2.2rem; font-weight: 800; color: #10b981;">{scoring['score']} / {scoring['max_score']}</div>
            <div style="font-size: 0.9rem; color: #9ca3af; margin-top: 0.2rem;">Utility Rating: {scoring['percentage']}%</div>
            <div style="font-size: 0.75rem; color: #6b7280; margin-top: 0.5rem; text-align: left;">
                {scoring['score_explanation']}
            </div>
        </div>
        """, unsafe_allow_html=True)

    # STEP 5: PROPOSED CLI REMEDIATION & SAFETY
    st.markdown('<div class="step-header"><div class="step-number">5</div><div class="step-title">Proposed CLI Remediation & Safety Analysis</div></div>', unsafe_allow_html=True)
    
    if diag_res.get("has_high_risk_fix"):
        st.warning("⚠️ **Safety Alert**: Proposed remediation contains High-Risk / Destructive state modifications. Non-destructive investigation commands must be executed first.")

    fix_cli = "\n".join(ai_diag.get("fix_steps", []))
    st.code(fix_cli, language="bash")
    
    col_v1, col_v2 = st.columns([1, 1])
    with col_v1:
        st.markdown(f"**Recommended Verification Step**: `{diag_res['verification_command']}`")
    with col_v2:
        st.markdown(f"**Verification Rationale**: *{diag_res['verification_reason']}*")

    # STEP 6: HUMAN-IN-THE-LOOP REVIEW GATE
    st.markdown('<div class="step-header"><div class="step-number">6</div><div class="step-title">Human-in-the-Loop Review Gate</div></div>', unsafe_allow_html=True)
    st.markdown("Review the AI diagnosis and elect to **Accept**, **Edit**, or **Reject** before recording to the cryptographic audit log.")

    review_action = st.radio(
        "Select Review Action:",
        ["ACCEPT (Agree with AI Diagnosis)", "EDIT (Modify AI Diagnosis/Fix)", "REJECT (Provide Correct Diagnosis)"],
        index=0,
        horizontal=True
    )

    with st.form("human_review_form"):
        if "ACCEPT" in review_action:
            final_diag_input = ai_diag["root_cause"]
            final_conf_input = ai_diag["confidence"]
            review_reason_input = st.text_input("Rationale / Reviewer Notes", "Diagnosis verified against topology and show output evidence.")
        elif "EDIT" in review_action:
            final_diag_input = st.text_input("Corrected Root Cause", ai_diag["root_cause"])
            final_conf_input = st.slider("Human Confidence Level", 0.0, 1.0, float(ai_diag["confidence"]), 0.05)
            review_reason_input = st.text_area("Reason for Editing AI Diagnosis", "AI captured part of issue, but refined specific CLI details.")
        else:  # REJECT
            final_diag_input = st.text_input("True Human Diagnosis", "")
            final_conf_input = st.slider("Human Confidence Level", 0.0, 1.0, 0.95, 0.05)
            review_reason_input = st.text_area("Reason for Rejection", "AI diagnosis was incorrect based on show output evidence.")

        submit_review = st.form_submit_button("💾 Commit Decision to Hash-Chained Audit Log")

        if submit_review:
            action_code = "ACCEPTED" if "ACCEPT" in review_action else ("EDITED" if "EDIT" in review_action else "REJECTED")
            
            if action_code == "REJECTED" and not final_diag_input.strip():
                st.error("Please specify your True Human Diagnosis before committing a rejection.")
            else:
                entry = record_human_review(
                    case_id=case_data["case_id"],
                    ai_diagnosis=ai_diag["root_cause"],
                    ai_confidence=ai_diag["confidence"],
                    human_action=action_code,
                    human_final_diagnosis=final_diag_input,
                    reason=review_reason_input,
                    expected_fault=case_data.get("expected_fault", "")
                )
                st.success(f"Committed human review for case `{case_data['case_id']}`! Logged action: **{action_code}**. Hash: `{entry['record_hash'][:16]}...`")

    # STEP 7: VERIFICATION & GROUND TRUTH EVALUATION (Benchmark Mode Only)
    if "Benchmark" in mode and case_data.get("expected_fault"):
        st.markdown('<div class="step-header"><div class="step-number">7</div><div class="step-title">Verification & Ground Truth Evaluation</div></div>', unsafe_allow_html=True)
        
        col_gt1, col_gt2 = st.columns([1, 1])
        with col_gt1:
            st.markdown(f"""
            <div class="net-card">
                <h5 style="color: #9ca3af; margin-top:0;">Expected Fault (Dataset Ground Truth)</h5>
                <div style="font-size: 1.1rem; font-weight: 700; color: #f59e0b;">{case_data['expected_fault']}</div>
                <div style="margin-top: 0.5rem; font-size: 0.85rem; color: #9ca3af;">
                    Semantic Category: <code>{diag_res['expected_category']}</code>
                </div>
            </div>
            """, unsafe_allow_html=True)
        with col_gt2:
            st.markdown(f"""
            <div class="net-card">
                <h5 style="color: #9ca3af; margin-top:0;">AI Proposed Diagnosis</h5>
                <div style="font-size: 1.1rem; font-weight: 700; color: #00f2fe;">{ai_diag['root_cause']}</div>
                <div style="margin-top: 0.5rem; font-size: 0.85rem; color: #9ca3af;">
                    Semantic Category: <code>{diag_res['ai_category']}</code>
                </div>
            </div>
            """, unsafe_allow_html=True)


# ====================================================
# TAB 2: ANALYTICS & AUDIT DASHBOARD
# ====================================================
with tab_analytics:
    st.subheader("📊 NetSage AI System Metrics & Audit Trail")
    
    # Audit Hash Chain Verification Status
    is_valid, msg = verify_audit_log_integrity()
    if is_valid:
        st.success(f"🔒 **Cryptographic Audit Log Integrity**: {msg}")
    else:
        st.error(f"🚨 **Audit Log Integrity Violation**: {msg}")

    metrics = compute_audit_metrics()

    # Top Metric Cards
    col_m1, col_m2, col_m3, col_m4, col_m5 = st.columns(5)
    with col_m1:
        render_metric_card("Benchmark Cases", len(all_cases_df))
    with col_m2:
        render_metric_card("Human Reviews Logged", metrics["total_reviews"])
    with col_m3:
        render_metric_card("AI Agreement Rate", f"{metrics['agreement_rate']}%")
    with col_m4:
        render_metric_card("Human Correction Rate", f"{metrics['human_correction_rate']}%")
    with col_m5:
        render_metric_card("Avg AI Confidence", f"{int(metrics['avg_ai_confidence'] * 100)}%")

    st.markdown("---")

    col_chart1, col_chart2 = st.columns([1, 1])
    with col_chart1:
        st.markdown("#### Benchmark Cases by Networking Concept")
        concept_counts = all_cases_df["concept_tag"].value_counts().reset_index()
        concept_counts.columns = ["Concept Tag", "Case Count"]
        st.bar_chart(concept_counts.set_index("Concept Tag"))

    with col_chart2:
        st.markdown("#### Benchmark Cases by Severity & OSI Layer")
        col_sub1, col_sub2 = st.columns(2)
        with col_sub1:
            sev_counts = all_cases_df["severity"].value_counts().reset_index()
            sev_counts.columns = ["Severity", "Count"]
            st.dataframe(sev_counts, hide_index=True, use_container_width=True)
        with col_sub2:
            osi_counts = all_cases_df["osi_layer"].value_counts().reset_index()
            osi_counts.columns = ["OSI Layer", "Count"]
            st.dataframe(osi_counts, hide_index=True, use_container_width=True)

    st.markdown("---")

    # Detailed Audit Log History Table
    st.markdown("#### 📜 Cryptographic SHA-256 Hash-Chained Audit Log (`logs/audit_log.json`)")
    raw_audit_records = load_audit_logs()
    # Exclude test records
    audit_records = [r for r in raw_audit_records if not str(r.get("case_id", "")).startswith("NET-TEST-")]
    
    if audit_records:
        audit_df = pd.DataFrame(audit_records)
        st.dataframe(
            audit_df[["timestamp", "case_id", "human_action", "ai_diagnosis", "human_final_diagnosis", "agreement", "record_hash"]],
            use_container_width=True,
            hide_index=True
        )
    else:
        st.info("No human audit logs recorded yet. Submit reviews in the Diagnostic Workspace tab.")


# ====================================================
# TAB 3: ARCHITECTURE & DOCS
# ====================================================
with tab_docs:
    st.subheader("📖 Architecture & System Documentation")
    
    st.markdown("### System Architecture Workflow")
    
    # Mermaid Diagram Rendering
    st.markdown("""
    ```mermaid
    graph TD
        A[cases.csv / User Input] --> B[Streamlit UI]
        B --> C[Evidence Extractor]
        C --> D[Deterministic Rule Checker checker.py]
        C --> E[Gemini LLM Reasoning Engine llm.py]
        D --> F[Diagnosis & Scoring Engine engine.py]
        E --> F
        F --> G[Structured Diagnosis & Utility Score]
        G --> H[Human-in-the-Loop Review Gate]
        H -->|ACCEPT / EDIT / REJECT| I[SHA-256 Hash-Chained Audit Log audit.py]
        I --> J[Analytics & Evaluation Dashboard]
    ```
    """)

    st.markdown("""
    ### Key Architectural Principles
    1. **Strict Evidence Isolation**: The LLM engine receives only symptoms, topology, show outputs, and deterministic checker flags. `expected_fault` is strictly withheld during inference.
    2. **Deterministic Pre-flight Rules**: Pattern-based regular expressions immediately flag administrative shutdowns, pool exhaustions, timer mismatches, and ACL denies.
    3. **CLI Safety Tiers**: Commands are categorized into `READ_ONLY`, `STATE_CHANGING`, and `HIGH_RISK_DESTRUCTIVE`. High-risk commands produce prominent warning alerts.
    4. **Human-in-the-Loop Gate**: Remediation commands are never auto-executed on live routers. Human engineers remain responsible for approving, editing, or rejecting recommendations.
    5. **Documented Command Utility Scoring**:
       $$\\text{Utility Score} = \\text{Diagnostic Value (0-5)} + \\text{Hypothesis Discrimination (0-3)} + \\text{Relevance (0-3)} - \\text{Execution Risk Penalty (0-2)}$$
    6. **Cryptographic Hash Chaining**: Every audit review entry includes a SHA-256 signature calculated from the previous entry hash to guarantee tamper resistance.
    """)