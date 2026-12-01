from datetime import date, datetime
import pandas as pd
import streamlit as st

from database import (
    calculate_oee,
    detect_shift,
    format_12hr,
    get_connection,
    init_db,
    log_audit,
    to_upper,
)
from reports import build_excel_report

st.set_page_config(page_title="SMART SAPRE TECH | CNC & VMC MES", page_icon="⚙️", layout="wide")


@st.cache_resource
def setup_database():
    init_db()
    return True


setup_database()

# Auto Uppercase visual styling for all text inputs
st.markdown(
    """
    <style>
    input[type="text"], textarea {
        text-transform: uppercase !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if "user" not in st.session_state:
    st.session_state.user = None

conn = get_connection()

# --- SIDEBAR: ID-BASED LOGIN ---
st.sidebar.title("🏭 SMART SAPRE TECH")
st.sidebar.subheader("🔐 ID LOGIN")

if st.session_state.user is None:
    emp_id_input = to_upper(st.sidebar.text_input("ENTER EMPLOYEE ID (E.G. ADM01, SUP01, OP101)"))
    if st.sidebar.button("LOGIN WITH ID", use_container_width=True):
        row = conn.execute(
            "SELECT * FROM users_master WHERE emp_id = ? AND active = 1", (emp_id_input,)
        ).fetchone()
        if row:
            st.session_state.user = dict(row)
            st.rerun()
        else:
            st.sidebar.error("INVALID OR INACTIVE EMPLOYEE ID")
else:
    u = st.session_state.user
    st.sidebar.success(f"USER: {u['full_name']}")
    st.sidebar.caption(f"ID: {u['emp_id']} | ROLE: {u['role']}")
    st.sidebar.caption(f"TIME: {format_12hr()} | {detect_shift()}")
    if st.sidebar.button("LOGOUT", use_container_width=True):
        st.session_state.user = None
        st.rerun()

if st.session_state.user is None:
    st.title("🏭 SMART SAPRE TECH — CNC & VMC (40+ MACHINES) LIVE MES")
    st.info("डाव्या बाजूला **Employee ID** टाकून लॉगिन करा (Demo IDs: `ADM01`, `SUP01`, `SUP02`, `OP101`).")
    st.stop()

role = st.session_state.user["role"]
current_emp_id = st.session_state.user["emp_id"]
current_emp_name = st.session_state.user["full_name"]

st.title(f"🏭 SMART SAPRE TECH — {format_12hr()} | {detect_shift()}")

tabs = st.tabs(
    [
        "📡 LIVE 40+ MACHINES",
        "📝 PRODUCTION & DOWNTIME ENTRY",
        "📊 OEE & ANALYTICS",
        "🛠️ TOOL LIFE & PM ALERTS",
        "📥 REPORTS & AUDIT LOG",
        "⚙️ ADMIN MASTERS",
    ]
)

# --- TAB 1: LIVE 40+ MACHINES ---
with tabs[0]:
    machines_df = pd.read_sql_query("SELECT * FROM machines_master ORDER BY machine_code", conn)
    logs_df = pd.read_sql_query("SELECT * FROM production_logs", conn)

    running_cnt = int((machines_df["status"] == "RUNNING").sum())
    idle_cnt = int((machines_df["status"] == "IDLE").sum())
    bd_cnt = int((machines_df["status"] == "BREAKDOWN").sum())
    total_ok = int(logs_df["ok_qty"].sum()) if not logs_df.empty else 0
    total_rej = int(logs_df["reject_qty"].sum()) if not logs_df.empty else 0
    avg_oee = round(float(logs_df["oee_pct"].mean()), 2) if not logs_df.empty else 0.0
    utilization = round((running_cnt / max(len(machines_df), 1)) * 100, 1)

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("TOTAL MACHINES", len(machines_df))
    c2.metric("🟢 RUNNING", running_cnt)
    c3.metric("🟡 IDLE / SETUP", idle_cnt)
    c4.metric("🔴 BREAKDOWN", bd_cnt)
    c5.metric("UTILIZATION %", f"{utilization}%")
    c6.metric("PLANT OEE %", f"{avg_oee}%")

    st.caption(f"TOTAL OK PARTS: {total_ok} | TOTAL REJECT PARTS: {total_rej}")

    status_filter = st.selectbox("FILTER MACHINES BY STATUS", ["ALL", "RUNNING", "IDLE", "BREAKDOWN"])
    filtered_m = machines_df if status_filter == "ALL" else machines_df[machines_df["status"] == status_filter]

    cols = st.columns(5)
    for idx, (_, m) in enumerate(filtered_m.iterrows()):
        with cols[idx % 5]:
            badge = "🟢" if m["status"] == "RUNNING" else ("🟡" if m["status"] == "IDLE" else "🔴")
            st.markdown(f"**{badge} {m['machine_code']}** ({m['machine_type']})")
            st.caption(f"{m['status']} | RUN: {m['running_hours']:.1f} HRS")

# --- TAB 2: PRODUCTION & DOWNTIME ENTRY ---
with tabs[1]:
    st.subheader("SHIFT PRODUCTION, PART COUNT & DOWNTIME LOG")
    m_list = [r["machine_code"] for r in conn.execute("SELECT machine_code FROM machines_master ORDER BY machine_code").fetchall()]
    p_rows = conn.execute("SELECT * FROM parts_master ORDER BY part_no").fetchall()
    p_map = {f"{r['part_no']} - {r['part_name']}": dict(r) for r in p_rows}

    with st.form("prod_entry_form", clear_on_submit=True):
        col1, col2, col3 = st.columns(3)
        log_date = col1.date_input("DATE", value=date.today())
        shift_choice = col1.selectbox(
            "SHIFT (AUTO DETECTED)",
            ["SHIFT 1", "SHIFT 2", "SHIFT 3"],
            index=["SHIFT 1", "SHIFT 2", "SHIFT 3"].index(detect_shift()),
        )
        machine_code = col1.selectbox("MACHINE NO", m_list)

        op_name_in = to_upper(col2.text_input("OPERATOR NAME", value=current_emp_name if role == "OPERATOR" else ""))
        work_order_in = to_upper(col2.text_input("WORK ORDER / JOB NO", placeholder="E.G. WO-2026-001"))
        selected_part_key = col2.selectbox("PART NAME", list(p_map.keys()))

        planned_mins = col3.number_input("PLANNED RUN MINS", min_value=1.0, max_value=720.0, value=480.0)
        target_qty = col3.number_input("TARGET QTY", min_value=1, max_value=100000, value=100)
        ok_qty = col3.number_input("COMPLETED (OK) PARTS", min_value=0, max_value=100000, value=85)

        col4, col5, col6 = st.columns(3)
        reject_qty = col4.number_input("REJECT / REWORK PARTS", min_value=0, max_value=100000, value=0)
        reject_reason_in = to_upper(col4.text_input("REJECTION REASON", value="NONE"))
        actual_cycle_sec = col4.number_input("ACTUAL CYCLE TIME (SEC)", min_value=1.0, max_value=10000.0, value=90.0)

        downtime_mins = col5.number_input("DOWNTIME (MINUTES)", min_value=0.0, max_value=720.0, value=0.0)
        downtime_reason_in = to_upper(
            col5.selectbox(
                "DOWNTIME REASON",
                [
                    "NONE",
                    "TOOL CHANGE / BREAK",
                    "SETTING / JOB CHANGE",
                    "MAINTENANCE / BREAKDOWN",
                    "POWER CUT",
                    "MATERIAL SHORTAGE",
                    "OPERATOR ABSENT",
                ],
            )
        )
        new_status = col6.selectbox("UPDATE MACHINE LIVE STATUS", ["RUNNING", "IDLE", "BREAKDOWN"])

        if st.form_submit_button("SAVE PRODUCTION & DOWNTIME RECORD", use_container_width=True):
            part_info = p_map[selected_part_key]
            oee_val = calculate_oee(
                planned_mins=planned_mins,
                downtime_mins=downtime_mins,
                std_cycle_sec=part_info["std_cycle_sec"],
                ok_qty=int(ok_qty),
                reject_qty=int(reject_qty),
            )
            now_12hr = format_12hr()
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO production_logs (
                    log_date, shift, machine_code, emp_id, operator_name, work_order,
                    part_no, part_name, planned_mins, target_qty, ok_qty, reject_qty,
                    reject_reason, actual_cycle_sec, downtime_mins, downtime_reason,
                    oee_pct, entry_time_12hr
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(log_date),
                    to_upper(shift_choice),
                    to_upper(machine_code),
                    current_emp_id,
                    op_name_in or current_emp_name,
                    work_order_in or "GENERAL",
                    part_info["part_no"],
                    part_info["part_name"],
                    float(planned_mins),
                    int(target_qty),
                    int(ok_qty),
                    int(reject_qty),
                    reject_reason_in or "NONE",
                    float(actual_cycle_sec),
                    float(downtime_mins),
                    downtime_reason_in,
                    oee_val,
                    now_12hr,
                ),
            )
            inserted_id = cur.lastrowid

            added_run_hrs = max((float(planned_mins) - float(downtime_mins)) / 60.0, 0.0)
            total_parts_made = int(ok_qty) + int(reject_qty)
            cur.execute(
                "UPDATE machines_master SET status = ?, running_hours = running_hours + ? WHERE machine_code = ?",
                (new_status, added_run_hrs, machine_code),
            )
            cur.execute(
                "UPDATE tool_life SET current_parts = current_parts + ? WHERE machine_code = ?",
                (total_parts_made, machine_code),
            )
            log_audit(
                conn,
                "production_logs",
                str(inserted_id),
                "INSERT",
                f"{machine_code} | OK:{ok_qty} | REJ:{reject_qty} | DT:{downtime_mins}M | OEE:{oee_val}%",
                current_emp_id,
            )
            conn.commit()
            st.success(f"SAVED RECORD #{inserted_id} AT {now_12hr} | OEE: {oee_val}%")

# --- TAB 3: OEE & ANALYTICS ---
with tabs[2]:
    df = pd.read_sql_query("SELECT * FROM production_logs ORDER BY id DESC", conn)
    if df.empty:
        st.info("अजून डेटा नोंदवलेला नाही. Tab 2 मधून पहिली एंट्री करा.")
    else:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("### TOP DOWNTIME REASONS (MINUTES)")
            dt_df = df[df["downtime_mins"] > 0].groupby("downtime_reason", as_index=False)["downtime_mins"].sum()
            if not dt_df.empty:
                st.bar_chart(dt_df.set_index("downtime_reason"))
            else:
                st.caption("NO DOWNTIME LOGGED YET")

        with c2:
            st.markdown("### OPERATOR-WISE OK PARTS")
            op_df = df.groupby("operator_name", as_index=False)["ok_qty"].sum()
            st.bar_chart(op_df.set_index("operator_name"))

        st.markdown("### SHIFT-WISE & BALANCE QTY SUMMARY")
        df["balance_qty"] = df["target_qty"] - df["ok_qty"]
        st.dataframe(
            df[
                [
                    "log_date",
                    "shift",
                    "machine_code",
                    "operator_name",
                    "part_name",
                    "target_qty",
                    "ok_qty",
                    "balance_qty",
                    "reject_qty",
                    "downtime_mins",
                    "oee_pct",
                    "entry_time_12hr",
                ]
            ],
            use_container_width=True,
        )

# --- TAB 4: TOOL LIFE & PM ALERTS ---
with tabs[3]:
    st.markdown("### TOOL LIFE COUNTER & ALERTS")
    t_df = pd.read_sql_query("SELECT * FROM tool_life ORDER BY machine_code", conn)
    t_df["usage_pct"] = ((t_df["current_parts"] / t_df["max_parts"].clip(lower=1)) * 100).round(1)
    t_df["alert"] = t_df["usage_pct"].apply(lambda x: "⚠️ CHANGE TOOL" if x >= 85 else "✅ OK")
    st.dataframe(t_df, use_container_width=True)

    reset_m = st.selectbox("RESET TOOL COUNTER FOR MACHINE", t_df["machine_code"].tolist())
    if st.button("MARK TOOL CHANGED (RESET TO 0)"):
        conn.execute("UPDATE tool_life SET current_parts = 0 WHERE machine_code = ?", (reset_m,))
        log_audit(conn, "tool_life", reset_m, "UPDATE", "TOOL COUNTER RESET TO 0", current_emp_id)
        conn.commit()
        st.success(f"TOOL COUNTER RESET FOR {reset_m}")
        st.rerun()

    st.markdown("### PREVENTIVE MAINTENANCE (PM) STATUS")
    m_pm_df = pd.read_sql_query("SELECT machine_code, machine_type, running_hours, pm_due_hours FROM machines_master", conn)
    m_pm_df["remaining_hrs"] = (m_pm_df["pm_due_hours"] - m_pm_df["running_hours"]).round(1)
    m_pm_df["pm_status"] = m_pm_df["remaining_hrs"].apply(lambda r: "🔧 PM DUE SOON" if r <= 50 else "✅ HEALTHY")
    st.dataframe(m_pm_df, use_container_width=True)

# --- TAB 5: REPORTS & AUDIT LOG ---
with tabs[4]:
    st.subheader("FILTER & EXPORT EXCEL REPORT (WITH SIGNATURE BLOCK)")
    rep_df = pd.read_sql_query("SELECT * FROM production_logs ORDER BY id DESC", conn)
    if not rep_df.empty:
        f_col1, f_col2 = st.columns(2)
        m_filter = f_col1.multiselect("FILTER BY MACHINE", sorted(rep_df["machine_code"].unique().tolist()))
        s_filter = f_col2.multiselect("FILTER BY SHIFT", sorted(rep_df["shift"].unique().tolist()))

        filtered_rep = rep_df.copy()
        if m_filter:
            filtered_rep = filtered_rep[filtered_rep["machine_code"].isin(m_filter)]
        if s_filter:
            filtered_rep = filtered_rep[filtered_rep["shift"].isin(s_filter)]

        st.dataframe(filtered_rep, use_container_width=True)
        excel_bytes = build_excel_report(filtered_rep)
        st.download_button(
            label="📥 DOWNLOAD EXCEL REPORT (.XLSX)",
            data=excel_bytes,
            file_name=f"SMART_SAPRE_TECH_REPORT_{datetime.now().strftime('%Y%m%d_%I%M%p')}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    else:
        st.info("NO DATA AVAILABLE FOR EXPORT.")

    st.subheader("AUDIT LOG (EDIT & CHANGE HISTORY)")
    audit_df = pd.read_sql_query("SELECT * FROM audit_logs ORDER BY id DESC LIMIT 100", conn)
    st.dataframe(audit_df, use_container_width=True)

# --- TAB 6: ADMIN MASTERS ---
with tabs[5]:
    if role != "ADMIN":
        st.warning("ONLY ADMIN (`ADM01`) CAN MANAGE MASTER DATA.")
    else:
        st.subheader("ADD NEW OPERATOR / USER")
        with st.form("add_user_form", clear_on_submit=True):
            u_id = to_upper(st.text_input("NEW EMPLOYEE ID", placeholder="E.G. OP104"))
            u_name = to_upper(st.text_input("FULL NAME", placeholder="E.G. SURAJ KULKARNI"))
            u_role = st.selectbox("ROLE", ["OPERATOR", "SUPERVISOR", "ADMIN"])
            if st.form_submit_button("ADD USER"):
                if u_id and u_name:
                    conn.execute(
                        "INSERT OR REPLACE INTO users_master VALUES (?, ?, ?, 1)",
                        (u_id, u_name, u_role),
                    )
                    log_audit(conn, "users_master", u_id, "UPSERT", f"NAME:{u_name} ROLE:{u_role}", current_emp_id)
                    conn.commit()
                    st.success(f"USER {u_id} ({u_name}) SAVED.")

        st.subheader("ADD NEW PART TO MASTER")
        with st.form("add_part_form", clear_on_submit=True):
            p_no = to_upper(st.text_input("PART NO", placeholder="E.G. PRT-1004"))
            p_name = to_upper(st.text_input("PART NAME", placeholder="E.G. SPINDLE SHAFT"))
            c_name = to_upper(st.text_input("CUSTOMER NAME", placeholder="E.G. SAPRE PRECISION"))
            cyc_sec = st.number_input("STANDARD CYCLE TIME (SEC)", min_value=1, max_value=10000, value=60)
            t_limit = st.number_input("TOOL LIFE LIMIT (PARTS)", min_value=10, max_value=50000, value=500)
            if st.form_submit_button("ADD PART"):
                if p_no and p_name:
                    conn.execute(
                        "INSERT OR REPLACE INTO parts_master VALUES (?, ?, ?, ?, ?)",
                        (p_no, p_name, c_name or "INTERNAL", int(cyc_sec), int(t_limit)),
                    )
                    log_audit(conn, "parts_master", p_no, "UPSERT", f"PART:{p_name} CYC:{cyc_sec}S", current_emp_id)
                    conn.commit()
                    st.success(f"PART {p_no} ({p_name}) ADDED.")