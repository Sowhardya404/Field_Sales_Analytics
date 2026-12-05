"""
map_generator.py
------------------
Exports the same map shown in the Streamlit dashboard to a standalone
sales_route.html file (useful for sharing without running Streamlit).
Now built from the shared analytics.py + mapping.py so it never drifts
out of sync with app.py the way the two used to.
"""

from database import init_db
from analytics import available_dates, summarize_day
from mapping import build_map

if __name__ == "__main__":
    init_db()
    dates = available_dates()
    if not dates:
        raise SystemExit("No field-day GPS data is available. Load demo data or add GPS logs first.")
    summary = summarize_day(dates[-1])
    m = build_map(summary)
    m.save("sales_route.html")
    print("Map Created: sales_route.html")
