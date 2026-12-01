from datetime import datetime
from io import BytesIO
import random
import time as pytime
import pandas as pd
import streamlit as st

from database import (
    detect_shift_label,
    format_12hr,
    format_time_24,
    get_connection,
    init_db,
    log_audit,
    seed_default_40_machines,
    to_upper,
)
from reports import build_excel_report

st.set_page_config(
    page_title="SMART SAPRE TECH | CNC & VMC Shopfloor",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="collapsed",
)


@st.cache_resource
def setup_database():
    init_db()
    return True


setup_database()

# Session state defaults
if "active_filter" not in st.session_state:
    st.session_state.active_filter = "All"
if "compact_mode" not in st.session_state:
    st.session_state.compact_mode = False
if "live_on" not in st.session_state:
    st.session_state.live_on = True
if "panel_mode" not in st.session_state:
    st.session_state.panel_mode = None  # None | "notice" | "add" | "settings"
if "selected_machine_action" not in st.session_state:
    st.session_state.selected_machine_action = None
if "last_auto_tick" not in st.session_state:
    st.session_state.last_auto_tick = pytime.time()

conn = get_connection()
cfg_row = conn.execute("SELECT * FROM shopfloor_settings WHERE id = 1").fetchone()
cfg = dict(cfg_row) if cfg_row else {
    "plant_name": "Shiroli MIDC Shopfloor",
    "version_tag": "v2.7 • 40 Max",
    "live_interval_sec": 3,
    "away_alert_sec": 9,
    "notice_text": "SHIFT HANDOVER & TOOL CHECK AT EVERY 2 HOURS",
}

