"""GPS stop detection plus multi-day field-sales analytics."""
<<<<<<< HEAD
from contextlib import closing
from datetime import datetime, timezone
=======
from datetime import datetime
>>>>>>> d4cd2ce076dbbb594345bd73a20f8b9a0e0f114e
import pandas as pd
from geopy.distance import geodesic
from database import get_connection

STOP_RADIUS_M=70
MIN_DWELL_MIN=8
MATCH_RADIUS_M=200
<<<<<<< HEAD
MAX_GPS_GAP_MIN=15

def _parse_ts(ts):
    if isinstance(ts,datetime): return ts
    parsed = datetime.fromisoformat(str(ts).replace("Z", "+00:00"))
    if parsed.tzinfo is not None:
        parsed = parsed.astimezone(timezone.utc).replace(tzinfo=None)
    return parsed
=======

def _parse_ts(ts):
    if isinstance(ts,datetime): return ts
    try: return datetime.strptime(ts,"%Y-%m-%d %H:%M:%S.%f")
    except ValueError: return datetime.strptime(ts,"%Y-%m-%d %H:%M:%S")
>>>>>>> d4cd2ce076dbbb594345bd73a20f8b9a0e0f114e

def fetch_territory(conn):
    row=conn.execute("SELECT territory_name,center_lat,center_lon,radius_km FROM territory WHERE id=1").fetchone()
    return None if not row else {"name":row[0],"center_lat":row[1],"center_lon":row[2],"radius_km":row[3]}

def fetch_leads(conn):
    return [{"name":r[0],"lat":r[1],"lon":r[2]} for r in conn.execute("SELECT lead_name,latitude,longitude FROM leads ORDER BY lead_name").fetchall()]

def fetch_gps_points(conn,day=None):
    if day is None:
        rows=conn.execute("SELECT latitude,longitude,timestamp FROM gps_logs ORDER BY timestamp").fetchall()
    else:
        rows=conn.execute("SELECT latitude,longitude,timestamp FROM gps_logs WHERE date(timestamp)=? ORDER BY timestamp",(str(day),)).fetchall()
<<<<<<< HEAD
    return sorted(
        [(_parse_ts(r[2]), r[0], r[1]) for r in rows],
        key=lambda point: point[0],
    )
=======
    return [(_parse_ts(r[2]),r[0],r[1]) for r in rows]
>>>>>>> d4cd2ce076dbbb594345bd73a20f8b9a0e0f114e

def fetch_activities(conn,day=None):
    if day is None:
        rows=conn.execute("SELECT activity_name,latitude,longitude,timestamp FROM activity ORDER BY timestamp").fetchall()
    else:
        rows=conn.execute("SELECT activity_name,latitude,longitude,timestamp FROM activity WHERE date(timestamp)=? ORDER BY timestamp",(str(day),)).fetchall()
    return [{"name":r[0],"lat":r[1],"lon":r[2],"timestamp":_parse_ts(r[3])} for r in rows]

def available_dates():
<<<<<<< HEAD
    with closing(get_connection()) as conn:
        gps_dates={r[0] for r in conn.execute("SELECT DISTINCT date(timestamp) FROM gps_logs").fetchall()}
        planned_dates={r[0] for r in conn.execute("SELECT DISTINCT visit_date FROM planned_visits WHERE planned=1").fetchall()}
    return [datetime.strptime(value,"%Y-%m-%d").date() for value in sorted(gps_dates | planned_dates) if value]

def total_distance_km(points):
    ordered = sorted(points, key=lambda point: point[0])
    distance = 0.0
    for a, b in zip(ordered, ordered[1:]):
        gap_min = (b[0] - a[0]).total_seconds() / 60
        if 0 <= gap_min <= MAX_GPS_GAP_MIN:
            distance += geodesic((a[1], a[2]), (b[1], b[2])).km
    return round(distance, 2)

