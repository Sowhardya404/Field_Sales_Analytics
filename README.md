# Field Day Review

A local field-sales operations dashboard for reviewing planned visits, GPS-detected stops, route coverage, territory compliance, and exceptions. The Streamlit app brings daily field activity and multi-day performance trends into one manager-facing view.

[Open the hosted demo](https://fieldsalesanalytics-gx98bxar7p5uo6qbv8a4ew.streamlit.app/) — availability depends on the deployment.

> [!IMPORTANT]
> Several files in the current repository contain unresolved Git merge-conflict markers, including `app.py`, `analytics.py`, `database.py`, and `mapping.py`. Python cannot run these files until the conflicts are resolved. The setup and feature descriptions below document the intended application behavior.

## What it does

- Reconciles planned lead visits with stops detected from GPS samples.
- Maps recorded routes, known lead locations, detected stops, and the assigned circular territory.
- Highlights missed planned visits, unplanned visits, unmatched stops, territory exceptions, and GPS gaps.
- Summarizes route distance, estimated territory compliance, GPS coverage, visit outcomes, and dwell time.
- Offers daily and weekly trends, lead-level summaries, hourly visit activity, and CSV downloads.
- Includes a reproducible 14-day synthetic dataset for exploring the review workflow without real employee location data.

## Review workflow

1. Select a field day in the sidebar.
2. Compare the planned lead list with visits detected for that date.
3. Review the route map, territory status, GPS coverage, and route distance.
4. Investigate missed visits, out-of-territory stops, unmatched stops, and long GPS gaps.
5. Optionally show multi-day trends and download daily or lead summaries as CSV files.

Demo data is not loaded automatically. On an empty database, choose **Load 14-day demo data**. Replacing existing GPS, activity, and visit-plan records requires an explicit confirmation in the interface.

## Run locally

Requires Python 3.11 or newer.

```bash
python -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1

python -m pip install -r requirements.txt
streamlit run app.py
```

The SQLite database defaults to `sales.db` beside the application source. The database module supports `SALES_DB_PATH` for selecting a different location. For example, in PowerShell:

```powershell
$env:SALES_DB_PATH = "$PWD\local-data\sales.db"
streamlit run app.py
```

Resolve the merge conflicts noted above before running these commands against the current repository state.

## How the metrics are estimated

- **Completed planned visit:** a detected stop matched to the planned lead on the same date. A stop is matched to the nearest known lead within 200 m.
- **Missed visit:** a planned lead/date pair without a matched stop on that date.
- **Unplanned visit:** a detected stop matched to a known lead that was not planned for that date.
- **Detected stop:** a sequence of GPS samples within 70 m, lasting at least 8 minutes. A gap longer than 15 minutes splits the sequence.
- **Territory compliance:** estimated from GPS intervals no longer than 15 minutes. Eligible intervals are sampled at roughly one-minute steps; longer gaps are excluded from the compliance calculation.
- **GPS coverage:** eligible observed GPS intervals divided by the time between the first and last GPS samples. Time before the first sample and after the last sample is not included.
- **Route distance:** the sum of distances between consecutive GPS samples no more than 15 minutes apart. Distance across longer gaps is omitted.

The territory is represented by one center point and radius, displayed as a circular geofence; custom polygon boundaries are not implemented.

## Project structure

| File | Purpose |
| --- | --- |
| `app.py` | Streamlit field-day review and optional multi-day dashboard |
| `analytics.py` | GPS stop detection, visit reconciliation, territory estimates, and KPI aggregation |
| `database.py` | SQLite schema, connection setup, and tracking-data reset helpers |
| `simulator.py` | Reproducible multi-day synthetic GPS, activity, lead, and plan data |
| `mapping.py` | Shared Folium map for routes, leads, stops, and territory |
| `map_generator.py` | Exports a map of the latest recorded field day to `sales_route.html` |
| `territory.py` | Sets the single active circular territory; also supports command-line use |
| `territory_check.py` | Prints a point-by-point command-line territory audit |
| `add_lead.py` | Adds or updates a named lead location |
| `activity.py` | Records a named activity, location, and timestamp |
| `requirements.txt` | Pinned Python dependencies |
| `.streamlit/config.toml` | Streamlit theme configuration |
| `.devcontainer/devcontainer.json` | Development-container configuration |

## Data model and privacy

The SQLite database stores GPS samples in `gps_logs`, lead locations in `leads`, activity records in `activity`, the active territory in `territory`, and planned lead/date pairs in `planned_visits`. Timestamps are stored as text. The demo generator uses synthetic data; use synthetic records for public demonstrations. Real GPS trails can reveal sensitive employee location information, so protect any real data with appropriate access controls and retention practices.

## Limitations

- Stop detection and lead matching are heuristic; GPS noise and nearby lead locations can cause inaccurate classifications.
- Territory compliance is an estimate based on sampled GPS intervals, not a reconstruction of the exact route between points.
- The application models one active territory and one representative's dataset. User accounts, multiple representatives, and role-based access are not implemented.
- SQLite is intended for local use. A hosted multi-user deployment needs durable managed storage and appropriate authentication and access controls.