st.markdown(
    """
    <style>
    .stApp {
        background-color: #090d16;
        color: #f1f5f9;
    }
    .block-container {
        padding-top: 1.1rem;
        padding-bottom: 2.5rem;
        max-width: 98%;
    }
    input[type="text"], textarea {
        text-transform: uppercase !important;
        background-color: #111827 !important;
        color: #f8fafc !important;
        border: 1px solid #283548 !important;
    }
    .brand-title {
        font-size: 2.05rem;
        font-weight: 800;
        color: #f59e0b;
        letter-spacing: -0.02em;
        margin: 0;
        line-height: 1.15;
    }
    .ver-pill {
        background: #1e293b;
        color: #fbbf24;
        border: 1px solid #334155;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 700;
        margin-left: 8px;
    }
    .plant-pill {
        background: #111827;
        color: #cbd5e1;
        border: 1px solid #283548;
        padding: 3px 10px;
        border-radius: 8px;
        font-size: 0.8rem;
        font-weight: 600;
        margin-left: 6px;
    }
    .sub-meta {
        color: #94a3b8;
        font-size: 0.85rem;
        margin-top: 4px;
    }
    .kpi-card {
        background: #0f172a;
        border: 1px solid #1e293b;
        border-radius: 14px;
        padding: 16px 20px;
    }
    .kpi-card-green { border-color: #065f46; }
    .kpi-card-amber { border-color: #78350f; }
    .kpi-card-red { border-color: #7f1d1d; }
    .kpi-card-blue { border-color: #1e3a8a; }
    .kpi-label {
        font-size: 0.92rem;
        color: #cbd5e1;
        font-weight: 600;
    }
    .kpi-val {
        font-size: 2.2rem;
        font-weight: 800;
        margin-top: 4px;
        line-height: 1.1;
    }
    .c-white { color: #f8fafc; }
    .c-green { color: #10b981; }
    .c-amber { color: #f59e0b; }
    .c-red { color: #ef4444; }
    .c-blue { color: #38bdf8; }

    .filter-strip {
        background: #0f172a;
        border: 1px solid #1e293b;
        border-radius: 14px;
        padding: 12px 16px;
        margin-top: 12px;
        margin-bottom: 10px;
    }
    .m-card {
        background: #0f172a;
        border: 1px solid #1e293b;
        border-radius: 14px;
        padding: 14px 15px;
        margin-bottom: 12px;
    }
    .m-card-running { border-left: 4px solid #10b981; }
    .m-card-idle { border-left: 4px solid #f59e0b; }
    .m-card-alarm { border-left: 4px solid #ef4444; }
    .m-header-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
    }
    .m-code {
        font-size: 1.25rem;
        font-weight: 800;
        color: #f8fafc;
    }
    .st-pill {
        padding: 2px 10px;
        border-radius: 999px;
        font-size: 0.76rem;
        font-weight: 700;
    }
    .st-running {
        background: rgba(16, 185, 129, 0.16);
        color: #34d399;
        border: 1px solid rgba(16, 185, 129, 0.35);
    }
    .st-idle {
        background: rgba(245, 158, 11, 0.16);
        color: #fbbf24;
        border: 1px solid rgba(245, 158, 11, 0.35);
    }
    .st-alarm {
        background: rgba(239, 68, 68, 0.18);
        color: #f87171;
        border: 1px solid rgba(239, 68, 68, 0.4);
    }
    .m-prog-txt {
        font-size: 0.8rem;
        color: #94a3b8;
        margin-top: 2px;
        margin-bottom: 8px;
    }
    .msg-improve {
        background: rgba(245, 158, 11, 0.14);
        border: 1px solid rgba(245, 158, 11, 0.35);
        color: #fbbf24;
        border-radius: 8px;
        padding: 6px 10px;
        font-size: 0.78rem;
        font-weight: 700;
        margin-bottom: 8px;
    }
    .msg-good {
        background: rgba(16, 185, 129, 0.14);
        border: 1px solid rgba(16, 185, 129, 0.35);
        color: #34d399;
        border-radius: 8px;
        padding: 6px 10px;
        font-size: 0.78rem;
        font-weight: 700;
        margin-bottom: 8px;
    }
    .op-label {
        font-size: 0.76rem;
        color: #94a3b8;
    }
    .op-name {
        font-size: 0.98rem;
        font-weight: 700;
        color: #f1f5f9;
        margin-bottom: 8px;
    }
    .prog-track {
        width: 100%;
        height: 7px;
        background: #1e293b;
        border-radius: 999px;
        overflow: hidden;
        margin-top: 4px;
        margin-bottom: 10px;
    }
    .prog-fill {
        height: 100%;
        background: #10b981;
        border-radius: 999px;
    }
    .metric-grid-3 {
        display: grid;
        grid-template-columns: repeat(3, 1fr);
        gap: 6px;
        margin-bottom: 8px;
    }
    .mini-box {
        background: #111827;
        border: 1px solid #1f2937;
        border-radius: 8px;
        padding: 6px 4px;
        text-align: center;
    }
    .mini-lbl {
        font-size: 0.7rem;
        color: #94a3b8;
    }
    .mini-num {
        font-size: 0.95rem;
        font-weight: 800;
        color: #f8fafc;
    }
    .m-footer {
        display: flex;
        justify-content: space-between;
        font-size: 0.75rem;
        color: #64748b;
        border-top: 1px solid #1e293b;
        padding-top: 6px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- TOP HEADER & ACTION BUTTONS ---
h_left, h_right = st.columns([4.2, 5.8])

with h_left:
    st.markdown(
        f"""
        <div>
            <span class="brand-title">SMART SAPRE TECH</span>
            <span class="ver-pill">{cfg['version_tag']}</span>
            <span class="plant-pill">{cfg['plant_name']}</span>
        </div>
        <div class="sub-meta">
            {detect_shift_label()} • Live: {cfg['live_interval_sec']}s • Away Alert: {cfg['away_alert_sec']}s • {format_12hr()}
        </div>
        """,
        unsafe_allow_html=True,
    )

with h_right:
    b1, b2, b3, b4, b5, b6, b7 = st.columns([1.2, 1.8, 1.1, 0.9, 1.1, 0.8, 0.9])

    live_label = "● LIVE ON" if st.session_state.live_on else "○ PAUSED"
    if b1.button(live_label, use_container_width=True, type="primary" if st.session_state.live_on else "secondary"):
        st.session_state.live_on = not st.session_state.live_on
        st.rerun()

    if b2.button("⚡ Load 40 Machines", use_container_width=True):
        cur = conn.cursor()
        seed_default_40_machines(cur)
        log_audit(conn, "shopfloor_machines", "ALL_40", "RESET_40", "LOADED DEFAULT 40 CNC/VMC MACHINES")
        conn.commit()
        st.rerun()

    if b3.button("📣 Notice", use_container_width=True):
        st.session_state.panel_mode = None if st.session_state.panel_mode == "notice" else "notice"
        st.rerun()

    if b4.button("+ Add", use_container_width=True):
        st.session_state.panel_mode = None if st.session_state.panel_mode == "add" else "add"
        st.rerun()

    if b5.button("⚙ Settings", use_container_width=True):
        st.session_state.panel_mode = None if st.session_state.panel_mode == "settings" else "settings"
        st.rerun()

    all_df_for_dl = pd.read_sql_query("SELECT * FROM shopfloor_machines ORDER BY machine_code", conn)
    csv_data = all_df_for_dl.to_csv(index=False).encode("utf-8")
    b6.download_button(
        label="CSV",
        data=csv_data,
        file_name=f"SMART_SAPRE_TECH_40_MACHINES_{datetime.now().strftime('%Y%m%d_%H%M')}.csv",
        mime="text/csv",
        use_container_width=True,
    )

    if b7.button("Reset", use_container_width=True):
        cur = conn.cursor()
        cur.execute("UPDATE shopfloor_machines SET parts_count = 0, rpm = 0 WHERE status != 'Running'")
        log_audit(conn, "shopfloor_machines", "SHIFT_RESET", "RESET", "SHIFT COUNTERS RESET")
        conn.commit()
        st.rerun()

# Optional Excel export row right below if desired
excel_bytes = build_excel_report(all_df_for_dl, title="SMART SAPRE TECH — 40 CNC & VMC LIVE STATUS")
st.download_button(
    label="📥 Download Formatted Excel Report (.XLSX with Signature Block)",
    data=excel_bytes,
    file_name=f"SMART_SAPRE_TECH_REPORT_{datetime.now().strftime('%Y%m%d_%I%M%p')}.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)

# --- EXPANDABLE PANELS FOR NOTICE / + ADD / SETTINGS ---
if st.session_state.panel_mode == "notice":
    with st.container(border=True):
        st.subheader("📣 SHOPFLOOR NOTICE BOARD")
        new_notice = st.text_area("LIVE NOTICE MESSAGE", value=cfg["notice_text"])
        if st.button("SAVE NOTICE"):
            conn.execute("UPDATE shopfloor_settings SET notice_text = ? WHERE id = 1", (to_upper(new_notice),))
            log_audit(conn, "shopfloor_settings", "NOTICE", "UPDATE", to_upper(new_notice))
            conn.commit()
            st.session_state.panel_mode = None
            st.rerun()

elif st.session_state.panel_mode == "add":
    with st.container(border=True):
        st.subheader("➕ ADD NEW CNC / VMC MACHINE")
        with st.form("add_m_form", clear_on_submit=True):
            c1, c2, c3, c4 = st.columns(4)
            m_code = to_upper(c1.text_input("MACHINE CODE", placeholder="E.G. VMC-21"))
            m_type = c1.selectbox("MACHINE TYPE", ["CNC Turning", "VMC 3-Axis", "VMC 4-Axis"])
            prog_n = to_upper(c2.text_input("PROGRAM / PART", placeholder="E.G. O1500_PART_21.NC"))
            op_n = c2.text_input("OPERATOR NAME", value="राहुल पाटील")
            st_init = c3.selectbox("STATUS", ["Running", "Idle", "Alarm"])
            tgt_q = c3.number_input("TARGET QTY", min_value=1, max_value=10000, value=150)
            ok_q = c4.number_input("COMPLETED PARTS", min_value=0, max_value=10000, value=45)
            rpm_v = c4.number_input("RPM", min_value=0, max_value=20000, value=2500)
            if st.form_submit_button("SAVE MACHINE"):
                if m_code:
                    conn.execute(
                        """
                        INSERT OR REPLACE INTO shopfloor_machines (
                            machine_code, machine_type, program_name, operator_name, status,
                            parts_count, target_qty, rpm, oee_pct, badge_text, status_reason, last_sync
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            m_code,
                            m_type,
                            prog_n or "O9999_JOB.NC",
                            op_n.strip() or "OPERATOR",
                            st_init,
                            int(ok_q),
                            int(tgt_q),
                            int(rpm_v) if st_init == "Running" else 0,
                            80,
                            "GOOD WORKING",
                            "-" if st_init == "Running" else "Check Required",
                            format_time_24(),
                        ),
                    )
                    log_audit(conn, "shopfloor_machines", m_code, "UPSERT", f"{m_type} | {st_init}")
                    conn.commit()
                    st.session_state.panel_mode = None
                    st.rerun()