def detect_stops(points,stop_radius_m=STOP_RADIUS_M,min_dwell_min=MIN_DWELL_MIN):
    if not points:return []
    points = sorted(points, key=lambda point: point[0])
    def centroid(c): return sum(p[1] for p in c)/len(c),sum(p[2] for p in c)/len(c)
    stops=[]; cluster=[points[0]]
    for point in points[1:]:
        gap_min = (point[0] - cluster[-1][0]).total_seconds() / 60
        if gap_min > MAX_GPS_GAP_MIN:
            s=_close_cluster(cluster,min_dwell_min)
            if s: stops.append(s)
            cluster=[point]
            continue
=======
    conn=get_connection(); rows=conn.execute("SELECT DISTINCT date(timestamp) FROM gps_logs ORDER BY date(timestamp)").fetchall(); conn.close()
    return [datetime.strptime(r[0],"%Y-%m-%d").date() for r in rows]

def total_distance_km(points):
    return round(sum(geodesic((a[1],a[2]),(b[1],b[2])).km for a,b in zip(points,points[1:])),2) if len(points)>1 else 0.0

def detect_stops(points,stop_radius_m=STOP_RADIUS_M,min_dwell_min=MIN_DWELL_MIN):
    if not points:return []
    def centroid(c): return sum(p[1] for p in c)/len(c),sum(p[2] for p in c)/len(c)
    stops=[]; cluster=[points[0]]
    for point in points[1:]:
>>>>>>> d4cd2ce076dbbb594345bd73a20f8b9a0e0f114e
        lat,lon=centroid(cluster)
        if geodesic((lat,lon),(point[1],point[2])).meters<=stop_radius_m: cluster.append(point)
        else:
            s=_close_cluster(cluster,min_dwell_min)
            if s: stops.append(s)
            cluster=[point]
    s=_close_cluster(cluster,min_dwell_min)
    if s: stops.append(s)
    return stops

def _close_cluster(cluster,min_dwell_min):
    start,end=cluster[0][0],cluster[-1][0]
    duration=(end-start).total_seconds()/60
    if duration<min_dwell_min:return None
    return {"start":start,"end":end,"duration_min":round(duration,1),"lat":sum(p[1] for p in cluster)/len(cluster),"lon":sum(p[2] for p in cluster)/len(cluster)}

def label_stop(stop,leads,match_radius_m=MATCH_RADIUS_M):
    best=None
    for lead in leads:
        d=geodesic((stop["lat"],stop["lon"]),(lead["lat"],lead["lon"])).meters
        if best is None or d<best[0]: best=(d,lead["name"])
    return best[1] if best and best[0]<=match_radius_m else "Unidentified Stop"

def territory_status(lat,lon,territory):
    if territory is None:return None,None
    d=geodesic((territory["center_lat"],territory["center_lon"]),(lat,lon)).km
    return d<=territory["radius_km"],round(d,2)

def enrich_stops(points,leads,territory):
    out=[]
    for s in detect_stops(points):
        inside,d=territory_status(s["lat"],s["lon"],territory)
        out.append({**s,"name":label_stop(s,leads),"in_territory":inside,"distance_from_center_km":d})
    return out

def summarize_day(day=None):
<<<<<<< HEAD
    with closing(get_connection()) as conn:
        territory=fetch_territory(conn)
        leads=fetch_leads(conn)
        activities=fetch_activities(conn,day)
        points=fetch_gps_points(conn,day)
    stops=enrich_stops(points,leads,territory)
    tracked=(points[-1][0]-points[0][0]).total_seconds()/60 if len(points)>1 else 0
    inside, outside, compliance, untracked, observed = _gps_compliance(points, territory)
    review = build_day_visit_review(day, stops)
    return {"territory":territory,"leads":leads,"activities":activities,"gps_points":points,"stops":stops,"visit_review":review,"total_distance_km":total_distance_km(points),"tracked_minutes":round(tracked,1),"in_territory_minutes":round(sum(s["duration_min"] for s in stops if s["in_territory"]),1),"out_territory_minutes":round(sum(s["duration_min"] for s in stops if s["in_territory"] is False),1),"gps_inside_minutes":round(inside,1),"gps_outside_minutes":round(outside,1),"territory_compliance":round(compliance,1),"untracked_minutes":round(untracked,1),"observed_gps_minutes":round(observed,1)}

