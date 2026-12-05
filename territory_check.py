"""
territory_check.py
--------------------
Standalone audit CLI: prints VALID / OUTSIDE TERRITORY for every raw GPS
ping (not just stops) — useful for a quick sanity check on the full route,
separate from the dwell-time analysis in analytics.py.

BUG THIS FIXES: originally called cursor.fetchone() with no ORDER BY, and had
no handling for a missing/empty territory table (which was the actual state
of the uploaded database — it would have crashed with a TypeError).
"""

from database import get_connection, init_db
from analytics import fetch_gps_points, territory_status, fetch_territory

if __name__ == "__main__":
    init_db()
    conn = get_connection()
    territory = fetch_territory(conn)
    points = fetch_gps_points(conn)
    conn.close()

    if territory is None:
        print("No territory configured yet — run territory.py first.")
    elif not points:
        print("No GPS logs yet — run simulator.py first.")
    else:
        print(f"Territory: {territory['name']} (radius {territory['radius_km']} km)\n")
        for ts, lat, lon in points:
            inside, dist_km = territory_status(lat, lon, territory)
            status = "VALID" if inside else "OUTSIDE TERRITORY"
            print(f"{ts.strftime('%H:%M:%S')}  ({lat:.4f}, {lon:.4f})  {dist_km} km  -> {status}")