elif st.session_state.panel_mode == "settings":
    with st.container(border=True):
        st.subheader("⚙ SHOPFLOOR SETTINGS")
        s1, s2, s3 = st.columns(3)
        p_name = s1.text_input("PLANT / LOCATION", value=cfg["plant_name"])
        live_s = s2.number_input("LIVE INTERVAL (SEC)", min_value=2, max_value=60, value=int(cfg["live_interval_sec"]))
        away_s = s3.number_input("AWAY ALERT (SEC)", min_value=3, max_value=120, value=int(cfg["away_alert_sec"]))
        if st.button("SAVE SETTINGS"):
            conn.execute(
                "UPDATE shopfloor_settings SET plant_name = ?, live_interval_sec = ?, away_alert_sec = ? WHERE id = 1",
                (p_name.strip() or "Shiroli MIDC Shopfloor", int(live_s), int(away_s)),
            )
            log_audit(conn, "shopfloor_settings", "CONFIG", "UPDATE", f"LIVE:{live_s}S")
            conn.commit()
            st.session_state.panel_mode = None
            st.rerun()

# --- FETCH MACHINE DATA & COMPUTE KPI COUNTS ---
df = pd.read_sql_query("SELECT * FROM shopfloor_machines ORDER BY machine_code", conn)

total_machines = len(df)
running_count = int((df["status"] == "Running").sum())
idle_count = int((df["status"] == "Idle").sum())
alarm_count = int((df["status"] == "Alarm").sum())
total_parts = int(df["parts_count"].sum()) if not df.empty else 0

