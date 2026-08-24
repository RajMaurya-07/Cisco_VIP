import streamlit as st
from typing import Any, Dict

def apply_netops_theme():
    """
    Applies custom NetOps dark glassmorphism styling to the Streamlit app.
    """
    st.markdown("""
    <style>
    /* Dark NetOps Color Palette */
    :root {
        --bg-primary: #0e131f;
        --bg-card: #171e2e;
        --border-color: #2a364f;
        --accent-cyan: #00f2fe;
        --accent-blue: #4facfe;
        --accent-green: #10b981;
        --accent-warning: #f59e0b;
        --accent-red: #ef4444;
        --text-main: #f3f4f6;
        --text-muted: #9ca3af;
    }

    /* Streamlit Main Container */
    .stApp {
        background-color: var(--bg-primary);
        color: var(--text-main);
        font-family: 'Inter', system-ui, -apple-system, sans-serif;
    }

    /* Glassmorphism Card Container */
    .net-card {
        background: rgba(23, 30, 46, 0.85);
        backdrop-filter: blur(12px);
        border: 1px solid var(--border-color);
        border-radius: 12px;
        padding: 1.25rem;
        margin-bottom: 1.25rem;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
    }

    /* Diagnostic Timeline Step Headers */
    .step-header {
        display: flex;
        align-items: center;
        gap: 0.75rem;
        background: linear-gradient(90deg, rgba(0, 242, 254, 0.1) 0%, rgba(23, 30, 46, 0) 100%);
        border-left: 4px solid var(--accent-cyan);
        padding: 0.6rem 1rem;
        border-radius: 0 8px 8px 0;
        margin-top: 1.5rem;
        margin-bottom: 1rem;
    }
    .step-number {
        background: var(--accent-cyan);
        color: #0e131f;
        font-weight: 800;
        border-radius: 9999px;
        width: 28px;
        height: 28px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 0.9rem;
    }
    .step-title {
        font-size: 1.15rem;
        font-weight: 700;
        color: var(--text-main);
    }

    /* Status Badges */
    .badge {
        display: inline-block;
        padding: 0.25rem 0.65rem;
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }

    .badge-error {
        background-color: rgba(239, 68, 68, 0.2);
        color: #fca5a5;
        border: 1px solid rgba(239, 68, 68, 0.5);
    }

    .badge-warning {
        background-color: rgba(245, 158, 11, 0.2);
        color: #fde047;
        border: 1px solid rgba(245, 158, 11, 0.5);
    }

    .badge-pass {
        background-color: rgba(16, 185, 129, 0.2);
        color: #6ee7b7;
        border: 1px solid rgba(16, 185, 129, 0.5);
    }

    .badge-info {
        background-color: rgba(79, 172, 254, 0.2);
        color: #93c5fd;
        border: 1px solid rgba(79, 172, 254, 0.5);
    }

    /* Metric Cards */
    .metric-container {
        background: #111827;
        border: 1px solid #1f2937;
        border-radius: 8px;
        padding: 1rem;
        text-align: center;
    }
    .metric-value {
        font-size: 1.8rem;
        font-weight: 800;
        color: var(--accent-cyan);
    }
    .metric-label {
        font-size: 0.8rem;
        color: var(--text-muted);
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }

    /* Cisco CLI Terminal Styling */
    .cli-box {
        background-color: #090d16;
        color: #00ff66;
        font-family: 'Consolas', 'Courier New', monospace;
        padding: 1rem;
        border-radius: 8px;
        border: 1px solid #1e293b;
        white-space: pre-wrap;
        overflow-x: auto;
        line-height: 1.4;
    }
    </style>
    """, unsafe_allow_html=True)

def render_status_badge(status: str) -> str:
    status_upper = status.upper()
    if status_upper in ["ERROR_DETECTED", "HIGH", "HIGH_RISK_DESTRUCTIVE"]:
        return f'<span class="badge badge-error">{status}</span>'
    elif status_upper in ["WARNING", "MEDIUM", "STATE_CHANGING"]:
        return f'<span class="badge badge-warning">{status}</span>'
    elif status_upper in ["PASS", "LOW", "READ_ONLY"]:
        return f'<span class="badge badge-pass">{status}</span>'
    else:
        return f'<span class="badge badge-info">{status}</span>'

def render_safety_badge(safety_info: Dict[str, Any]) -> str:
    return f'<span class="badge {safety_info["badge_class"]}">{safety_info["label"]}</span>'

def render_metric_card(label: str, value: Any, delta: str = ""):
    st.markdown(f"""
    <div class="metric-container">
        <div class="metric-value">{value}</div>
        <div class="metric-label">{label}</div>
        {f'<div style="font-size: 0.75rem; color: #10b981; margin-top: 0.2rem;">{delta}</div>' if delta else ''}
    </div>
    """, unsafe_allow_html=True)

def render_evidence_strength_meter(rating: str, score: float):
    pct = int(score * 100)
    color = "#10b981" if score >= 0.8 else ("#f59e0b" if score >= 0.6 else "#ef4444")
    st.markdown(f"""
    <div style="margin-top: 0.5rem;">
        <div style="display: flex; justify-content: space-between; font-size: 0.85rem;">
            <span>Evidence Strength: <strong>{rating}</strong></span>
            <span style="color: {color}; font-weight: 700;">{pct}%</span>
        </div>
        <div style="background-color: #1f2937; border-radius: 9999px; height: 8px; margin-top: 0.3rem;">
            <div style="background-color: {color}; width: {pct}%; height: 100%; border-radius: 9999px;"></div>
        </div>
    </div>
    """, unsafe_allow_html=True)
