"""
database.py
------------
Single source of truth for the SQLite schema.
"""

<<<<<<< HEAD
import os
import sqlite3
from pathlib import Path

DB_PATH = Path(
    os.environ.get(
        "SALES_DB_PATH",
        str(Path(__file__).resolve().with_name("sales.db")),
    )
)


def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
=======
import sqlite3

DB_PATH = "sales.db"


def get_connection():
>>>>>>> d4cd2ce076dbbb594345bd73a20f8b9a0e0f114e
    return sqlite3.connect(DB_PATH)


def init_db():
    """Create every table used by the app, idempotently."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS gps_logs(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        latitude REAL,
        longitude REAL,
        timestamp TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS leads(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        lead_name TEXT UNIQUE,
        latitude REAL,
        longitude REAL,
        timestamp TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS activity(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        activity_name TEXT,
        latitude REAL,
        longitude REAL,
        timestamp TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS territory(
        id INTEGER PRIMARY KEY,
        territory_name TEXT,
        center_lat REAL,
        center_lon REAL,
        radius_km REAL
    )
    """)

    # New: an explicit plan lets us distinguish a real visit from a missed visit.
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS planned_visits(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        lead_name TEXT,
        visit_date TEXT,
        planned INTEGER DEFAULT 1,
        UNIQUE(lead_name, visit_date)
    )
    """)

    conn.commit()
    conn.close()


def reset_tracking_data():
    """Clear multi-day tracking/simulation data while keeping reference data."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM gps_logs")
    cursor.execute("DELETE FROM activity")
    cursor.execute("DELETE FROM planned_visits")
    conn.commit()
    conn.close()


def reset_day_data():
    """Backward-compatible alias for the old single-day simulator."""
    reset_tracking_data()


if __name__ == "__main__":
    init_db()
    print("Database Ready (gps_logs, leads, activity, territory, planned_visits)")
