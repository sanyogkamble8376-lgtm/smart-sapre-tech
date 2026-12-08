from datetime import datetime
import json
from pathlib import Path
import random
import time as pytime
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="SMART SAPRE TECH | CNC & VMC Shopfloor",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="collapsed",
)

STATE_FILE = Path("shopfloor_live_state.json")

featured_items = [
    {"code": "CNC-01", "job": "GEAR BLANK - B05", "op": "SANYOG KAMBLE", "shift": "09:00 AM - 06:00 PM", "ok": 150, "target": 150, "rej": 0, "status": "RUNNING", "run_12h_mins": 585, "good": True, "tool_pct": 64, "due": None},
    {"code": "CNC-02", "job": "VALVE BODY - V90", "op": "NITIN KUMBHAR", "shift": "08:00 AM - 05:00 PM", "ok": 150, "target": 150, "rej": 0, "status": "RUNNING", "run_12h_mins": 610, "good": True, "tool_pct": 71, "due": None},
    {"code": "CNC-03", "job": "PUMP HOUSING - P22", "op": "VIKAS KADAM", "shift": "09:00 AM - 06:00 PM", "ok": 150, "target": 150, "rej": 0, "status": "RUNNING", "run_12h_mins": 540, "good": True, "tool_pct": 58, "due": None},
    {"code": "CNC-04", "job": "FLANGE HUB - F14", "op": "AMIT PATIL", "shift": "08:00 AM - 05:00 PM", "ok": 149, "target": 150, "rej": 1, "status": "RUNNING", "run_12h_mins": 635, "good": True, "tool_pct": 69, "due": None},
    {"code": "CNC-05", "job": "SHAFT SLEEVE - S11", "op": "RUSHABH SHINDE", "shift": "09:00 AM - 06:00 PM", "ok": 124, "target": 150, "rej": 2, "status": "RUNNING", "run_12h_mins": 495, "good": False, "tool_pct": 76, "due": None},
    {"code": "CNC-06", "job": "BEARING CAP - C19", "op": "SWAPNIL CHOUGULE", "shift": "08:00 AM - 05:00 PM", "ok": 150, "target": 150, "rej": 0, "status": "RUNNING", "run_12h_mins": 590, "good": True, "tool_pct": 82, "due": None},
    {"code": "CNC-07", "job": "INPUT GEAR - G32", "op": "PRAVIN JADHAV", "shift": "09:00 AM - 06:00 PM", "ok": 142, "target": 150, "rej": 1, "status": "RUNNING", "run_12h_mins": 560, "good": True, "tool_pct": 88, "due": "TOOL CHANGE DUE (88%)"},
    {"code": "CNC-08", "job": "SPINDLE HUB - H08", "op": "SANKET MORE", "shift": "08:00 AM - 05:00 PM", "ok": 146, "target": 150, "rej": 0, "status": "RUNNING", "run_12h_mins": 525, "good": True, "tool_pct": 94, "due": "TOOL CHANGE DUE (94%)"},
]

parts_pool = [
    "GEAR BLANK", "VALVE BODY", "PUMP HOUSING", "FLANGE HUB",
    "BEARING HOUSING", "END COVER", "DRIVE SHAFT", "LOCK RING",
]
ops_pool = [
    "SANYOG KAMBLE", "NITIN KUMBHAR", "VIKAS KADAM", "AMIT PATIL",
    "RUSHABH SHINDE", "SWAPNIL CHOUGULE", "PRAVIN JADHAV", "SANKET MORE",
]
shifts_pool = ["09:00 AM - 06:00 PM", "08:00 AM - 05:00 PM"]
STATUS_OPTIONS = ["RUNNING", "IDLE", "BREAKDOWN", "MAINTENANCE", "TOOL CHANGE"]


def format_duration_mins(total_mins: int) -> str:
    hrs = max(0, int(total_mins)) // 60
    mins = max(0, int(total_mins)) % 60
    return f"{hrs}h {mins:02d}m"


