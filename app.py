import streamlit as st

st.set_page_config(
    page_title="SMART SAPRE TECH | CNC & VMC Shopfloor",
    page_icon="⚙️",
    layout="wide",
)

st.markdown(
    """
    <style>
    .stApp {
        background: radial-gradient(circle at 15% 10%, rgba(56, 189, 248, 0.08), transparent 35%), #060b14;
        color: #f1f5f9;
    }
    .block-container {
        padding-top: 1.4rem;
        max-width: 98%;
    }
    .shop-card {
        background: linear-gradient(180deg, #0d1526 0%, #09101d 100%);
        border: 1px solid #1e293b;
        border-radius: 14px;
        padding: 15px 16px;
        margin-bottom: 14px;
        box-shadow: 0 10px 24px rgba(0, 0, 0, 0.35);
    }
    .job-title {
        color: #38bdf8;
        font-weight: 800;
        font-size: 0.92rem;
        letter-spacing: 0.02em;
        margin-bottom: 6px;
    }
    .meta-line {
        font-size: 0.80rem;
        color: #cbd5e1;
        margin-bottom: 4px;
    }
    .shift-line {
        font-size: 0.76rem;
        color: #94a3b8;
        margin-bottom: 12px;
    }
    .qty-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-size: 0.78rem;
        font-weight: 700;
        margin-bottom: 5px;
    }
    .qty-ok { color: #10b981; }
    .qty-rej-zero { color: #64748b; }
    .qty-rej-warn { color: #f87171; }
    .bar-bg {
        width: 100%;
        height: 6px;
        background: #1e293b;
        border-radius: 999px;
        overflow: hidden;
        margin-bottom: 12px;
    }
    .bar-fill {
        height: 100%;
        background: linear-gradient(90deg, #06b6d4, #10b981);
        border-radius: 999px;
    }
    .edit-btn-mock {
        background: #111c33;
        border: 1px solid #263552;
        color: #e2e8f0;
        text-align: center;
        padding: 7px 10px;
        border-radius: 8px;
        font-size: 0.78rem;
        font-weight: 600;
    }
    .m-top-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 10px;
    }
    .m-name {
        font-size: 1.05rem;
        font-weight: 800;
        color: #f8fafc;
    }
    .run-pill {
        background: rgba(16, 185, 129, 0.16);
        color: #34d399;
        border: 1px solid rgba(16, 185, 129, 0.45);
        font-size: 0.7rem;
        font-weight: 800;
        padding: 2px 9px;
        border-radius: 999px;
    }
    .banner-improve {
        background: rgba(180, 83, 9, 0.25);
        border: 1px solid rgba(245, 158, 11, 0.5);
        color: #fbbf24;
        text-align: center;
        font-size: 0.75rem;
        font-weight: 800;
        padding: 7px 8px;
        border-radius: 8px;
        margin-bottom: 10px;
    }
    .banner-good {
        background: rgba(6, 95, 70, 0.28);
        border: 1px solid rgba(16, 185, 129, 0.45);
        color: #34d399;
        text-align: center;
        font-size: 0.75rem;
        font-weight: 800;
        padding: 7px 8px;
        border-radius: 8px;
        margin-bottom: 10px;
    }
    .tool-row {
        display: flex;
        justify-content: space-between;
        font-size: 0.76rem;
        color: #94a3b8;
        margin-bottom: 6px;
    }
    .tool-due {
        background: rgba(127, 29, 29, 0.35);
        border: 1px solid rgba(239, 68, 68, 0.45);
        color: #fca5a5;
        text-align: center;
        font-size: 0.72rem;
        font-weight: 800;
        padding: 6px 8px;
        border-radius: 8px;
        margin-top: 6px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- ROW 1: JOB / OPERATOR / SHIFT / OK-TARGET-REJ CARDS ---
job_cards = [
    {"job": "GEAR BLANK - B05", "op": "SANYOG KAMBLE", "shift": "09:00 AM - 06:00 PM", "ok": 150, "target": 150, "rej": 0},
    {"job": "VALVE BODY - V90", "op": "NITIN KUMBHAR", "shift": "08:00 AM - 05:00 PM", "ok": 150, "target": 150, "rej": 0},
    {"job": "PUMP HOUSING - P22", "op": "VIKAS KADAM", "shift": "09:00 AM - 06:00 PM", "ok": 150, "target": 150, "rej": 0},
    {"job": "FLANGE HUB - F14", "op": "AMIT PATIL", "shift": "08:00 AM - 05:00 PM", "ok": 149, "target": 150, "rej": 1},
]

cols = st.columns(4)
for i, item in enumerate(job_cards):
    pct = min(100, int((item["ok"] / max(item["target"], 1)) * 100))
    rej_cls = "qty-rej-warn" if item["rej"] > 0 else "qty-rej-zero"
    with cols[i]:
        st.markdown(
            f"""
            <div class="shop-card">
                <div class="job-title">⚙️ {item['job']}</div>
                <div class="meta-line">👤 {item['op']}</div>
                <div class="shift-line">🕒 {item['shift']}</div>
                <div class="qty-row">
                    <span class="qty-ok">OK: {item['ok']} / Target: {item['target']}</span>
                    <span class="{rej_cls}">Rej: {item['rej']}</span>
                </div>
                <div class="bar-bg"><div class="bar-fill" style="width:{pct}%;"></div></div>
                <div class="edit-btn-mock">✏️ Edit / Quality / Tool</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

# --- ROW 2: MACHINE STATUS / PERFORMANCE / TOOL LIFE CARDS ---
machine_cards = [
    {"code": "CNC-05", "status": "RUNNING", "banner": "IMPROVEMENT NEEDED", "good": False, "tool_pct": 76, "due": None},
    {"code": "CNC-06", "status": "RUNNING", "banner": "GOOD WORKING", "good": True, "tool_pct": 82, "due": None},
    {"code": "CNC-07", "status": "RUNNING", "banner": "GOOD WORKING", "good": True, "tool_pct": 88, "due": "TOOL CHANGE DUE (88%)"},
    {"code": "CNC-08", "status": "RUNNING", "banner": "GOOD WORKING", "good": True, "tool_pct": 94, "due": "TOOL CHANGE DUE (94%)"},
]

m_cols = st.columns(4)
for i, m in enumerate(machine_cards):
    banner_html = (
        f'<div class="banner-good">☀️ {m["banner"]}</div>'
        if m["good"]
        else f'<div class="banner-improve">⚠️ {m["banner"]}</div>'
    )
    due_html = f'<div class="tool-due">🔧 {m["due"]}</div>' if m["due"] else ""
    with m_cols[i]:
        st.markdown(
            f"""
            <div class="shop-card">
                <div class="m-top-row">
                    <span class="m-name">{m['code']}</span>
                    <span class="run-pill">{m['status']}</span>
                </div>
                {banner_html}
                <div class="tool-row">
                    <span>🔧 Tool Life Used:</span>
                    <strong style="color:#f8fafc;">{m['tool_pct']}%</strong>
                </div>
                <div class="bar-bg"><div class="bar-fill" style="width:{m['tool_pct']}%;"></div></div>
                {due_html}
            </div>
            """,
            unsafe_allow_html=True,
        )