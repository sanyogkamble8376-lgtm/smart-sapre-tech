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


def detect_shift(dt: datetime | None = None) -> str:
    current_time = (dt or datetime.now()).time()
    if time(7, 0) <= current_time < time(15, 30):
        return "SHIFT 1"
    elif time(15, 30) <= current_time or current_time == time(0, 0):
        return "SHIFT 2"
    else:
        return "SHIFT 3"


def to_upper(val: str | None) -> str:
    return (val or "").strip().upper()


def log_audit(conn, table_name: str, record_id: str, action: str, details: str, emp_id: str):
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
            to_upper(emp_id),
            format_12hr(),
        ),
    )


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS users_master (
            emp_id TEXT PRIMARY KEY,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL,
            active INTEGER DEFAULT 1
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS machines_master (
            machine_code TEXT PRIMARY KEY,
            machine_type TEXT NOT NULL,
            status TEXT DEFAULT 'RUNNING',
            running_hours REAL DEFAULT 0.0,
            pm_due_hours REAL DEFAULT 500.0
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS parts_master (
            part_no TEXT PRIMARY KEY,
            part_name TEXT NOT NULL,
            customer_name TEXT NOT NULL,
            std_cycle_sec INTEGER NOT NULL,
            tool_life_limit INTEGER NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS tool_life (
            machine_code TEXT PRIMARY KEY,
            tool_code TEXT NOT NULL,
            current_parts INTEGER DEFAULT 0,
            max_parts INTEGER DEFAULT 500
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS production_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            log_date TEXT NOT NULL,
            shift TEXT NOT NULL,
            machine_code TEXT NOT NULL,
            emp_id TEXT NOT NULL,
            operator_name TEXT NOT NULL,
            work_order TEXT NOT NULL,
            part_no TEXT NOT NULL,
            part_name TEXT NOT NULL,
            planned_mins REAL NOT NULL,
            target_qty INTEGER NOT NULL,
            ok_qty INTEGER NOT NULL,
            reject_qty INTEGER NOT NULL,
            reject_reason TEXT NOT NULL,
            actual_cycle_sec REAL NOT NULL,
            downtime_mins REAL NOT NULL,
            downtime_reason TEXT NOT NULL,
            oee_pct REAL NOT NULL,
            entry_time_12hr TEXT NOT NULL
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

    users = [
        ("ADM01", "SANYOG KAMBLE", "ADMIN", 1),
        ("SUP01", "RUSHABH SHINDE", "SUPERVISOR", 1),
        ("SUP02", "NITIN KUMBHAR", "SUPERVISOR", 1),
        ("OP101", "AMOL PATIL", "OPERATOR", 1),
        ("OP102", "VIKAS JADHAV", "OPERATOR", 1),
        ("OP103", "RAHUL MORE", "OPERATOR", 1),
    ]
    for u in users:
        cur.execute("INSERT OR IGNORE INTO users_master VALUES (?, ?, ?, ?)", u)

    # 40 Machines (25 CNC + 15 VMC)
    for i in range(1, 26):
        m_code = f"CNC-{i:02d}"
        cur.execute(
            "INSERT OR IGNORE INTO machines_master VALUES (?, ?, ?, ?, ?)",
            (m_code, "CNC", "RUNNING", 120.0 + i * 7.5, 500.0),
        )
        cur.execute(
            "INSERT OR IGNORE INTO tool_life VALUES (?, ?, ?, ?)",
            (m_code, f"T0{((i - 1) % 8) + 1}", (i * 22) % 480, 500),
        )

    for i in range(1, 16):
        m_code = f"VMC-{i:02d}"
        cur.execute(
            "INSERT OR IGNORE INTO machines_master VALUES (?, ?, ?, ?, ?)",
            (m_code, "VMC", "RUNNING", 95.0 + i * 9.0, 450.0),
        )
        cur.execute(
            "INSERT OR IGNORE INTO tool_life VALUES (?, ?, ?, ?)",
            (m_code, f"EM0{((i - 1) % 6) + 1}", (i * 28) % 390, 400),
        )

    parts = [
        ("PRT-1001", "FLANGE HOUSING", "APEX AUTO", 90, 500),
        ("PRT-1002", "VALVE BODY", "WESTERN HYDRAULICS", 120, 400),
        ("PRT-1003", "GEAR BLANK", "SAHYADRI GEARS", 75, 600),
    ]
    for p in parts:
        cur.execute("INSERT OR IGNORE INTO parts_master VALUES (?, ?, ?, ?, ?)", p)

    conn.commit()
    conn.close()


def calculate_oee(planned_mins: float, downtime_mins: float, std_cycle_sec: float, ok_qty: int, reject_qty: int) -> float:
    planned_mins = max(planned_mins, 1.0)
    operating_mins = max(planned_mins - downtime_mins, 0.0)
    availability = operating_mins / planned_mins

    total_parts = ok_qty + reject_qty
    if operating_mins > 0 and total_parts > 0:
        performance = min((total_parts * std_cycle_sec) / (operating_mins * 60.0), 1.0)
    else:
        performance = 0.0

    quality = (ok_qty / total_parts) if total_parts > 0 else 0.0
    return round(availability * performance * quality * 100.0, 2)