def build_default_cards():
    cards = list(featured_items)
    for idx in range(9, 41):
        m_code = f"CNC-{idx:02d}" if idx <= 30 else f"VMC-{idx - 30:02d}"
        p_name = parts_pool[(idx - 1) % len(parts_pool)]
        op_name = ops_pool[(idx - 1) % len(ops_pool)]
        sh_time = shifts_pool[(idx - 1) % len(shifts_pool)]
        target_q = 150
        ok_q = min(target_q, 118 + ((idx * 7) % 35))
        rej_q = 1 if idx % 5 == 0 else (2 if idx % 11 == 0 else 0)
        run_12h = min(720, 390 + ((idx * 23) % 290))
        tool_p = 45 + ((idx * 9) % 52)
        is_good = (idx % 4 != 0)
        due_txt = f"TOOL CHANGE DUE ({tool_p}%)" if tool_p >= 85 else None

        cards.append(
            {
                "code": m_code,
                "job": f"{p_name} - {idx:02d}",
                "op": op_name,
                "shift": sh_time,
                "ok": ok_q,
                "target": target_q,
                "rej": rej_q,
                "status": "RUNNING",
                "run_12h_mins": run_12h,
                "good": is_good,
                "tool_pct": tool_p,
                "due": due_txt,
            }
        )
    return cards


def load_state():
    if STATE_FILE.exists():
        try:
            data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "cards" in data and "messages" in data:
                data.setdefault("msg_history", [])
                return data
        except Exception:
            pass
    return {
        "cards": build_default_cards(),
        "messages": {},
        "msg_history": [],
        "last_sync": datetime.now().strftime("%I:%M:%S %p"),
    }


def save_state(state_obj):
    state_obj["last_sync"] = datetime.now().strftime("%I:%M:%S %p")
    STATE_FILE.write_text(json.dumps(state_obj, indent=2, ensure_ascii=False), encoding="utf-8")


def log_message(state_obj, m_code, msg_text):
    history = state_obj.setdefault("msg_history", [])
    history.insert(
        0,
        {
            "time": datetime.now().strftime("%I:%M:%S %p"),
            "machine": m_code,
            "message": msg_text,
        },
    )
    state_obj["msg_history"] = history[:100]


if "live_state" not in st.session_state:
    st.session_state.live_state = load_state()
if "live_running" not in st.session_state:
    st.session_state.live_running = True
if "last_tick" not in st.session_state:
    st.session_state.last_tick = pytime.time()

state_data = st.session_state.live_state
all_cards = state_data["cards"]
card_messages = state_data["messages"]
msg_history = state_data.setdefault("msg_history", [])

