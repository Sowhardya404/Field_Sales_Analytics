# Field Day Review

Field Day Review is a field-sales analytics dashboard for reviewing planned visits alongside GPS-recorded routes. It helps managers explore detected stops, territory status, visit outcomes, and gaps in GPS coverage.

[Open the hosted demo](https://fieldsalesanalytics-gx98bxar7p5uo6qbv8a4ew.streamlit.app/) (availability depends on the deployment).

## Features

- Review a selected field day, its planned leads, and detected visits.
- View GPS routes, leads, detected stops, and the assigned territory on an interactive map.
- Highlight missed and unplanned visits, out-of-territory stops, unmatched stops, and long GPS gaps.
- Explore daily, weekly, per-lead, and hourly summaries.
- Download daily and lead-level summaries as CSV files.
- Generate reproducible synthetic data for demonstrations without using real employee location data.

## Quick start

Requires Python 3.11 or newer.

1. Open a terminal in the project directory.
2. Create a virtual environment:

   ```powershell
   python -m venv .venv
   ```

3. Install dependencies and start the dashboard.

   **Windows PowerShell**

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   .\.venv\Scripts\python.exe -m streamlit run app.py
   ```

   ### macOS or Linux

   ```bash
   .venv/bin/python -m pip install -r requirements.txt
   .venv/bin/python -m streamlit run app.py
   ```

Streamlit opens the app in your browser, usually at `http://localhost:8501`.

### Load demonstration data

Demo data is not generated automatically. If there are no field days to review, select **Load 14-day demo data** in the sidebar. If tracking records already exist but there are no reviewable dates, the app asks for confirmation before replacing them.

## How to use the dashboard

1. Select a field date from the sidebar.
2. Review planned leads and whether matching visits were detected.
3. Inspect the route map, territory status, GPS coverage, and exceptions.
4. Turn on **Show multi-day performance trends** for historical summaries.
5. Use the download buttons to export daily or lead-level CSV files.

## Analytics and definitions

- **Completed visit:** a detected stop matched to a planned lead on the same date.
- **Missed visit:** a planned lead/date pair with no matching detected stop.
- **Unplanned visit:** a detected stop matched to a known lead that was not planned for that date.
- **Stop detection:** consecutive GPS samples are grouped while they remain within 70 meters of the cluster centroid. A stop must last at least 8 minutes; a GPS gap over 15 minutes starts a new cluster.
- **Lead matching:** each stop is associated with its nearest known lead when that lead is within 200 meters.
- **Territory compliance:** an estimate based on GPS intervals of 15 minutes or less. Eligible intervals are sampled at roughly one-minute steps; longer gaps are excluded from the compliance calculation.
- **GPS coverage:** eligible observed intervals divided by the time between the first and last GPS samples. Time before the first sample and after the last sample is not included.
- **Route distance:** the sum of geodesic distances between consecutive GPS samples no more than 15 minutes apart. Distance across longer gaps is omitted.

These are heuristic estimates, not proof of a representative's exact route or activity.

## Data and configuration

The app stores records in a local SQLite database named `sales.db` beside the source files by default. To use a different database, set `SALES_DB_PATH` before starting the app.

### Windows PowerShell

```powershell
$env:SALES_DB_PATH = "$PWD\local-data\sales.db"
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### macOS or Linux

```bash
export SALES_DB_PATH="$PWD/local-data/sales.db"
.venv/bin/python -m streamlit run app.py
```

The database contains GPS samples (`gps_logs`), lead locations (`leads`), activity records (`activity`), the active territory (`territory`), and planned lead/date pairs (`planned_visits`).

## Command-line utilities

Run these from the project directory with the project's Python environment active, or replace `python` with the full path to its Python executable.

| Script | Purpose |
| --- | --- |
| `territory.py` | Set the active circular territory. Accepts a name, latitude, longitude, and radius in kilometers; with no arguments, sets the default territory. |
| `add_lead.py` | Add or update a lead by name and coordinates. |
| `activity.py` | Record a named activity at a location. |
| `territory_check.py` | Print a territory status for each recorded GPS point. |
| `map_generator.py` | Export the latest recorded field day's map as `sales_route.html`. |
| `simulator.py` | Generate a 14-day synthetic dataset. **Running this script replaces existing GPS, activity, and planned-visit records.** |

For most demonstrations, use the dashboard's **Load 14-day demo data** control instead of running the simulator directly.

## Project structure

| File | Responsibility |
| --- | --- |
| `app.py` | Streamlit dashboard and manager workflow |
| `analytics.py` | Stop detection, territory estimates, visit reconciliation, and KPI calculations |
| `database.py` | SQLite schema, connection setup, and data-reset helpers |
| `simulator.py` | Reproducible synthetic GPS and visit data |
| `mapping.py` | Shared Folium route, lead, stop, and territory map |
| `map_generator.py` | Standalone HTML map export |
| `territory.py` | Active circular territory configuration |
| `add_lead.py` | Lead-location entry and updates |
| `activity.py` | Activity logging |
| `territory_check.py` | Command-line GPS territory audit |
| `requirements.txt` | Pinned Python dependencies |

## Limitations and privacy

- Stop detection and lead matching are heuristic; GPS noise and nearby lead locations can cause incorrect results.
- The territory is a single circle defined by a center point and radius, not a custom polygon.
- The app is designed as a local, single-representative demo. It does not provide user accounts, authentication, or role-based access.
- GPS trails can reveal sensitive personal information. Use synthetic data for public demonstrations. Do not expose real tracking data through a public deployment without appropriate access controls, retention policies, and security measures.

## Testing

An automated test suite is not currently included.
