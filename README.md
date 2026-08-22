# Field Sales Territory Verification & Analytics

A simple, local toolkit for simulating, verifying, and analyzing field-sales GPS traces against assigned territories and leads. The project includes a data simulator, geospatial matching & verification, KPI analytics, and a Streamlit dashboard to explore results.

Why this repo exists (simple): help product and operations teams check whether field visits happened where and when they were supposed to, and to surface easy to understand KPIs over days and weeks.


## Quick highlights

- Simulate multi-day GPS traces with `simulator.py`.
- Store and inspect events using the lightweight `database.py` helpers.
- Verify visits against assigned geofenced `territory.py` and `mapping.py` logic.
- Compute daily/weekly KPIs in `analytics.py` (dwell time, visit frequency, missed planned visits, busiest hours, territory compliance, distance/time summaries).
- Explore results interactively in a Streamlit app (`app.py`) and export CSVs.


## Files overview (simple description)

- `simulator.py` — creates synthetic GPS logs spanning days for testing and demos.
- `database.py` — simple persistence helpers and schema (including `planned_visits`).
- `activity.py` — functions for stop/visit detection from raw GPS points.
- `mapping.py` — helpers to match GPS clusters to known leads and addresses.
- `territory.py` — geofence shapes and territory membership checks.
- `territory_check.py` — higher-level territory compliance checks and summaries.
- `analytics.py` — KPI calculations and aggregation helpers using pandas.
- `map_generator.py` — build map visualizations (static or embedded) used by the dashboard.
- `add_lead.py` — small helper to add a new lead to the local dataset.
- `app.py` — Streamlit dashboard that presents verification and analytics views.
- `README.md` — this document.


## Getting started (local, minimal)

1. Generate demo data (optional but useful):

```bash
python simulator.py
```

2. Run the Streamlit app and open the UI in your browser:

```bash
streamlit run app.py
```

The dashboard has two main tabs: a Daily Route Verification view (see where GPS traces fall relative to leads/territories) and a Multi-Day Analytics view (KPIs, charts, CSV export).


## Usage notes (simple explanations)

- Simulator: produces synthetic GPS traces across multiple days and seeds the local dataset if there is not enough historical data. Use it for demos and testing.
- Verification: the code matches detected stops to leads (closest known location) and checks whether the stop lies inside the assigned territory polygon.
- Analytics: `analytics.py` exposes functions you can call directly to get per-day, per-lead, and aggregated KPIs. The Streamlit app simply calls these functions and renders results.


## Typical workflow (what happens to the data)

1. Raw GPS logs (or simulator output) → 2. Stop/visit detection (`activity.py`) → 3. Lead matching (`mapping.py`) → 4. Territory classification (`territory.py`) → 5. KPI aggregation (`analytics.py`) → 6. Display & export (`app.py`, `map_generator.py`).


## Dependencies

See `requirements.txt` for the exact pinned packages. Key libraries used:

- `pandas` — data manipulation and aggregation
- `geopandas` / `shapely` — simple geospatial operations (if used)
- `streamlit` — lightweight web UI for the dashboard
- `numpy` — numeric helpers


## Configuration & data

- The project uses local files (CSV/SQLite or similar via `database.py`) for data storage. Look inside `database.py` for the concrete schema and how `planned_visits` are represented.
- To adapt the project to real data, replace the simulator input with your GPS traces and ensure timestamps and coordinate formats match the detection logic in `activity.py`.

## Live Demo
- View live Dashboard : https://fieldsalesanalytics-gx98bxar7p5uo6qbv8a4ew.streamlit.app/
## For developers / extending the project

- Add a new KPI: implement the aggregation in `analytics.py`, add a small unit test (if you keep tests), and expose it in `app.py` UI.
- Replace the mock territory shapes with real polygons by updating `territory.py` or loading GeoJSON in `map_generator.py`.
- If you want persistent production storage, swap `database.py` to point to Postgres or another DB and add migration/schema code.

