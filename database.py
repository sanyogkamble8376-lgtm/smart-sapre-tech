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

    sync_time = "14:39:36"

    # Exact data for CNC-01 to CNC-08 matching the presentation slide
    exact_cnc = [
        ("CNC-01", "CNC Turning", "O1010_PART_01.NC", "राहुल पाटील", "Running", 89, 200, 2307, 81, "NONE", "-", sync_time),
        ("CNC-02", "CNC Turning", "O1020_PART_02.NC", "अमित जाधव", "Running", 119, 200, 2167, 68, "PLEASE IMPROVEMENT", "-", sync_time),
        ("CNC-03", "CNC Turning", "O1030_PART_03.NC", "सुरेश शिंदे", "Running", 92, 200, 3096, 75, "NONE", "-", sync_time),
        ("CNC-04", "CNC Turning", "O1040_PART_04.NC", "विक्रम माने", "Running", 160, 200, 2402, 87, "GOOD WORKING", "-", sync_time),
        ("CNC-05", "CNC Turning", "O1050_PART_05.NC", "संदीप पवार", "Idle", 110, 200, 0, 74, "NONE", "Tool Change", sync_time),
        ("CNC-06", "CNC Turning", "O1060_PART_06.NC", "संदीप पवार", "Running", 145, 200, 2650, 85, "GOOD WORKING", "-", sync_time),
        ("CNC-07", "CNC Turning", "O1070_PART_07.NC", "योगेश देशमुख", "Idle", 98, 200, 0, 71, "NONE", "Inspection", sync_time),
        ("CNC-08", "CNC Turning", "O1080_PART_08.NC", "नितीन चव्हाण", "Running", 132, 200, 2780, 82, "NONE", "-", sync_time),
    ]

    for row in exact_cnc:
        cur.execute(
            """
            INSERT INTO shopfloor_machines (
                machine_code, machine_type, program_name, operator_name, status,
                parts_count, target_qty, rpm, oee_pct, badge_text, status_reason, last_sync
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            row,
        )

    # Remaining 12 CNC machines (CNC-09 to CNC-20)
    # Total parts across all 40 machines = 4,338; Running = 32; Idle = 3; Alarm = 5
    extra_ops = ["राहुल पाटील", "अमित जाधव", "सुरेश शिंदे", "विक्रम माने", "संदीप पवार", "योगेश देशमुख", "नितीन चव्हाण", "विशाल गायकवाड"]
    cnc_extra_parts = [110, 110, 110, 110, 110, 110, 110, 110, 110, 110, 110, 110]  # 12 * 110 = 1,320

    for idx in range(9, 21):
        code = f"CNC-{idx:02d}"
        prog = f"O{1000 + idx * 10}_PART_{idx:02d}.NC"
        op_name = extra_ops[(idx - 1) % len(extra_ops)]
        status = "Alarm" if idx in (11, 18) else "Running"
        rpm = 0 if status == "Alarm" else 2200 + ((idx * 120) % 1200)
        reason = "Coolant / Servo Alert" if status == "Alarm" else "-"
        parts = cnc_extra_parts[idx - 9]
        oee = 72 + (idx % 16)
        cur.execute(
            """
            INSERT INTO shopfloor_machines (
                machine_code, machine_type, program_name, operator_name, status,
                parts_count, target_qty, rpm, oee_pct, badge_text, status_reason, last_sync
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (code, "CNC Turning", prog, op_name, status, parts, 200, rpm, oee, "NONE", reason, sync_time),
        )

    # 20 VMC machines (VMC-01 to VMC-20) -> 20 * 105 = 2,100 parts
    # Running = 17, Idle = 0, Alarm = 3 (total Running = 32, Idle = 3, Alarm = 5)
    for idx in range(1, 21):
        code = f"VMC-{idx:02d}"
        m_type = "VMC 4-Axis" if idx % 2 == 0 else "VMC 3-Axis"
        prog = f"O{1150 + idx * 10}_PART_{idx:02d}.NC"
        op_name = extra_ops[(idx + 2) % len(extra_ops)]
        status = "Alarm" if idx in (1, 4, 6) else "Running"
        rpm = 0 if status == "Alarm" else 2350 + ((idx * 130) % 1300)
        reason = "Coolant / Servo Alert" if status == "Alarm" else "-"
        oee = 74 + (idx % 18)
        cur.execute(
            """
            INSERT INTO shopfloor_machines (
                machine_code, machine_type, program_name, operator_name, status,
                parts_count, target_qty, rpm, oee_pct, badge_text, status_reason, last_sync
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (code, m_type, prog, op_name, status, 105, 120, rpm, oee, "NONE", reason, sync_time),
        )


def init_db(force_reset: bool = False):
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
    if existing_count == 0 or force_reset:
        seed_default_40_machines(cur)

    conn.commit()
    conn.close()