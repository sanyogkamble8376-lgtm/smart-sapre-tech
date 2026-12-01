import sqlite3
from datetime import datetime, time

DB_NAME = "smart_sapre_tech.db"


def get_connection():
    conn = sqlite3.connect(DB_NAME, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def format_12hr(dt: datetime | None = None) -> str:
    dt = dt or datetime.now()
    return dt.strftime("%I:%M:%S %p")


def format_time_24(dt: datetime | None = None) -> str:
    dt = dt or datetime.now()
    return dt.strftime("%H:%M:%S")


def detect_shift_label(dt: datetime | None = None) -> str:
    current_time = (dt or datetime.now()).time()
    if time(8, 0) <= current_time < time(16, 0):
        return "Shift 1 (Morning: 8 AM - 4 PM)"
    elif time(16, 0) <= current_time or current_time == time(0, 0):
        return "Shift 2 (Evening: 4 PM - 12 AM)"
    else:
        return "Shift 3 (Night: 12 AM - 8 AM)"


def to_upper(val: str | None) -> str:
    return (val or "").strip().upper()


def log_audit(conn, table_name: str, record_id: str, action: str, details: str, actor: str = "SYSTEM"):
    conn.execute(
        """
        INSERT INTO audit_logs (table_name, record_id, action, details, changed_by, timestamp_12hr)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            to_upper(table_name),
            to_upper(str(record_id)),
            to_upper(action),
            to_upper(details),
            to_upper(actor),
            format_12hr(),
        ),
    )


def seed_default_40_machines(cur):
    cur.execute("DELETE FROM shopfloor_machines")

    operators = [
        "राहुल पाटील",
        "अमित जाधव",
        "सुरेश शिंदे",
        "विक्रम माने",
        "संदीप पवार",
        "योगेश देशमुख",
        "नितीन चव्हाण",
        "विशाल गायकवाड",
    ]
    badges = ["GOOD WORKING", "PLEASE IMPROVEMENT", "NONE", "GOOD WORKING", "PLEASE IMPROVEMENT"]

    # 20 CNC Machines (CNC-01 to CNC-20)
    for idx in range(1, 21):
        code = f"CNC-{idx:02d}"
        m_type = "CNC Turning"
        prog = f"O{1000 + idx * 10}_PART_{idx:02d}.NC"
        op_name = operators[(idx - 1) % len(operators)]

        if idx in (5, 7, 14):
            status = "Idle"
            rpm = 0
            reason = "Tool Change" if idx in (5, 14) else "Inspection"
            badge = "PLEASE IMPROVEMENT" if idx == 5 else "NONE"
            target = 200
            parts = 120 + idx * 3
            oee = 72 + (idx % 12)
        elif idx in (11, 18, 19):
            status = "Alarm"
            rpm = 0
            reason = "Coolant / Servo Alert"
            badge = "PLEASE IMPROVEMENT" if idx == 11 else "GOOD WORKING"
            target = 200
            parts = 105 + idx * 2
            oee = 70 + (idx % 15)
        else:
            status = "Running"
            rpm = 2100 + ((idx * 137) % 1350)
            reason = "-"
            badge = badges[idx % len(badges)]
            target = 200
            parts = min(target, 75 + ((idx * 19) % 120))
            oee = 68 + ((idx * 7) % 24)

        cur.execute(
            """
            INSERT INTO shopfloor_machines (
                machine_code, machine_type, program_name, operator_name, status,
                parts_count, target_qty, rpm, oee_pct, badge_text, status_reason, last_sync
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (code, m_type, prog, op_name, status, parts, target, rpm, oee, badge, reason, format_time_24()),
        )

    # 20 VMC Machines (VMC-01 to VMC-20)
    for idx in range(1, 21):
        code = f"VMC-{idx:02d}"
        m_type = "VMC 4-Axis" if idx % 2 == 0 else "VMC 3-Axis"
        prog = f"O{1150 + idx * 10}_PART_{idx:02d}.NC"
        op_name = operators[(idx + 2) % len(operators)]

        if idx == 2:
            status = "Idle"
            rpm = 0
            reason = "Job Loading"
            badge = "NONE"
            target = 120
            parts = 61
            oee = 83
        elif idx in (1, 4, 6):
            status = "Alarm"
            rpm = 0
            reason = "Coolant / Servo Alert"
            badge = "GOOD WORKING" if idx == 6 else "PLEASE IMPROVEMENT"
            target = 120
            parts = 84 + idx * 6
            oee = 72 + idx * 7
        else:
            status = "Running"
            rpm = 2250 + ((idx * 151) % 1450)
            reason = "-"
            badge = badges[(idx + 1) % len(badges)]
            target = 120
            parts = min(target, 55 + ((idx * 13) % 65))
            oee = 71 + ((idx * 6) % 22)

        cur.execute(
            """
            INSERT INTO shopfloor_machines (
                machine_code, machine_type, program_name, operator_name, status,
                parts_count, target_qty, rpm, oee_pct, badge_text, status_reason, last_sync
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (code, m_type, prog, op_name, status, parts, target, rpm, oee, badge, reason, format_time_24()),
        )


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS shopfloor_machines (
            machine_code TEXT PRIMARY KEY,
            machine_type TEXT NOT NULL,
            program_name TEXT NOT NULL,
            operator_name TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Running',
            parts_count INTEGER NOT NULL DEFAULT 0,
            target_qty INTEGER NOT NULL DEFAULT 200,
            rpm INTEGER NOT NULL DEFAULT 0,
            oee_pct INTEGER NOT NULL DEFAULT 0,
            badge_text TEXT NOT NULL DEFAULT 'NONE',
            status_reason TEXT NOT NULL DEFAULT '-',
            last_sync TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS shopfloor_settings (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            plant_name TEXT NOT NULL,
            version_tag TEXT NOT NULL,
            live_interval_sec INTEGER NOT NULL DEFAULT 3,
            away_alert_sec INTEGER NOT NULL DEFAULT 9,
            notice_text TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            table_name TEXT NOT NULL,
            record_id TEXT NOT NULL,
            action TEXT NOT NULL,
            details TEXT NOT NULL,
            changed_by TEXT NOT NULL,
            timestamp_12hr TEXT NOT NULL
        )
    """)

    cur.execute("""
        INSERT OR IGNORE INTO shopfloor_settings (
            id, plant_name, version_tag, live_interval_sec, away_alert_sec, notice_text
        ) VALUES (?, ?, ?, ?, ?, ?)
    """, (
        1,
        "Shiroli MIDC Shopfloor",
        "v2.7 • 40 Max",
        3,
        9,
        "SHIFT HANDOVER & TOOL CHECK AT EVERY 2 HOURS - SAPRE PRECISION TECHNOLOGIES",
    ))

    existing_count = cur.execute("SELECT COUNT(*) FROM shopfloor_machines").fetchone()[0]
    if existing_count == 0:
        seed_default_40_machines(cur)

    conn.commit()
    conn.close()