st.markdown(
    """
    <style>
    header[data-testid="stHeader"] {
        display: none !important;
    }
    [data-testid="stToolbar"] {
        display: none !important;
    }
    div[data-testid="stDecoration"] {
        display: none !important;
    }
    #MainMenu {
        visibility: hidden !important;
    }
    footer {
        visibility: hidden !important;
    }
    .stApp {
        background: radial-gradient(circle at 15% 10%, rgba(56, 189, 248, 0.08), transparent 35%), #060b14;
        color: #f1f5f9;
    }
    .main .block-container, .block-container {
        padding-top: 0.65rem !important;
        padding-bottom: 1.5rem !important;
        padding-left: 1.1rem !important;
        padding-right: 1.1rem !important;
        max-width: 100% !important;
    }
    button[kind="secondary"] {
        padding-left: 0.35rem !important;
        padding-right: 0.35rem !important;
        white-space: nowrap !important;
    }
    input[type="text"], textarea {
        text-transform: uppercase !important;
    }
    .live-pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: rgba(16, 185, 129, 0.15);
        border: 1px solid rgba(16, 185, 129, 0.45);
        color: #34d399;
        padding: 4px 10px;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 800;
    }
    .live-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background: #10b981;
        box-shadow: 0 0 8px #10b981;
    }
    .kpi-box {
        background: linear-gradient(180deg, #0e172a 0%, #09101d 100%);
        border: 1px solid #1e293b;
        border-radius: 12px;
        padding: 10px 12px;
        margin-bottom: 10px;
    }
    .kpi-label {
        font-size: 0.70rem;
        color: #94a3b8;
        font-weight: 700;
        text-transform: uppercase;
    }
    .kpi-val {
        font-size: 1.15rem;
        font-weight: 800;
        color: #f8fafc;
        margin-top: 2px;
    }
    .shop-card {
        background: linear-gradient(180deg, #0d1526 0%, #09101d 100%);
        border: 1px solid #1e293b;
        border-radius: 14px;
        padding: 14px 15px;
        margin-bottom: 8px;
        box-shadow: 0 10px 24px rgba(0, 0, 0, 0.35);
    }
    .job-title {
        color: #38bdf8;
        font-weight: 800;
        font-size: 0.90rem;
        letter-spacing: 0.02em;
        margin-bottom: 6px;
    }
    .meta-line {
        font-size: 0.78rem;
        color: #cbd5e1;
        margin-bottom: 3px;
    }
    .shift-line {
        font-size: 0.74rem;
        color: #94a3b8;
        margin-bottom: 10px;
    }
    .qty-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-size: 0.76rem;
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
        margin-bottom: 10px;
    }
    .bar-fill {
        height: 100%;
        background: linear-gradient(90deg, #06b6d4, #10b981);
        border-radius: 999px;
    }
    .m-top-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 8px;
    }
    .m-name {
        font-size: 1.0rem;
        font-weight: 800;
        color: #f8fafc;
    }
    .run-pill {
        background: rgba(16, 185, 129, 0.16);
        color: #34d399;
        border: 1px solid rgba(16, 185, 129, 0.45);
        font-size: 0.68rem;
        font-weight: 800;
        padding: 2px 8px;
        border-radius: 999px;
    }
    .idle-pill {
        background: rgba(245, 158, 11, 0.16);
        color: #fbbf24;
        border: 1px solid rgba(245, 158, 11, 0.45);
        font-size: 0.68rem;
        font-weight: 800;
        padding: 2px 8px;
        border-radius: 999px;
    }
    .down-pill {
        background: rgba(239, 68, 68, 0.18);
        color: #f87171;
        border: 1px solid rgba(239, 68, 68, 0.45);
        font-size: 0.68rem;
        font-weight: 800;
        padding: 2px 8px;
        border-radius: 999px;
    }
    .banner-improve {
        background: rgba(180, 83, 9, 0.25);
        border: 1px solid rgba(245, 158, 11, 0.5);
        color: #fbbf24;
        text-align: center;
        font-size: 0.72rem;
        font-weight: 800;
        padding: 6px 8px;
        border-radius: 8px;
        margin-bottom: 8px;
    }
    .banner-good {
        background: rgba(6, 95, 70, 0.28);
        border: 1px solid rgba(16, 185, 129, 0.45);
        color: #34d399;
        text-align: center;
        font-size: 0.72rem;
        font-weight: 800;
        padding: 6px 8px;
        border-radius: 8px;
        margin-bottom: 8px;
    }
    .msg-alert {
        background: rgba(220, 38, 38, 0.22);
        border: 1px solid rgba(248, 113, 113, 0.6);
        color: #fca5a5;
        text-align: center;
        font-size: 0.74rem;
        font-weight: 800;
        padding: 6px 8px;
        border-radius: 8px;
        margin-bottom: 8px;
        letter-spacing: 0.03em;
    }
    .msg-custom {
        background: rgba(2, 132, 199, 0.22);
        border: 1px solid rgba(56, 189, 248, 0.55);
        color: #7dd3fc;
        text-align: center;
        font-size: 0.74rem;
        font-weight: 800;
        padding: 6px 8px;
        border-radius: 8px;
        margin-bottom: 8px;
        letter-spacing: 0.03em;
    }
    .tool-row {
        display: flex;
        justify-content: space-between;
        font-size: 0.74rem;
        color: #94a3b8;
        margin-bottom: 5px;
    }
    .run-12h-line {
        display: flex;
        justify-content: space-between;
        font-size: 0.71rem;
        color: #94a3b8;
        margin-top: -4px;
        margin-bottom: 4px;
    }
    .run-12h-val {
        color: #34d399;
        font-weight: 700;
    }
    .tool-due {
        background: rgba(127, 29, 29, 0.35);
        border: 1px solid rgba(239, 68, 68, 0.45);
        color: #fca5a5;
        text-align: center;
        font-size: 0.70rem;
        font-weight: 800;
        padding: 5px 8px;
        border-radius: 8px;
        margin-top: 6px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Header Bar
h1, h2, h3, h4, h5 = st.columns([4.2, 1.3, 1.2, 1.5, 1.8])
with h1:
    st.markdown(f"### ⚙️ SMART SAPRE TECH — LIVE SHOPFLOOR ({len(all_cards)} MACHINES)")
with h2:
    if st.button("🟢 LIVE: ON" if st.session_state.live_running else "⚪ LIVE: OFF", use_container_width=True):
        st.session_state.live_running = not st.session_state.live_running
        st.rerun()
with h3:
    if st.button("🔄 RESET", use_container_width=True):
        fresh = {
            "cards": build_default_cards(),
            "messages": {},
            "msg_history": [],
            "last_sync": datetime.now().strftime("%I:%M:%S %p"),
        }
        st.session_state.live_state = fresh
        save_state(fresh)
        st.rerun()
with h4:
    csv_data = pd.DataFrame(all_cards).to_csv(index=False).encode("utf-8")
    st.download_button(
        "📥 CSV REPORT",
        data=csv_data,
        file_name=f"sapre_shopfloor_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
        mime="text/csv",
        use_container_width=True,
    )
with h5:
    st.markdown(
        f'<div style="text-align:right; padding-top:8px;"><span class="live-pill"><span class="live-dot"></span>SYNC: {state_data.get("last_sync", "--")}</span></div>',
        unsafe_allow_html=True,
    )

# Top Summary KPIs
total_m = len(all_cards)
running_m = sum(1 for c in all_cards if c.get("status") == "RUNNING")
non_run_m = total_m - running_m
total_ok = sum(int(c.get("ok", 0)) for c in all_cards)
total_rej = sum(int(c.get("rej", 0)) for c in all_cards)
tool_alerts_m = sum(1 for c in all_cards if c.get("due") or int(c.get("tool_pct", 0)) >= 85)

k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.markdown(f'<div class="kpi-box"><div class="kpi-label">TOTAL MACHINES</div><div class="kpi-val">{total_m}</div></div>', unsafe_allow_html=True)
k2.markdown(f'<div class="kpi-box"><div class="kpi-label">RUNNING</div><div class="kpi-val" style="color:#34d399;">{running_m}</div></div>', unsafe_allow_html=True)
k3.markdown(f'<div class="kpi-box"><div class="kpi-label">IDLE / DOWN</div><div class="kpi-val" style="color:#fbbf24;">{non_run_m}</div></div>', unsafe_allow_html=True)
k4.markdown(f'<div class="kpi-box"><div class="kpi-label">TOTAL OK QTY</div><div class="kpi-val" style="color:#38bdf8;">{total_ok}</div></div>', unsafe_allow_html=True)
k5.markdown(f'<div class="kpi-box"><div class="kpi-label">TOTAL REJECTION</div><div class="kpi-val" style="color:#f87171;">{total_rej}</div></div>', unsafe_allow_html=True)
k6.markdown(f'<div class="kpi-box"><div class="kpi-label">TOOL DUE ALERTS</div><div class="kpi-val" style="color:#fca5a5;">{tool_alerts_m}</div></div>', unsafe_allow_html=True)

# Add New Machine + Message History Expanders
top_exp1, top_exp2 = st.columns(2)
with top_exp1:
    with st.expander("➕ ADD NEW MACHINE", expanded=False):
        with st.form("add_machine_form", clear_on_submit=True):
            ac1, ac2 = st.columns(2)
            add_code = ac1.text_input("MACHINE CODE", placeholder="E.G. VMC-11")
            add_status = ac2.selectbox("STATUS", STATUS_OPTIONS, index=0)
            add_job = st.text_input("JOB / PART NAME", placeholder="E.G. HOUSING - H99")
            add_op = st.text_input("OPERATOR NAME", placeholder="E.G. SANYOG KAMBLE")
            add_shift = st.selectbox("SHIFT", shifts_pool, index=0)
            aq1, aq2, aq3 = st.columns(3)
            add_ok = aq1.number_input("OK QTY", min_value=0, max_value=10000, value=0, step=1)
            add_target = aq2.number_input("TARGET", min_value=1, max_value=10000, value=150, step=1)
            add_rej = aq3.number_input("REJ QTY", min_value=0, max_value=10000, value=0, step=1)
            if st.form_submit_button("✅ ADD MACHINE TO SHOPFLOOR", use_container_width=True):
                clean_code = add_code.strip().upper()
                if clean_code:
                    all_cards.append(
                        {
                            "code": clean_code,
                            "job": (add_job.strip().upper() or "NEW JOB"),
                            "op": (add_op.strip().upper() or "UNASSIGNED"),
                            "shift": add_shift,
                            "ok": int(add_ok),
                            "target": int(add_target),
                            "rej": int(add_rej),
                            "status": add_status,
                            "run_12h_mins": 0,
                            "good": True,
                            "tool_pct": 10,
                            "due": None,
                        }
                    )
                    save_state(state_data)
                    st.rerun()

with top_exp2:
    with st.expander(f"📜 MESSAGE LOG ({len(msg_history)})", expanded=False):
        if msg_history:
            st.dataframe(pd.DataFrame(msg_history[:25]), use_container_width=True, hide_index=True)
            if st.button("🗑️ CLEAR MESSAGE LOG", key="clear_msg_log_btn"):
                state_data["msg_history"] = []
                save_state(state_data)
                st.rerun()
        else:
            st.caption("अजून कोणताही मेसेज पाठवलेला नाही.")

# Search & Filter Bar
f1, f2, f3, f4 = st.columns([3.5, 2.0, 2.0, 2.5])
search_q = f1.text_input("SEARCH", placeholder="SEARCH MACHINE / JOB / OPERATOR...", label_visibility="collapsed").strip().upper()
status_filter = f2.selectbox("STATUS FILTER", ["ALL"] + STATUS_OPTIONS, label_visibility="collapsed")
shift_filter = f3.selectbox("SHIFT FILTER", ["ALL SHIFTS"] + shifts_pool, label_visibility="collapsed")
tool_filter = f4.selectbox("TOOL FILTER", ["ALL TOOLS", "TOOL DUE (>=85%)"], label_visibility="collapsed")

filtered_indexed_cards = []
for idx, c_item in enumerate(all_cards):
    match_search = (
        not search_q
        or search_q in str(c_item.get("code", "")).upper()
        or search_q in str(c_item.get("job", "")).upper()
        or search_q in str(c_item.get("op", "")).upper()
    )
    match_status = (status_filter == "ALL") or (c_item.get("status") == status_filter)
    match_shift = (shift_filter == "ALL SHIFTS") or (c_item.get("shift") == shift_filter)
    match_tool = (tool_filter == "ALL TOOLS") or bool(c_item.get("due")) or (int(c_item.get("tool_pct", 0)) >= 85)

    if match_search and match_status and match_shift and match_tool:
        filtered_indexed_cards.append((idx, c_item))

cols_per_row = 4
for row_start in range(0, len(filtered_indexed_cards), cols_per_row):
    row_cols = st.columns(cols_per_row)
    for c_idx in range(cols_per_row):
        pos = row_start + c_idx
        if pos >= len(filtered_indexed_cards):
            break

        card_idx, item = filtered_indexed_cards[pos]
        code = item["code"]
        pct = min(100, int((item["ok"] / max(item["target"], 1)) * 100))
        rej_cls = "qty-rej-warn" if item["rej"] > 0 else "qty-rej-zero"
        active_msg = card_messages.get(code)
        run_12h_str = format_duration_mins(min(720, int(item.get("run_12h_mins", 480))))

        status_val = item.get("status", "RUNNING")
        if status_val == "RUNNING":
            pill_cls = "run-pill"
        elif status_val in ("IDLE", "TOOL CHANGE", "MAINTENANCE"):
            pill_cls = "idle-pill"
        else:
            pill_cls = "down-pill"

        if active_msg == "WHERE ARE YOU?":
            status_banner = '<div class="msg-alert">🚨 WHERE ARE YOU?</div>'
        elif active_msg == "GOOD WORK!":
            status_banner = '<div class="banner-good">🏆 GOOD WORK!</div>'
        elif active_msg:
            status_banner = f'<div class="msg-custom">💬 {active_msg}</div>'
        else:
            status_banner = (
                '<div class="banner-good">☀️ GOOD WORKING</div>'
                if item["good"]
                else '<div class="banner-improve">⚠️ IMPROVEMENT NEEDED</div>'
            )

        due_html = f'<div class="tool-due">🔧 {item["due"]}</div>' if item["due"] else ""

        with row_cols[c_idx]:
            st.markdown(
                f"""
                <div class="shop-card">
                    <div class="m-top-row">
                        <span class="m-name">{code}</span>
                        <span class="{pill_cls}">{status_val}</span>
                    </div>
                    <div class="job-title">⚙️ {item['job']}</div>
                    <div class="meta-line">👤 {item['op']}</div>
                    <div class="shift-line">🕒 {item['shift']}</div>
                    <div class="qty-row">
                        <span class="qty-ok">OK: {item['ok']} / Target: {item['target']}</span>
                        <span class="{rej_cls}">Rej: {item['rej']}</span>
                    </div>
                    <div class="bar-bg"><div class="bar-fill" style="width:{pct}%;"></div></div>
                    {status_banner}
                    <div class="tool-row">
                        <span>🔧 Tool Life Used:</span>
                        <strong style="color:#f8fafc;">{item['tool_pct']}%</strong>
                    </div>
                    <div class="bar-bg"><div class="bar-fill" style="width:{item['tool_pct']}%;"></div></div>
                    <div class="run-12h-line">
                        <span>12H MADHE SURU:</span>
                        <span class="run-12h-val">{run_12h_str} / 12h 00m</span>
                    </div>
                    {due_html}
                </div>
                """,
                unsafe_allow_html=True,
            )

            qb1, qb2, qb3 = st.columns([1.45, 1.25, 0.65])
            if qb1.button("🚨 WHERE?", key=f"where_{card_idx}", use_container_width=True):
                card_messages[code] = "WHERE ARE YOU?"
                log_message(state_data, code, "WHERE ARE YOU?")
                save_state(state_data)
                st.rerun()
            if qb2.button("🏆 GOOD!", key=f"good_{card_idx}", use_container_width=True):
                card_messages[code] = "GOOD WORK!"
                log_message(state_data, code, "GOOD WORK!")
                save_state(state_data)
                st.rerun()
            if qb3.button("✖", key=f"clr_{card_idx}", use_container_width=True):
                card_messages.pop(code, None)
                save_state(state_data)
                st.rerun()

            custom_txt = st.text_input(
                "CUSTOM MSG",
                placeholder="MESSAGE TYPE KARA...",
                key=f"inp_{card_idx}",
                label_visibility="collapsed",
            )
            if st.button("SEND MESSAGE", key=f"send_{card_idx}", use_container_width=True):
                clean_msg = custom_txt.strip().upper()
                if clean_msg:
                    card_messages[code] = clean_msg
                    log_message(state_data, code, clean_msg)
                    save_state(state_data)
                    st.rerun()

            with st.expander("⚙️ EDIT MACHINE", expanded=False):
                with st.form(key=f"edit_form_{card_idx}"):
                    ec1, ec2 = st.columns(2)
                    new_code = ec1.text_input("MACHINE CODE", value=item["code"])
                    curr_status_idx = STATUS_OPTIONS.index(status_val) if status_val in STATUS_OPTIONS else 0
                    new_status = ec2.selectbox("STATUS", STATUS_OPTIONS, index=curr_status_idx)

                    new_job = st.text_input("JOB / PART NAME", value=item["job"])
                    new_op = st.text_input("OPERATOR NAME", value=item["op"])
                    new_shift = st.text_input("SHIFT TIMING", value=item["shift"])

                    eq1, eq2, eq3 = st.columns(3)
                    new_ok = eq1.number_input("OK QTY", min_value=0, max_value=10000, value=int(item["ok"]), step=1)
                    new_target = eq2.number_input("TARGET", min_value=1, max_value=10000, value=int(item["target"]), step=1)
                    new_rej = eq3.number_input("REJ QTY", min_value=0, max_value=10000, value=int(item["rej"]), step=1)

                    et1, et2 = st.columns(2)
                    new_tool = et1.number_input("TOOL LIFE %", min_value=0, max_value=100, value=int(item["tool_pct"]), step=1)
                    new_run_mins = et2.number_input("12H RUN (MINS)", min_value=0, max_value=720, value=int(item.get("run_12h_mins", 480)), step=5)

                    new_due = st.text_input("TOOL ALERT (OPTIONAL)", value=item["due"] or "")
                    new_good = st.checkbox("GOOD WORKING STATUS", value=bool(item["good"]))

                    if st.form_submit_button("💾 SAVE CHANGES", use_container_width=True):
                        updated_code = new_code.strip().upper() or code
                        if updated_code != code and code in card_messages:
                            card_messages[updated_code] = card_messages.pop(code)

                        clean_due = new_due.strip().upper()
                        if not clean_due and int(new_tool) >= 85:
                            clean_due = f"TOOL CHANGE DUE ({int(new_tool)}%)"

                        all_cards[card_idx] = {
                            "code": updated_code,
                            "job": new_job.strip().upper() or item["job"],
                            "op": new_op.strip().upper() or item["op"],
                            "shift": new_shift.strip().upper() or item["shift"],
                            "ok": int(new_ok),
                            "target": int(new_target),
                            "rej": int(new_rej),
                            "status": new_status,
                            "run_12h_mins": int(new_run_mins),
                            "good": bool(new_good),
                            "tool_pct": int(new_tool),
                            "due": clean_due if clean_due else None,
                        }
                        save_state(state_data)
                        st.rerun()

                if st.button("🗑️ DELETE MACHINE", key=f"del_{card_idx}", use_container_width=True):
                    card_messages.pop(code, None)
                    all_cards.pop(card_idx)
                    save_state(state_data)
                    st.rerun()

if st.session_state.live_running:
    now_ts = pytime.time()
    if now_ts - st.session_state.last_tick >= 4:
        st.session_state.last_tick = now_ts
        for m in all_cards:
            if m.get("status", "RUNNING") == "RUNNING":
                m["run_12h_mins"] = min(720, int(m.get("run_12h_mins", 480)) + 1)

        candidates = [c for c in all_cards if c.get("status") == "RUNNING" and c["ok"] < c["target"]]
        if candidates:
            for m in random.sample(candidates, k=min(5, len(candidates))):
                m["ok"] = min(m["target"], m["ok"] + random.choice([1, 1, 2]))
                m["tool_pct"] = min(99, m["tool_pct"] + random.choice([0, 0, 1]))
                if m["tool_pct"] >= 85:
                    m["due"] = f"TOOL CHANGE DUE ({m['tool_pct']}%)"
        save_state(state_data)
        st.rerun()