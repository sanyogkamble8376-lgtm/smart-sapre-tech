from datetime import datetime
import json
from pathlib import Path
import random
import time as pytime
import streamlit as st

st.set_page_config(
    page_title="SMART SAPRE TECH | CNC & VMC Shopfloor",
    page_icon="⚙️",
    layout="wide",
)

STATE_FILE = Path("shopfloor_live_state.json")

featured_items = [
    {"code": "CNC-01", "job": "GEAR BLANK - B05", "op": "SANYOG KAMBLE", "shift": "09:00 AM - 06:00 PM", "ok": 150, "target": 150, "rej": 0, "status": "RUNNING", "run_hrs": 127.5, "state_mins": 145, "good": True, "tool_pct": 64, "due": None},
    {"code": "CNC-02", "job": "VALVE BODY - V90", "op": "NITIN KUMBHAR", "shift": "08:00 AM - 05:00 PM", "ok": 150, "target": 150, "rej": 0, "status": "RUNNING", "run_hrs": 135.0, "state_mins": 190, "good": True, "tool_pct": 71, "due": None},
    {"code": "CNC-03", "job": "PUMP HOUSING - P22", "op": "VIKAS KADAM", "shift": "09:00 AM - 06:00 PM", "ok": 150, "target": 150, "rej": 0, "status": "RUNNING", "run_hrs": 142.5, "state_mins": 110, "good": True, "tool_pct": 58, "due": None},
    {"code": "CNC-04", "job": "FLANGE HUB - F14", "op": "AMIT PATIL", "shift": "08:00 AM - 05:00 PM", "ok": 149, "target": 150, "rej": 1, "status": "RUNNING", "run_hrs": 150.0, "state_mins": 215, "good": True, "tool_pct": 69, "due": None},
    {"code": "CNC-05", "job": "SHAFT SLEEVE - S11", "op": "RUSHABH SHINDE", "shift": "09:00 AM - 06:00 PM", "ok": 124, "target": 150, "rej": 2, "status": "RUNNING", "run_hrs": 157.5, "state_mins": 85, "good": False, "tool_pct": 76, "due": None},
    {"code": "CNC-06", "job": "BEARING CAP - C19", "op": "SWAPNIL CHOUGULE", "shift": "08:00 AM - 05:00 PM", "ok": 150, "target": 150, "rej": 0, "status": "RUNNING", "run_hrs": 165.0, "state_mins": 160, "good": True, "tool_pct": 82, "due": None},
    {"code": "CNC-07", "job": "INPUT GEAR - G32", "op": "PRAVIN JADHAV", "shift": "09:00 AM - 06:00 PM", "ok": 142, "target": 150, "rej": 1, "status": "RUNNING", "run_hrs": 172.5, "state_mins": 130, "good": True, "tool_pct": 88, "due": "TOOL CHANGE DUE (88%)"},
    {"code": "CNC-08", "job": "SPINDLE HUB - H08", "op": "SANKET MORE", "shift": "08:00 AM - 05:00 PM", "ok": 146, "target": 150, "rej": 0, "status": "RUNNING", "run_hrs": 180.0, "state_mins": 95, "good": True, "tool_pct": 94, "due": "TOOL CHANGE DUE (94%)"},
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
        is_stopped = (idx % 9 == 0)
        st_label = "STOPPED" if is_stopped else "RUNNING"
        run_h = round(110.0 + idx * 4.5, 1)
        st_mins = 18 + ((idx * 13) % 75) if is_stopped else 45 + ((idx * 19) % 180)
        tool_p = 45 + ((idx * 9) % 52)
        is_good = (idx % 4 != 0) and not is_stopped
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
                "status": st_label,
                "run_hrs": run_h,
                "state_mins": st_mins,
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
                return data
        except Exception:
            pass
    return {
        "cards": build_default_cards(),
        "messages": {},
        "last_sync": datetime.now().strftime("%I:%M:%S %p"),
    }


def save_state(state_obj):
    state_obj["last_sync"] = datetime.now().strftime("%I:%M:%S %p")
    STATE_FILE.write_text(json.dumps(state_obj, indent=2, ensure_ascii=False), encoding="utf-8")


if "live_state" not in st.session_state:
    st.session_state.live_state = load_state()
if "live_running" not in st.session_state:
    st.session_state.live_running = True
if "last_tick" not in st.session_state:
    st.session_state.last_tick = pytime.time()

state_data = st.session_state.live_state
all_40_cards = state_data["cards"]
card_messages = state_data["messages"]

st.markdown(
    """
    <style>
    .stApp {
        background: radial-gradient(circle at 15% 10%, rgba(56, 189, 248, 0.08), transparent 35%), #060b14;
        color: #f1f5f9;
    }
    .block-container {
        padding-top: 1.2rem;
        padding-bottom: 2.5rem;
        max-width: 98%;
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
    .stop-pill {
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
    .time-box {
        background: rgba(15, 23, 42, 0.9);
        border: 1px solid #1e293b;
        border-radius: 8px;
        padding: 6px 8px;
        font-size: 0.71rem;
        color: #cbd5e1;
        margin-top: 6px;
        line-height: 1.45;
    }
    .time-run { color: #34d399; font-weight: 800; }
    .time-stop { color: #f87171; font-weight: 800; }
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

h1, h2, h3, h4 = st.columns([4.8, 1.5, 1.3, 2.4])
with h1:
    st.markdown(f"### ⚙️ SMART SAPRE TECH — LIVE SHOPFLOOR ({len(all_40_cards)} MACHINES)")
with h2:
    if st.button("🟢 LIVE: ON" if st.session_state.live_running else "⚪ LIVE: OFF", use_container_width=True):
        st.session_state.live_running = not st.session_state.live_running
        st.rerun()
with h3:
    if st.button("🔄 RESET DATA", use_container_width=True):
        fresh = {
            "cards": build_default_cards(),
            "messages": {},
            "last_sync": datetime.now().strftime("%I:%M:%S %p"),
        }
        st.session_state.live_state = fresh
        save_state(fresh)
        st.rerun()
with h4:
    st.markdown(
        f'<div style="text-align:right; padding-top:8px;"><span class="live-pill"><span class="live-dot"></span>SYNC: {state_data.get("last_sync", "--")}</span></div>',
        unsafe_allow_html=True,
    )

cols_per_row = 4
for row_start in range(0, len(all_40_cards), cols_per_row):
    row_cols = st.columns(cols_per_row)
    for c_idx, item in enumerate(all_40_cards[row_start : row_start + cols_per_row]):
        code = item["code"]
        pct = min(100, int((item["ok"] / max(item["target"], 1)) * 100))
        rej_cls = "qty-rej-warn" if item["rej"] > 0 else "qty-rej-zero"
        active_msg = card_messages.get(code)
        is_running = item.get("status", "RUNNING") == "RUNNING"
        pill_cls = "run-pill" if is_running else "stop-pill"
        dur_str = format_duration_mins(item.get("state_mins", 60))
        run_hrs_val = float(item.get("run_hrs", 120.0))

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

        state_time_line = (
            f'🟢 CHALU AHE: <span class="time-run">{dur_str}</span>'
            if is_running
            else f'🔴 BAND AHE: <span class="time-stop">{dur_str}</span>'
        )
        due_html = f'<div class="tool-due">🔧 {item["due"]}</div>' if item["due"] else ""

        with row_cols[c_idx]:
            st.markdown(
                f"""
                <div class="shop-card">
                    <div class="m-top-row">
                        <span class="m-name">{code}</span>
                        <span class="{pill_cls}">{item['status']}</span>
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
                    <div class="time-box">
                        <div>⏱️ TOTAL SURU THEVALAY: <strong>{run_hrs_val:.1f} HRS</strong></div>
                        <div>{state_time_line}</div>
                    </div>
                    {due_html}
                </div>
                """,
                unsafe_allow_html=True,
            )

            qb1, qb2, qb3 = st.columns([1.3, 1.1, 0.7])
            if qb1.button("🚨 WHERE?", key=f"where_{code}", use_container_width=True):
                card_messages[code] = "WHERE ARE YOU?"
                save_state(state_data)
                st.rerun()
            if qb2.button("🏆 GOOD!", key=f"good_{code}", use_container_width=True):
                card_messages[code] = "GOOD WORK!"
                save_state(state_data)
                st.rerun()
            if qb3.button("✖", key=f"clr_{code}", use_container_width=True):
                card_messages.pop(code, None)
                save_state(state_data)
                st.rerun()

            custom_txt = st.text_input(
                "CUSTOM MSG",
                placeholder="MESSAGE TYPE KARA...",
                key=f"inp_{code}",
                label_visibility="collapsed",
            )
            if st.button("SEND MESSAGE", key=f"send_{code}", use_container_width=True):
                clean_msg = custom_txt.strip().upper()
                if clean_msg:
                    card_messages[code] = clean_msg
                    save_state(state_data)
                    st.rerun()

if st.session_state.live_running:
    now_ts = pytime.time()
    if now_ts - st.session_state.last_tick >= 4:
        st.session_state.last_tick = now_ts
        for m in all_40_cards:
            if m.get("status", "RUNNING") == "RUNNING":
                m["state_mins"] = int(m.get("state_mins", 0)) + 1
                m["run_hrs"] = round(float(m.get("run_hrs", 120.0)) + 0.1, 1)
            else:
                m["state_mins"] = int(m.get("state_mins", 0)) + 1

        candidates = [c for c in all_40_cards if c.get("status") == "RUNNING" and c["ok"] < c["target"]]
        if candidates:
            for m in random.sample(candidates, k=min(5, len(candidates))):
                m["ok"] = min(m["target"], m["ok"] + random.choice([1, 1, 2]))
                m["tool_pct"] = min(99, m["tool_pct"] + random.choice([0, 0, 1]))
                if m["tool_pct"] >= 85:
                    m["due"] = f"TOOL CHANGE DUE ({m['tool_pct']}%)"
        save_state(state_data)
        pytime.sleep(4)
        st.rerun()