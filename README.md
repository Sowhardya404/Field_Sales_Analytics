<<<<<<< HEAD
# Field Day Review

A field-sales operations dashboard for managers reviewing a representative's day. It reconciles planned visits with GPS-detected stops, shows the route against an assigned geofence, and surfaces missed visits, territory exceptions, and GPS coverage gaps.

The project includes a deterministic demo-data generator so the review workflow can be explored without real employee location data. [Open the hosted demo](https://fieldsalesanalytics-gx98bxar7p5uo6qbv8a4ew.streamlit.app/) (availability depends on the existing deployment).

## Manager workflow

1. Choose a field date from the sidebar.
2. Review planned leads and whether each visit was detected on that date.
3. Inspect the route map and territory status.
4. Review exceptions, GPS coverage, and route distance.
5. Open multi-day trends or download the daily and lead summaries.

Demo data is never generated automatically. On an empty database, use **Load 14-day demo data**. Replacing existing tracking records requires an explicit checkbox and button action.

## Run locally

Requires Python 3.11 or newer.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

The app creates `sales.db` next to the source file by default. Set `SALES_DB_PATH` to use another location, for example:

```bash
# PowerShell
$env:SALES_DB_PATH = "$PWD\local-data\sales.db"
streamlit run app.py
```

## What the metrics mean

- **Visit completed:** a detected stop is matched to the planned lead on the same date. The current match uses the nearest known lead within 200 meters.
- **Missed visit:** a planned lead/date pair with no matched stop on that date.
- **Unplanned visit:** a detected stop matched to a known lead that had no plan for that date.
- **Stop:** a sequence of GPS samples within 70 meters, lasting at least 8 minutes. A gap over 15 minutes splits the sequence.
- **Territory compliance:** estimated from GPS intervals no longer than 15 minutes. Each eligible interval is sampled at roughly one-minute steps; longer gaps are excluded from the compliance denominator.
- **GPS coverage:** eligible observed intervals divided by the interval between the first and last GPS samples. It does not include time before the first or after the last sample.
- **Route distance:** sum of consecutive GPS distances when the samples are no more than 15 minutes apart. Distance across longer gaps is omitted.

The assigned territory currently uses a center point and radius, rendered as a circle. It is not a custom polygon geofence.

## Project structure

| File | Responsibility |
| --- | --- |
| `app.py` | Manager's field-day review and multi-day trends in Streamlit |
| `analytics.py` | Stop detection, territory estimates, plan reconciliation, and KPI aggregation |
| `database.py` | SQLite schema, connection setup, and tracking-data reset helpers |
| `simulator.py` | Reproducible multi-day synthetic GPS and visit data |
| `mapping.py` | Shared Folium route, lead, stop, and geofence map |
| `map_generator.py` | Export the latest recorded field day's map as `sales_route.html` |
| `territory.py` | Configure the single active circular territory |
| `add_lead.py` | Add or update a lead location |
| `activity.py` | Record a named activity at a location and time |
| `territory_check.py` | Print a point-by-point command-line territory audit |

## Data model

SQLite stores GPS samples (`gps_logs`), reference locations (`leads`), activity records (`activity`), one active territory (`territory`), and planned lead/date pairs (`planned_visits`). Timestamps are stored as ISO-formatted text. Use synthetic data in public demos; real GPS trails can reveal sensitive employee location information.

## Known limitations

- Stop detection and lead matching are heuristic; GPS noise and overlapping lead locations can produce false matches.
- Compliance is an estimate based on sampled GPS intervals, not a proof of the exact route between points.
- There is one active circular territory and one representative's dataset; user accounts, multiple reps, and role-based access are not implemented.
- SQLite is suitable for the local demo, but a hosted multi-user deployment needs durable managed storage and access controls.
=======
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

>>>>>>> d4cd2ce076dbbb594345bd73a20f8b9a0e0f114e
