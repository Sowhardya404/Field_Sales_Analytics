"""
territory.py
-------------
Defines the geofence a salesman is assigned to. Only one active territory
is supported (matches the original design) but it's now a reusable function
plus a CLI, instead of one hardcoded INSERT.

Usage:
    python territory.py                                   -> sets default (Salt Lake, 3 km)
    python territory.py "Salt Lake" 22.5726 88.3639 3      -> name lat lon radius_km
"""

import sys
from database import init_db, get_connection

DEFAULT_TERRITORY = ("Salt Lake", 22.5726, 88.3639, 3.0)


def set_territory(name, lat, lon, radius_km):
    init_db()
    conn = get_connection()
    cursor = conn.cursor()
    # Single active territory: clear old one, insert the new one.
    cursor.execute("DELETE FROM territory")
    cursor.execute(
        """
        INSERT INTO territory(id, territory_name, center_lat, center_lon, radius_km)
        VALUES(1, ?, ?, ?, ?)
        """,
        (name, lat, lon, radius_km),
    )
    conn.commit()
    conn.close()
    print(f"Territory set: {name} @ ({lat}, {lon}), radius {radius_km} km")


if __name__ == "__main__":
    if len(sys.argv) == 5:
        _, name, lat, lon, radius_km = sys.argv
        set_territory(name, float(lat), float(lon), float(radius_km))
    else:
        set_territory(*DEFAULT_TERRITORY)
