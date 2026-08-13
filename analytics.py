"""GPS stop detection plus multi-day field-sales analytics."""
from datetime import datetime
import pandas as pd
from geopy.distance import geodesic
from database import get_connection

STOP_RADIUS_M=70
MIN_DWELL_MIN=8
MATCH_RADIUS_M=200

def _parse_ts(ts):
    if isinstance(ts,datetime): return ts
    try: return datetime.strptime(ts,"%Y-%m-%d %H:%M:%S.%f")
    except ValueError: return datetime.strptime(ts,"%Y-%m-%d %H:%M:%S")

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
    return [(_parse_ts(r[2]),r[0],r[1]) for r in rows]

def fetch_activities(conn,day=None):
    if day is None:
        rows=conn.execute("SELECT activity_name,latitude,longitude,timestamp FROM activity ORDER BY timestamp").fetchall()
    else:
        rows=conn.execute("SELECT activity_name,latitude,longitude,timestamp FROM activity WHERE date(timestamp)=? ORDER BY timestamp",(str(day),)).fetchall()
    return [{"name":r[0],"lat":r[1],"lon":r[2],"timestamp":_parse_ts(r[3])} for r in rows]

def available_dates():
    conn=get_connection(); rows=conn.execute("SELECT DISTINCT date(timestamp) FROM gps_logs ORDER BY date(timestamp)").fetchall(); conn.close()
    return [datetime.strptime(r[0],"%Y-%m-%d").date() for r in rows]

def total_distance_km(points):
    return round(sum(geodesic((a[1],a[2]),(b[1],b[2])).km for a,b in zip(points,points[1:])),2) if len(points)>1 else 0.0

def detect_stops(points,stop_radius_m=STOP_RADIUS_M,min_dwell_min=MIN_DWELL_MIN):
    if not points:return []
    def centroid(c): return sum(p[1] for p in c)/len(c),sum(p[2] for p in c)/len(c)
    stops=[]; cluster=[points[0]]
    for point in points[1:]:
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
    return pd.DataFrame(rows)

def build_lead_kpis():
    """Per-lead visit frequency and average dwell across the full period.

    A lead is counted at most once per day. If GPS clustering produces more
    than one stop near the same lead on one day, their dwell is combined.
    """
    stops, leads, _ = _all_stop_rows()
    conn = get_connection()
    planned = conn.execute(
        "SELECT lead_name,visit_date,planned FROM planned_visits WHERE planned=1"
    ).fetchall()
    conn.close()

    total_days = len({p[1] for p in planned}) or len(available_dates())
    lead_names = [x["name"] for x in leads]
    rows = []

    for lead in lead_names:
        visits = [s for s in stops if s["name"] == lead]
        daily_dwell = {}
        for s in visits:
            daily_dwell[s["date"]] = daily_dwell.get(s["date"], 0) + s["duration_min"]

        visit_days = len(daily_dwell)
        planned_count = sum(1 for p in planned if p[0] == lead)
        rows.append({
            "Lead": lead,
            "Planned Visits": planned_count,
            "Actual Visits": visit_days,
            "Missed Visits": max(0, planned_count - visit_days),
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
    ).round(1)
    return weekly.round({"Distance (km)": 2, "Tracked (min)": 1, "Inside (min)": 1, "Outside (min)": 1})

def build_hourly_activity():
    stops,leads,_=_all_stop_rows(); names={x["name"] for x in leads}; visits=[s for s in stops if s["name"] in names]
    df=pd.DataFrame({"Hour":list(range(9,19)),"Visits":[0]*10})
    if visits:
        counts=pd.Series([s["start"].hour for s in visits]).value_counts().rename_axis("Hour").reset_index(name="Visits")
        df=df.drop(columns=["Visits"]).merge(counts,on="Hour",how="left").fillna(0)
    df["Visits"]=df["Visits"].astype(int); df["Time"]=df["Hour"].map(lambda h:f"{h:02d}:00")
    return df
