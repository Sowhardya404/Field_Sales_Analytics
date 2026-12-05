"""
activity.py
------------
Logs a sales activity (a visit, a lead generated, a call made, etc.) at a
location and time. Turned into a reusable function so the day-simulator
can call it directly instead of duplicating INSERT logic.

Usage:
    python activity.py                                        -> demo: adds 3 sample activities
    python activity.py "Visited Shop A" 22.575 88.367          -> name lat lon
"""

import sys
from datetime import datetime
from database import init_db, get_connection

DEMO_ACTIVITIES = [
    ("Visited Shop A", 22.5750, 88.3670),
    ("Visited Shop B", 22.5780, 88.3700),
    ("Lead Generated", 22.5800, 88.3740),
]


def log_activity(name, lat, lon, ts=None):
    init_db()
    ts = ts or str(datetime.now())
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO activity(activity_name, latitude, longitude, timestamp)
        VALUES(?, ?, ?, ?)
        """,
        (name, lat, lon, ts),
    )
    conn.commit()
    conn.close()
    print(f"Activity logged: {name} @ ({lat}, {lon}) at {ts}")


if __name__ == "__main__":
    if len(sys.argv) == 4:
        _, name, lat, lon = sys.argv
        log_activity(name, float(lat), float(lon))
    else:
        for name, lat, lon in DEMO_ACTIVITIES:
            log_activity(name, lat, lon)
