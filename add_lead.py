"""
add_lead.py
------------
Adds (or updates) a named location of interest — a shop, prospect, client site.

BUG THIS FIXES:
The original script had one hardcoded INSERT, so running it twice created two
duplicate "Shop A" rows (this had already happened in the uploaded sales.db).
`leads.lead_name` is now UNIQUE and this does an upsert: same name -> updates
its coordinates instead of duplicating it.

Usage:
    python add_lead.py                                  -> demo: adds "Shop A"
    python add_lead.py "New Prospect" 22.590 88.400      -> name lat lon
"""

import sys
from datetime import datetime
from database import init_db, get_connection

DEMO_LEAD = ("Shop A", 22.5750, 88.3670)


def add_lead(name, lat, lon, ts=None):
    init_db()
    ts = ts or str(datetime.now())
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO leads(lead_name, latitude, longitude, timestamp)
        VALUES(?, ?, ?, ?)
        ON CONFLICT(lead_name) DO UPDATE SET
            latitude=excluded.latitude,
            longitude=excluded.longitude,
            timestamp=excluded.timestamp
        """,
        (name, lat, lon, ts),
    )
    conn.commit()
    conn.close()
    print(f"Lead saved: {name} @ ({lat}, {lon})")


if __name__ == "__main__":
    if len(sys.argv) == 4:
        _, name, lat, lon = sys.argv
        add_lead(name, float(lat), float(lon))
    else:
        add_lead(*DEMO_LEAD)