k1, k2, k3, k4, k5 = st.columns(5)
k1.markdown(
    f'<div class="kpi-card kpi-card-blue"><div class="kpi-label">एकूण मशीन्स</div><div class="kpi-val c-white">{total_machines}</div></div>',
    unsafe_allow_html=True,
)
k2.markdown(
    f'<div class="kpi-card kpi-card-green"><div class="kpi-label">चालू (Running)</div><div class="kpi-val c-green">{running_count}</div></div>',
    unsafe_allow_html=True,
)
k3.markdown(
    f'<div class="kpi-card kpi-card-amber"><div class="kpi-label">थांबलेली (Idle)</div><div class="kpi-val c-amber">{idle_count}</div></div>',
    unsafe_allow_html=True,
)
k4.markdown(
    f'<div class="kpi-card kpi-card-red"><div class="kpi-label">अलार्म (Alarm)</div><div class="kpi-val c-red">{alarm_count}</div></div>',
    unsafe_allow_html=True,
)
k5.markdown(
    f'<div class="kpi-card kpi-card-blue"><div class="kpi-label">एकूण तयार पार्ट्स</div><div class="kpi-val c-blue">{total_parts:,}</div></div>',
    unsafe_allow_html=True,
)

# --- FILTER, SEARCH & VIEW BAR ---
st.markdown('<div class="filter-strip">', unsafe_allow_html=True)
f_cols = st.columns([0.7, 1.0, 0.8, 0.9, 2.8, 1.5, 1.3])

if f_cols[0].button("All", use_container_width=True, type="primary" if st.session_state.active_filter == "All" else "secondary"):
    st.session_state.active_filter = "All"
    st.rerun()
if f_cols[1].button("Running", use_container_width=True, type="primary" if st.session_state.active_filter == "Running" else "secondary"):
    st.session_state.active_filter = "Running"
    st.rerun()
if f_cols[2].button("Idle", use_container_width=True, type="primary" if st.session_state.active_filter == "Idle" else "secondary"):
    st.session_state.active_filter = "Idle"
    st.rerun()
if f_cols[3].button("Alarm", use_container_width=True, type="primary" if st.session_state.active_filter == "Alarm" else "secondary"):
    st.session_state.active_filter = "Alarm"
    st.rerun()

search_q = f_cols[4].text_input(
    "SEARCH",
    placeholder="मशीन किंवा ऑपरेटर शोधा...",
    label_visibility="collapsed",
).strip().lower()

group_view = f_cols[5].selectbox(
    "VIEW_GROUP",
    ["सर्व दाखवा", "फक्त CNC", "फक्त VMC"],
    label_visibility="collapsed",
)