def _gps_compliance(points,territory):
    if len(points)<2:return 0.0,0.0,0.0,0.0,0.0
    ordered = sorted(points, key=lambda point: point[0])
    inside=outside=untracked=observed=0.0
    for a,b in zip(ordered,ordered[1:]):
        sec=(b[0]-a[0]).total_seconds()
        if sec <= 0:
            continue
        if sec > MAX_GPS_GAP_MIN * 60:
            untracked += sec
            continue
        observed += sec
        if territory is None:
            continue
        # Split the interval into short samples and classify their midpoints.
        # This reduces the bias from assigning an entire gap to its first ping.
        steps = max(1, int(sec // 60))
        for step in range(steps):
            fraction = (step + 0.5) / steps
            lat = a[1] + (b[1] - a[1]) * fraction
            lon = a[2] + (b[2] - a[2]) * fraction
            ok,_=territory_status(lat,lon,territory)
            if ok: inside += sec / steps
            else: outside += sec / steps
    total=inside+outside
    return inside/60,outside/60,(inside/total*100 if total else 0),untracked/60,observed/60

def build_day_visit_review(day, stops=None):
    """Reconcile planned lead/date pairs with detected visits for one day."""
    with closing(get_connection()) as conn:
        planned_names = [row[0] for row in conn.execute(
            "SELECT lead_name FROM planned_visits WHERE visit_date=? AND planned=1 ORDER BY lead_name",
            (str(day),),
        ).fetchall()]

    if stops is None:
        with closing(get_connection()) as conn:
            leads = fetch_leads(conn)
            points = fetch_gps_points(conn, day)
            territory = fetch_territory(conn)
        stops = enrich_stops(points, leads, territory)

    actual_by_lead = {}
    for stop in stops:
        if stop["name"] == "Unidentified Stop":
            continue
        actual_by_lead.setdefault(stop["name"], []).append(stop)

    rows = []
    for name in planned_names:
        visits = actual_by_lead.pop(name, [])
        rows.append(_visit_review_row(name, visits, planned=True))
    for name, visits in sorted(actual_by_lead.items()):
        rows.append(_visit_review_row(name, visits, planned=False))
    return pd.DataFrame(rows, columns=[
        "Lead", "Plan", "Visit status", "Arrival", "Departure", "Dwell (min)", "Territory"
    ])

def _visit_review_row(name, visits, planned):
    if not visits:
        return {"Lead": name, "Plan": "Planned", "Visit status": "Missed",
                "Arrival": "—", "Departure": "—", "Dwell (min)": 0,
                "Territory": "—"}
    visits = sorted(visits, key=lambda stop: stop["start"])
    inside = [stop["in_territory"] for stop in visits]
    territory = "No territory" if all(value is None for value in inside) else (
        "Outside" if any(value is False for value in inside) else "Inside"
    )
    return {
        "Lead": name,
        "Plan": "Planned" if planned else "Unplanned",
        "Visit status": "Completed" if planned else "Unplanned visit",
        "Arrival": visits[0]["start"].strftime("%H:%M"),
        "Departure": visits[-1]["end"].strftime("%H:%M"),
        "Dwell (min)": round(sum(stop["duration_min"] for stop in visits), 1),
        "Territory": territory,
    }

def _all_stop_rows():
    with closing(get_connection()) as conn:
        territory=fetch_territory(conn)
        leads=fetch_leads(conn)
        dates=[r[0] for r in conn.execute("SELECT DISTINCT date(timestamp) FROM gps_logs ORDER BY date(timestamp)").fetchall()]
        out=[]
        for day in dates:
            rows=conn.execute("SELECT latitude,longitude,timestamp FROM gps_logs WHERE date(timestamp)=? ORDER BY timestamp",(day,)).fetchall()
            points=[(_parse_ts(r[2]),r[0],r[1]) for r in rows]
            for stop in enrich_stops(points,leads,territory):
                stop["date"] = day
                out.append(stop)
    return out,leads,territory

def build_daily_kpis():
    stops,leads,territory=_all_stop_rows(); lead_names={x["name"] for x in leads}
    with closing(get_connection()) as conn:
        gps_dates={r[0] for r in conn.execute("SELECT DISTINCT date(timestamp) FROM gps_logs").fetchall()}
        planned=conn.execute("SELECT lead_name,visit_date FROM planned_visits WHERE planned=1").fetchall()
    planned_pairs={(name, day) for name, day in planned}
    actual_pairs={(s["name"], s["date"]) for s in stops if s["name"] in lead_names}
    dates=sorted(gps_dates | {day for _, day in planned_pairs})
    rows=[]
    for day in dates:
        with closing(get_connection()) as conn:
            rr=conn.execute("SELECT latitude,longitude,timestamp FROM gps_logs WHERE date(timestamp)=? ORDER BY timestamp",(day,)).fetchall()
        points=[(_parse_ts(r[2]),r[0],r[1]) for r in rr]
        inside,outside,compliance,untracked,observed=_gps_compliance(points,territory)
        day_planned={name for name, visit_day in planned_pairs if visit_day==day}
        day_actual={name for name, visit_day in actual_pairs if visit_day==day}
        completed=day_planned & day_actual
        missed=day_planned - day_actual
        unplanned=day_actual - day_planned
        span=(points[-1][0]-points[0][0]).total_seconds()/60 if len(points)>1 else 0
        rows.append({
            "Date":pd.to_datetime(day),
            "Distance (km)":total_distance_km(points),
            "Tracked (min)":round(observed,1),
            "GPS span (min)":round(span,1),
            "GPS gaps (min)":round(untracked,1),
            "GPS coverage (%)":round(observed/(observed+untracked)*100,1) if observed+untracked else 0,
            "Territory Compliance (%)":round(compliance,1),
            "Planned Visits":len(day_planned),
            "Completed Planned Visits":len(completed),
            "Visit Completion (%)":round(len(completed)/len(day_planned)*100,1) if day_planned else 0,
            "Actual Visits":len(day_actual),
            "Unplanned Visits":len(unplanned),
            "Missed Visits":len(missed),
            "Inside (min)":round(inside,1),
            "Outside (min)":round(outside,1),
        })
=======
    conn=get_connection(); territory=fetch_territory(conn); leads=fetch_leads(conn); activities=fetch_activities(conn,day); points=fetch_gps_points(conn,day); conn.close()
    stops=enrich_stops(points,leads,territory)
    tracked=(points[-1][0]-points[0][0]).total_seconds()/60 if len(points)>1 else 0
    return {"territory":territory,"leads":leads,"activities":activities,"gps_points":points,"stops":stops,"total_distance_km":total_distance_km(points),"tracked_minutes":round(tracked,1),"in_territory_minutes":round(sum(s["duration_min"] for s in stops if s["in_territory"]),1),"out_territory_minutes":round(sum(s["duration_min"] for s in stops if s["in_territory"] is False),1)}

def _gps_compliance(points,territory):
    if len(points)<2 or territory is None:return 0.0,0.0,0.0
    inside=outside=0.0
    for a,b in zip(points,points[1:]):
        sec=max(0,(b[0]-a[0]).total_seconds()); ok,_=territory_status(a[1],a[2],territory)
        if ok:inside+=sec
        else:outside+=sec
    total=inside+outside
    return inside/60,outside/60,(inside/total*100 if total else 0)

def _all_stop_rows():
    conn=get_connection(); territory=fetch_territory(conn); leads=fetch_leads(conn)
    dates=[r[0] for r in conn.execute("SELECT DISTINCT date(timestamp) FROM gps_logs ORDER BY date(timestamp)").fetchall()]
    out=[]
    for day in dates:
        rows=conn.execute("SELECT latitude,longitude,timestamp FROM gps_logs WHERE date(timestamp)=? ORDER BY timestamp",(day,)).fetchall()
        points=[(_parse_ts(r[2]),r[0],r[1]) for r in rows]
        for s in enrich_stops(points,leads,territory): s["date"]=day; out.append(s)
    conn.close(); return out,leads,territory

def build_daily_kpis():
    stops,leads,territory=_all_stop_rows(); lead_names={x["name"] for x in leads}
    conn=get_connection(); dates=[r[0] for r in conn.execute("SELECT DISTINCT date(timestamp) FROM gps_logs ORDER BY date(timestamp)").fetchall()]; planned=conn.execute("SELECT lead_name,visit_date,planned FROM planned_visits WHERE planned=1").fetchall(); conn.close()
    rows=[]
    for day in dates:
        conn=get_connection(); rr=conn.execute("SELECT latitude,longitude,timestamp FROM gps_logs WHERE date(timestamp)=? ORDER BY timestamp",(day,)).fetchall(); conn.close()
        points=[(_parse_ts(r[2]),r[0],r[1]) for r in rr]; inside,outside,compliance=_gps_compliance(points,territory); day_stops=[s for s in stops if s["date"]==day]
        pcount=sum(1 for p in planned if p[1]==day); actual=len({s["name"] for s in day_stops if s["name"] in lead_names})
        rows.append({"Date":pd.to_datetime(day),"Distance (km)":total_distance_km(points),"Tracked (min)":round((points[-1][0]-points[0][0]).total_seconds()/60,1) if len(points)>1 else 0,"Inside (min)":round(inside,1),"Outside (min)":round(outside,1),"Territory Compliance (%)":round(compliance,1),"Planned Visits":pcount,"Actual Visits":actual,"Missed Visits":max(0,pcount-actual)})
>>>>>>> d4cd2ce076dbbb594345bd73a20f8b9a0e0f114e
    return pd.DataFrame(rows)

def build_lead_kpis():
    """Per-lead visit frequency and average dwell across the full period.

    A lead is counted at most once per day. If GPS clustering produces more
    than one stop near the same lead on one day, their dwell is combined.
    """
    stops, leads, _ = _all_stop_rows()
<<<<<<< HEAD
    with closing(get_connection()) as conn:
        planned = conn.execute(
            "SELECT lead_name,visit_date,planned FROM planned_visits WHERE planned=1"
        ).fetchall()

    planned_pairs={(name, day) for name, day, _ in planned}
    actual_pairs={(s["name"], s["date"]) for s in stops if s["name"] in {lead["name"] for lead in leads}}
    total_days = len(available_dates())
    lead_names = sorted({x["name"] for x in leads} | {name for name, _ in planned_pairs})
=======
    conn = get_connection()
    planned = conn.execute(
        "SELECT lead_name,visit_date,planned FROM planned_visits WHERE planned=1"
    ).fetchall()
    conn.close()

    total_days = len({p[1] for p in planned}) or len(available_dates())
    lead_names = [x["name"] for x in leads]
>>>>>>> d4cd2ce076dbbb594345bd73a20f8b9a0e0f114e
    rows = []

    for lead in lead_names:
        visits = [s for s in stops if s["name"] == lead]
        daily_dwell = {}
        for s in visits:
            daily_dwell[s["date"]] = daily_dwell.get(s["date"], 0) + s["duration_min"]

        visit_days = len(daily_dwell)
<<<<<<< HEAD
        lead_planned_days={day for name,day in planned_pairs if name==lead}
        lead_actual_days={day for name,day in actual_pairs if name==lead}
        completed_days=lead_planned_days & lead_actual_days
        rows.append({
            "Lead": lead,
            "Planned Visits": len(lead_planned_days),
            "Completed Planned Visits": len(completed_days),
            "Actual Visits": visit_days,
            "Unplanned Visits": len(lead_actual_days - lead_planned_days),
            "Missed Visits": len(lead_planned_days - lead_actual_days),
            "Visit Completion (%)": round(len(completed_days) / len(lead_planned_days) * 100, 1) if lead_planned_days else 0,
=======
        planned_count = sum(1 for p in planned if p[0] == lead)
        rows.append({
            "Lead": lead,
            "Planned Visits": planned_count,
            "Actual Visits": visit_days,
            "Missed Visits": max(0, planned_count - visit_days),
>>>>>>> d4cd2ce076dbbb594345bd73a20f8b9a0e0f114e
            "Visit Frequency (%)": round(visit_days / total_days * 100, 1) if total_days else 0,
            "Avg Dwell (min)": round(sum(daily_dwell.values()) / visit_days, 1) if visit_days else 0,
            "Total Dwell (min)": round(sum(daily_dwell.values()), 1),
        })

    return pd.DataFrame(rows).sort_values(
        ["Actual Visits", "Avg Dwell (min)"], ascending=[False, False]
    ) if rows else pd.DataFrame()


def build_weekly_kpis():
    """Aggregate daily KPI rows into calendar weeks (Monday-Sunday)."""
    daily = build_daily_kpis()
    if daily.empty:
        return pd.DataFrame()

<<<<<<< HEAD
    daily["Week"] = daily["Date"].dt.to_period("W-SUN").apply(lambda p: p.start_time)
    weekly = daily.groupby("Week", as_index=False).agg({
        "Distance (km)": "sum",
        "Tracked (min)": "sum",
        "GPS gaps (min)": "sum",
        "Inside (min)": "sum",
        "Outside (min)": "sum",
        "Planned Visits": "sum",
        "Completed Planned Visits": "sum",
        "Actual Visits": "sum",
        "Unplanned Visits": "sum",
        "Missed Visits": "sum",
    })
    tracked = weekly["Inside (min)"] + weekly["Outside (min)"]
    weekly["Territory Compliance (%)"] = (
        weekly["Inside (min)"].div(tracked.where(tracked > 0)).mul(100).fillna(0)
    ).round(1)
    weekly["Visit Completion (%)"] = (
        weekly["Completed Planned Visits"].div(weekly["Planned Visits"].where(weekly["Planned Visits"] > 0)).mul(100).fillna(0)
    ).round(1)
    coverage_denominator = weekly["Tracked (min)"] + weekly["GPS gaps (min)"]
    weekly["GPS coverage (%)"] = (
        weekly["Tracked (min)"].div(coverage_denominator.where(coverage_denominator > 0)).mul(100).fillna(0)
=======
    daily["Week"] = daily["Date"].dt.to_period("W-MON").apply(lambda p: p.start_time)
    weekly = daily.groupby("Week", as_index=False).agg({
        "Distance (km)": "sum",
        "Tracked (min)": "sum",
        "Inside (min)": "sum",
        "Outside (min)": "sum",
        "Planned Visits": "sum",
        "Actual Visits": "sum",
        "Missed Visits": "sum",
    })
    weekly["Territory Compliance (%)"] = (
        weekly["Inside (min)"] / (weekly["Inside (min)"] + weekly["Outside (min)"]) * 100
>>>>>>> d4cd2ce076dbbb594345bd73a20f8b9a0e0f114e
    ).round(1)
    return weekly.round({"Distance (km)": 2, "Tracked (min)": 1, "Inside (min)": 1, "Outside (min)": 1})

def build_hourly_activity():
    stops,leads,_=_all_stop_rows(); names={x["name"] for x in leads}; visits=[s for s in stops if s["name"] in names]
<<<<<<< HEAD
    df=pd.DataFrame({"Hour":list(range(24)),"Visits":[0]*24})
=======
    df=pd.DataFrame({"Hour":list(range(9,19)),"Visits":[0]*10})
>>>>>>> d4cd2ce076dbbb594345bd73a20f8b9a0e0f114e
    if visits:
        counts=pd.Series([s["start"].hour for s in visits]).value_counts().rename_axis("Hour").reset_index(name="Visits")
        df=df.drop(columns=["Visits"]).merge(counts,on="Hour",how="left").fillna(0)
    df["Visits"]=df["Visits"].astype(int); df["Time"]=df["Hour"].map(lambda h:f"{h:02d}:00")
    return df
