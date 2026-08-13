import streamlit as st
from streamlit_folium import st_folium

from database import init_db, get_connection
from territory import set_territory, DEFAULT_TERRITORY
from simulator import run_simulation
from analytics import (
    summarize_day, available_dates, build_daily_kpis,
    build_lead_kpis, build_hourly_activity, build_weekly_kpis,
)
from mapping import build_map

st.set_page_config(page_title="Field Sales Analytics", layout="wide")
st.title("Field Sales Territory Verification & Analytics")
st.caption("Multi-day field-sales monitoring: territory compliance, visits, dwell time and route behaviour")
init_db()

# Seed a useful analytical dataset instead of a single demo day.
conn=get_connection()
has_territory=conn.execute("SELECT 1 FROM territory LIMIT 1").fetchone() is not None
n_days=conn.execute("SELECT COUNT(DISTINCT date(timestamp)) FROM gps_logs").fetchone()[0]
conn.close()
if not has_territory: set_territory(*DEFAULT_TERRITORY)
if n_days < 7:
    run_simulation(days=14, seed=42, replace=True)
    st.rerun()

with st.sidebar:
    st.header("Controls")
    if st.button("Regenerate 14-Day Demo Dataset", use_container_width=True):
        run_simulation(days=14, seed=42, replace=True)
        st.rerun()
    dates=available_dates()
    selected_date=st.selectbox("Daily view date", dates, index=len(dates)-1 if dates else 0)
    st.divider()
    st.write("**Assigned territory:** Salt Lake")
    st.write("**Geofence radius:** 3 km")

if not dates:
    st.warning("No GPS data available.")
    st.stop()

summary=summarize_day(selected_date)
tab_daily,tab_analytics=st.tabs(["Daily Route Verification","Multi-Day Analytics"])

with tab_daily:
    c1,c2,c3,c4=st.columns(4)
    c1.metric("Distance Travelled",f"{summary['total_distance_km']} km")
    c2.metric("Time Tracked",f"{int(summary['tracked_minutes'])} min")
    c3.metric("Time Inside Territory",f"{int(summary['in_territory_minutes'])} min")
    c4.metric("Time Outside Territory",f"{int(summary['out_territory_minutes'])} min",delta="⚠ flagged" if summary['out_territory_minutes'] else None,delta_color="inverse")
    st.metric("Stops Detected",len(summary["stops"]))

    st.subheader("Route & Location Map")
    st_folium(build_map(summary),width=None,height=520,use_container_width=True)
    st.caption("🔵 Known leads · 🟢 Verified in-territory stop · 🔴 Stop outside assigned territory")

    st.subheader("Time Spent by Location")
    rows=[{"Location":s["name"],"Arrival":s["start"].strftime("%H:%M"),"Departure":s["end"].strftime("%H:%M"),"Duration (min)":s["duration_min"],"Territory":"Inside" if s["in_territory"] else "OUTSIDE","Distance from Center (km)":s["distance_from_center_km"]} for s in summary["stops"]]
    st.dataframe(rows,use_container_width=True,hide_index=True)

    with st.expander("Raw GPS / activity data"):
        st.write(summary["activities"])
        st.write([(t.strftime("%H:%M:%S"),lat,lon) for t,lat,lon in summary["gps_points"]])

with tab_analytics:
    daily=build_daily_kpis(); weekly=build_weekly_kpis(); leads=build_lead_kpis(); hourly=build_hourly_activity()
    avg_compliance=float(daily["Territory Compliance (%)"].mean()) if not daily.empty else 0
    total_missed=int(daily["Missed Visits"].sum()) if not daily.empty else 0
    avg_dwell=float(leads["Avg Dwell (min)"].mean()) if not leads.empty else 0
    busiest=hourly.loc[hourly["Visits"].idxmax(),"Time"] if not hourly.empty else "—"

    k1,k2,k3,k4=st.columns(4)
    k1.metric("Avg Territory Compliance",f"{avg_compliance:.1f}%")
    k2.metric("Missed Planned Visits",total_missed)
    k3.metric("Avg Lead Dwell",f"{avg_dwell:.1f} min")
    k4.metric("Busiest Visit Hour",busiest)

    st.subheader("Territory Compliance Trend")
    if not weekly.empty:
        st.caption("Weekly view")
        st.line_chart(weekly.set_index("Week")["Territory Compliance (%)"])
    if not daily.empty:
        st.caption("Daily detail")
        st.line_chart(daily.set_index("Date")["Territory Compliance (%)"])

    st.subheader("Time / Dwell by Lead")
    if not leads.empty:
        st.bar_chart(leads.set_index("Lead")["Avg Dwell (min)"])

    st.subheader("Visit Activity by Hour")
    if not hourly.empty:
        st.bar_chart(hourly.set_index("Time")["Visits"])

    st.subheader("Weekly KPI Table")
    st.dataframe(weekly,use_container_width=True,hide_index=True)
    st.subheader("Daily KPI Table")
    st.dataframe(daily,use_container_width=True,hide_index=True)
    st.subheader("Lead Visit Frequency & Dwell")
    st.dataframe(leads,use_container_width=True,hide_index=True)

    st.download_button("Download Daily KPIs CSV",daily.to_csv(index=False),"daily_kpis.csv","text/csv")
    st.download_button("Download Lead KPIs CSV",leads.to_csv(index=False),"lead_kpis.csv","text/csv")