compact_lbl = "Compact: ON" if st.session_state.compact_mode else "Compact: OFF"
if f_cols[6].button(compact_lbl, use_container_width=True):
    st.session_state.compact_mode = not st.session_state.compact_mode
    st.rerun()
st.markdown("</div>", unsafe_allow_html=True)

# --- APPLY FILTERS ---
filtered_df = df.copy()
if st.session_state.active_filter != "All":
    filtered_df = filtered_df[filtered_df["status"] == st.session_state.active_filter]

if group_view == "फक्त CNC":
    filtered_df = filtered_df[filtered_df["machine_code"].str.startswith("CNC")]
elif group_view == "फक्त VMC":
    filtered_df = filtered_df[filtered_df["machine_code"].str.startswith("VMC")]

if search_q:
    filtered_df = filtered_df[
        filtered_df["machine_code"].str.lower().str.contains(search_q, na=False)
        | filtered_df["operator_name"].str.lower().str.contains(search_q, na=False)
        | filtered_df["program_name"].str.lower().str.contains(search_q, na=False)
    ]

# --- STATUS BAR ABOVE CARDS ---
s_left, s_right = st.columns([6, 4])
s_left.caption(f"Showing {len(filtered_df)} of {len(df)} filtered ({len(df)}/{total_machines} total)")
s_right.markdown(
    f'<div style="text-align:right; color:#94a3b8; font-size:0.82rem;">Last Sync: {format_time_24()}</div>',
    unsafe_allow_html=True,
)

# --- QUICK MACHINE STATUS / OPERATOR EDITOR IF CLICKED ---
if st.session_state.selected_machine_action:
    m_sel_code = st.session_state.selected_machine_action
    m_row_df = df[df["machine_code"] == m_sel_code]
    if not m_row_df.empty:
        m_info = m_row_df.iloc[0]
        with st.container(border=True):
            st.markdown(f"**⚡ QUICK UPDATE — {m_info['machine_code']} ({m_info['machine_type']})**")
            u1, u2, u3, u4 = st.columns(4)
            new_op = u1.text_input("OPERATOR", value=m_info["operator_name"], key="quick_op")
            new_st = u2.selectbox("STATUS", ["Running", "Idle", "Alarm"], index=["Running", "Idle", "Alarm"].index(m_info["status"]), key="quick_st")
            new_pts = u3.number_input("PARTS", min_value=0, max_value=10000, value=int(m_info["parts_count"]), key="quick_pts")
            new_bdg = u4.selectbox("NOTE BADGE", ["GOOD WORKING", "PLEASE IMPROVEMENT", "NONE"], index=["GOOD WORKING", "PLEASE IMPROVEMENT", "NONE"].index(m_info["badge_text"]), key="quick_bdg")

            act1, act2 = st.columns([1.5, 8.5])
            if act1.button("UPDATE NOW", type="primary"):
                upd_rpm = int(m_info["rpm"]) if new_st == "Running" and int(m_info["rpm"]) > 0 else (2450 if new_st == "Running" else 0)
                upd_reason = "-" if new_st == "Running" else ("Tool Change" if new_st == "Idle" else "Coolant / Servo Alert")
                conn.execute(
                    """
                    UPDATE shopfloor_machines
                    SET operator_name = ?, status = ?, parts_count = ?, rpm = ?, badge_text = ?, status_reason = ?, last_sync = ?
                    WHERE machine_code = ?
                    """,
                    (new_op.strip() or m_info["operator_name"], new_st, int(new_pts), upd_rpm, new_bdg, upd_reason, format_time_24(), m_sel_code),
                )
                log_audit(conn, "shopfloor_machines", m_sel_code, "QUICK_UPDATE", f"{new_st} | PARTS:{new_pts}")
                conn.commit()
                st.session_state.selected_machine_action = None
                st.rerun()
            if act2.button("CLOSE"):
                st.session_state.selected_machine_action = None
                st.rerun()

# --- RENDER MACHINE CARDS GRID ---
num_cols = 6 if st.session_state.compact_mode else 4
rows_list = [filtered_df.iloc[i : i + num_cols] for i in range(0, len(filtered_df), num_cols)]

