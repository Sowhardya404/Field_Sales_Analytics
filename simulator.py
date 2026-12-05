"""Generate a reproducible multi-day field-sales demo dataset."""
import random
from datetime import datetime, timedelta, time as dtime

from database import init_db, reset_tracking_data, get_connection
from activity import log_activity
from add_lead import add_lead
from territory import set_territory, DEFAULT_TERRITORY
from analytics import fetch_territory

TRAVEL_PING_MINUTES = 5
DWELL_PING_MINUTES = 4
JITTER_DEG = 0.0003

BASE_WAYPOINTS = [
    {"name":"Office","lat":22.5726,"lon":88.3639,"arrival_min":570,"dwell_min":0,"is_lead":False,"activity":None},
    {"name":"Shop A","lat":22.5750,"lon":88.3670,"arrival_min":590,"dwell_min":25,"is_lead":True,"activity":"Visited Shop A"},
    {"name":"Shop B","lat":22.5780,"lon":88.3700,"arrival_min":640,"dwell_min":30,"is_lead":True,"activity":"Visited Shop B"},
    {"name":"Prospect Site","lat":22.5800,"lon":88.3740,"arrival_min":710,"dwell_min":40,"is_lead":True,"activity":"Lead Generated"},
    {"name":"Lunch Break","lat":22.5735,"lon":88.3655,"arrival_min":795,"dwell_min":45,"is_lead":False,"activity":"Lunch Break"},
    {"name":"New Town Client","lat":22.5850,"lon":88.4200,"arrival_min":900,"dwell_min":30,"is_lead":True,"activity":"Visited New Town Client"},
    {"name":"Shop C","lat":22.5700,"lon":88.3600,"arrival_min":990,"dwell_min":30,"is_lead":True,"activity":"Visited Shop C"},
    {"name":"Office","lat":22.5726,"lon":88.3639,"arrival_min":1050,"dwell_min":0,"is_lead":False,"activity":None},
]
LEAD_NAMES = ["Shop A","Shop B","Prospect Site","New Town Client","Shop C"]

def at(sim_date, minute_of_day):
    return datetime.combine(sim_date, dtime(minute_of_day//60, minute_of_day%60))

def jitter(value, rng):
    return value + rng.uniform(-JITTER_DEG, JITTER_DEG)

def travel_pings(start_lat,start_lon,start_t,end_lat,end_lon,end_t,rng):
    total_seconds=(end_t-start_t).total_seconds()
    if total_seconds<=0: return []
    steps=max(1,int(total_seconds//(TRAVEL_PING_MINUTES*60)))
    out=[]
    for i in range(1,steps+1):
        frac=i/(steps+1)
        out.append((start_t+timedelta(seconds=total_seconds*frac),
                    jitter(start_lat+(end_lat-start_lat)*frac,rng),
                    jitter(start_lon+(end_lon-start_lon)*frac,rng)))
    return out

def dwell_pings(lat,lon,start_t,dwell_min,rng):
    out=[]; t=start_t; end=start_t+timedelta(minutes=dwell_min)
    while t<=end:
        out.append((t,jitter(lat,rng),jitter(lon,rng))); t+=timedelta(minutes=DWELL_PING_MINUTES)
    return out or [(start_t,lat,lon)]

def build_day(sim_date, day_index, rng):
    # Deliberate missed-visit pattern: roughly 15-30% of days miss a planned lead.
    missed=set()
    if day_index%5==2: missed.add("Shop B")
    if day_index%7==4: missed.add("Shop C")
    if day_index%9==6: missed.add("Prospect Site")
    if day_index%4==3: missed.add("New Town Client")

    shift=rng.randint(-8,10); lunch_shift=rng.randint(-10,10)
    waypoints=[]
    for base in BASE_WAYPOINTS:
        if base["name"] in missed: continue
        wp=dict(base)
        if wp["name"]=="Lunch Break": wp["arrival_min"]+=lunch_shift
        elif wp["name"]!="Office": wp["arrival_min"]+=shift+rng.randint(-5,5)
        if wp["is_lead"]: wp["dwell_min"]=max(18,base["dwell_min"]+rng.randint(-7,10))
        if wp["is_lead"] and day_index%6==1 and wp["name"]=="Shop A": wp["dwell_min"]+=12
        wp["arrival"]=at(sim_date,wp["arrival_min"]); waypoints.append(wp)
    return waypoints, LEAD_NAMES

def simulate_day(sim_date,day_index,rng):
    waypoints,planned_leads=build_day(sim_date,day_index,rng)
    conn=get_connection()
    conn.executemany("INSERT OR IGNORE INTO planned_visits(lead_name,visit_date,planned) VALUES(?,?,1)",
                     [(name,sim_date.isoformat()) for name in planned_leads])
    conn.commit(); conn.close()

    all_pings=[]
    for i,wp in enumerate(waypoints):
        if i>0:
            prev=waypoints[i-1]
            depart=prev["arrival"]+timedelta(minutes=prev["dwell_min"])
            all_pings.extend(travel_pings(prev["lat"],prev["lon"],depart,wp["lat"],wp["lon"],wp["arrival"],rng))
        all_pings.extend(dwell_pings(wp["lat"],wp["lon"],wp["arrival"],wp["dwell_min"],rng) if wp["dwell_min"] else [(wp["arrival"],wp["lat"],wp["lon"])])
        if wp["is_lead"]: add_lead(wp["name"],wp["lat"],wp["lon"],ts=str(wp["arrival"]))
        if wp["activity"]: log_activity(wp["activity"],wp["lat"],wp["lon"],ts=str(wp["arrival"]))

    conn=get_connection()
    conn.executemany("INSERT INTO gps_logs(latitude,longitude,timestamp) VALUES(?,?,?)",[(lat,lon,str(t)) for t,lat,lon in all_pings])
    conn.commit(); conn.close()
    actual=sum(1 for wp in waypoints if wp["is_lead"])
    return {"date":sim_date.isoformat(),"gps_pings":len(all_pings),"planned_visits":len(planned_leads),"actual_visits":actual,"missed_visits":len(planned_leads)-actual}

def run_simulation(days=14,start_date=None,seed=42,replace=True):
    init_db()
    conn=get_connection()
    if fetch_territory(conn) is None: set_territory(*DEFAULT_TERRITORY)
    conn.close()
    if replace: reset_tracking_data()
    start_date=start_date or (datetime.now().date()-timedelta(days=days-1))
    rng=random.Random(seed)
    results=[simulate_day(start_date+timedelta(days=i),i,rng) for i in range(days)]
    print(f"Simulated {days} days, {sum(r['gps_pings'] for r in results)} GPS pings, {sum(r['missed_visits'] for r in results)} missed visits.")
    return results

if __name__=="__main__": run_simulation(14)