for chunk in rows_list:
    grid_cols = st.columns(num_cols)
    for idx, (_, m) in enumerate(chunk.iterrows()):
        with grid_cols[idx]:
            st_val = m["status"]
            card_cls = "m-card-running" if st_val == "Running" else ("m-card-idle" if st_val == "Idle" else "m-card-alarm")
            pill_cls = "st-running" if st_val == "Running" else ("st-idle" if st_val == "Idle" else "st-alarm")

            target_safe = max(int(m["target_qty"]), 1)
            parts_val = int(m["parts_count"])
            pct_val = min(100, int(round((parts_val / target_safe) * 100)))

            badge_html = ""
            if m["badge_text"] == "PLEASE IMPROVEMENT":
                badge_html = '<div class="msg-improve">💬 PLEASE IMPROVEMENT</div>'
            elif m["badge_text"] == "GOOD WORKING":
                badge_html = '<div class="msg-good">💬 GOOD WORKING</div>'

            st.markdown(
                f"""
                <div class="m-card {card_cls}">
                    <div class="m-header-row">
                        <span class="m-code">{m['machine_code']}</span>
                        <span class="st-pill {pill_cls}">{st_val}</span>
                    </div>
                    <div class="m-prog-txt">{m['machine_type']} • {m['program_name']}</div>
                    {badge_html}
                    <div class="op-label">ऑपरेटर</div>
                    <div class="op-name">{m['operator_name']}</div>
                    <div style="display:flex; justify-content:space-between; font-size:0.75rem; color:#94a3b8;">
                        <span>Progress</span>
                        <span>{parts_val}/{target_safe} ({pct_val}%)</span>
                    </div>
                    <div class="prog-track">
                        <div class="prog-fill" style="width:{pct_val}%;"></div>
                    </div>
                    <div class="metric-grid-3">
                        <div class="mini-box"><div class="mini-lbl">Parts</div><div class="mini-num">{parts_val}</div></div>
                        <div class="mini-box"><div class="mini-lbl">RPM</div><div class="mini-num">{int(m['rpm'])}</div></div>
                        <div class="mini-box"><div class="mini-lbl">OEE</div><div class="mini-num">{int(m['oee_pct'])}%</div></div>
                    </div>
                    <div class="m-footer">
                        <span>{m['status_reason']}</span>
                        <span>{m['last_sync']}</span>
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            btn_c1, btn_c2 = st.columns(2)
            if btn_c1.button("ऑप / प्रो", key=f"op_{m['machine_code']}", use_container_width=True):
                st.session_state.selected_machine_action = m["machine_code"]
                st.rerun()
            if btn_c2.button("💬 स्टेटस", key=f"st_{m['machine_code']}", use_container_width=True):
                next_st = "Idle" if st_val == "Running" else ("Alarm" if st_val == "Idle" else "Running")
                next_rpm = 2400 if next_st == "Running" else 0
                next_reason = "-" if next_st == "Running" else ("Tool Change" if next_st == "Idle" else "Coolant / Servo Alert")
                conn.execute(
                    "UPDATE shopfloor_machines SET status = ?, rpm = ?, status_reason = ?, last_sync = ? WHERE machine_code = ?",
                    (next_st, next_rpm, next_reason, format_time_24(), m["machine_code"]),
                )
                log_audit(conn, "shopfloor_machines", m["machine_code"], "TOGGLE_STATUS", f"NEW:{next_st}")
                conn.commit()
                st.rerun()

# --- LIVE AUTO-SIMULATION LOOP WHEN LIVE ON IS ACTIVE ---
if st.session_state.live_on:
    elapsed = pytime.time() - st.session_state.last_auto_tick
    interval = max(int(cfg["live_interval_sec"]), 3)
    if elapsed >= interval:
        st.session_state.last_auto_tick = pytime.time()
        running_rows = conn.execute(
            "SELECT machine_code, parts_count, target_qty FROM shopfloor_machines WHERE status = 'Running'"
        ).fetchall()
        if running_rows:
            picked = random.sample(running_rows, k=min(4, len(running_rows)))
            for r in picked:
                inc_parts = random.choice([1, 1, 2])
                new_p = min(int(r["target_qty"]), int(r["parts_count"]) + inc_parts)
                new_rpm = random.randint(2150, 3450)
                conn.execute(
                    "UPDATE shopfloor_machines SET parts_count = ?, rpm = ?, last_sync = ? WHERE machine_code = ?",
                    (new_p, new_rpm, format_time_24(), r["machine_code"]),
                )
            conn.commit()
        pytime.sleep(interval)
        st.rerun()