import streamlit as st
from streamlit_folium import st_folium

from analytics import (
    available_dates,
    build_daily_kpis,
    build_hourly_activity,
    build_lead_kpis,
    build_weekly_kpis,
    summarize_day,
)
from database import get_connection, init_db
from mapping import build_map
from simulator import run_simulation
from territory import DEFAULT_TERRITORY, set_territory


st.set_page_config(page_title="Field Day Review", page_icon=":material/route:", layout="wide")
st.title("Field day review", anchor=False)
st.caption("A manager's view of planned visits, route coverage, territory compliance, and exceptions.")

init_db()
conn = get_connection()
gps_count = conn.execute("SELECT COUNT(*) FROM gps_logs").fetchone()[0]
activity_count = conn.execute("SELECT COUNT(*) FROM activity").fetchone()[0]
plan_count = conn.execute("SELECT COUNT(*) FROM planned_visits").fetchone()[0]
has_territory = conn.execute("SELECT 1 FROM territory LIMIT 1").fetchone() is not None
conn.close()

if not has_territory and gps_count == 0 and activity_count == 0 and plan_count == 0:
    set_territory(*DEFAULT_TERRITORY)

has_tracking_data = gps_count > 0 or activity_count > 0 or plan_count > 0
with st.sidebar:
    st.header("Review controls")
    dates = available_dates()

    if not dates:
        st.info("This workspace has no field-day data yet.", icon=":material/info:")
        if has_tracking_data:
            st.caption("Existing activity data is present. Confirm before replacing it with demo data.")
            confirm_empty_replace = st.checkbox("Replace existing tracking data", key="confirm_empty_replace")
            if st.button("Load 14-day demo data", width="stretch", disabled=not confirm_empty_replace, icon=":material/dataset:"):
                run_simulation(days=14, seed=42, replace=True)
                st.rerun()
        elif st.button("Load 14-day demo data", width="stretch", icon=":material/dataset:"):
            run_simulation(days=14, seed=42, replace=False)
            st.rerun()
    else:
        selected_date = st.selectbox(
            "Field day",
            dates,
            index=len(dates) - 1,
            format_func=lambda day: day.strftime("%A, %d %b %Y"),
        )
        with st.expander("Demo data", expanded=False):
            st.caption("Replacing demo data clears GPS logs, activity logs, and visit plans.")
            confirm_replace = st.checkbox("I understand this replaces current tracking data")
            if st.button(
                "Replace with demo data",
                width="stretch",
                disabled=not confirm_replace,
                icon=":material/refresh:",
            ):
                run_simulation(days=14, seed=42, replace=True)
                st.rerun()

    st.divider()
    st.caption("GPS time gaps over 15 minutes are excluded from route and compliance estimates.")

if not dates:
    st.info("Load the demo dataset from the sidebar, or add GPS logs and planned visits to begin.", title="No field days to review")
    st.stop()

summary = summarize_day(selected_date)
review = summary["visit_review"]
planned_rows = review[review["Plan"] == "Planned"] if not review.empty else review
completed_count = int((planned_rows["Visit status"] == "Completed").sum()) if not planned_rows.empty else 0
planned_count = len(planned_rows)
missed_count = int((planned_rows["Visit status"] == "Missed").sum()) if not planned_rows.empty else 0
unplanned_count = int((review["Plan"] == "Unplanned").sum()) if not review.empty else 0
compliance = summary["territory_compliance"]
outside_stops = [stop for stop in summary["stops"] if stop["in_territory"] is False]
unknown_stops = [stop for stop in summary["stops"] if stop["name"] == "Unidentified Stop"]

if summary["gps_points"] and not summary["territory"]:
    st.warning("No territory is configured. Visit territory status and compliance are unavailable.", icon=":material/location_off:")

if missed_count or outside_stops or summary["untracked_minutes"] > 0:
    st.warning(
        f"Review needed: {missed_count} missed planned visit(s), {len(outside_stops)} stop(s) outside the territory, "
        f"and {summary['untracked_minutes']:.0f} minute(s) of GPS gaps.",
        title="Field-day exceptions",
        icon=":material/notification_important:",
    )
else:
    st.success("No missed planned visits, out-of-territory stops, or long GPS gaps were detected.", title="Field day looks on track")

with st.container(horizontal=True):
    st.metric(
        "Planned visits completed",
        f"{completed_count} / {planned_count}",
        help="A visit counts as complete only when a detected stop matches that lead on the planned date.",
        border=True,
    )
    st.metric(
        "Territory compliance",
        f"{compliance:.1f}%" if summary["gps_inside_minutes"] + summary["gps_outside_minutes"] else "—",
        help="Estimated from GPS intervals of 15 minutes or less. Long gaps are excluded.",
        border=True,
    )
    st.metric("Route distance", f"{summary['total_distance_km']:.2f} km", border=True)
    observed = summary["observed_gps_minutes"]
    gps_coverage = observed / (observed + summary["untracked_minutes"]) * 100 if observed + summary["untracked_minutes"] else 0
    st.metric("GPS coverage", f"{gps_coverage:.1f}%", help="Coverage within the time between the first and last recorded GPS point.", border=True)
    st.metric("Missed planned visits", missed_count, border=True)

map_col, visits_col = st.columns([1.35, 1], gap="large")
with map_col:
    with st.container(border=True):
        st.subheader("Route and territory")
        if summary["gps_points"]:
            st_folium(build_map(summary), width=None, height=490, use_container_width=True)
            st.caption("The route shows recorded GPS samples. Stops are colored by territory status; lead markers show known locations.")
        else:
            st.info("No GPS points were recorded for this date.", icon=":material/location_searching:")

with visits_col:
    with st.container(border=True):
        st.subheader("Planned visit review")
        st.caption("Completion is matched by lead and date, not by total visit count.")
        if review.empty:
            st.info("No visits were planned or detected for this day.")
        else:
            st.dataframe(
                review,
                hide_index=True,
                height=490,
                alt="Planned leads, visit completion, arrival, dwell time, and territory status for the selected field day.",
            )

with st.container(border=True):
    st.subheader("Field-day details")
    detail_col, quality_col = st.columns(2)
    with detail_col:
        st.markdown("**Route summary**")
        st.table(
            {
                "GPS span": f"{summary['tracked_minutes']:.0f} min",
                "Observed intervals": f"{summary['observed_gps_minutes']:.0f} min",
                "GPS gaps": f"{summary['untracked_minutes']:.0f} min",
                "Detected stop dwell inside": f"{summary['in_territory_minutes']:.0f} min",
                "Detected stop dwell outside": f"{summary['out_territory_minutes']:.0f} min",
                "Stops detected": len(summary["stops"]),
                "Unplanned visits": unplanned_count,
            },
            border="horizontal",
            width="stretch",
            alt="Observed GPS time, gaps, detected stops, and unplanned visits for the selected field day.",
        )
    with quality_col:
        st.markdown("**Exceptions**")
        exception_rows = []
        for stop in outside_stops:
            exception_rows.append({
                "Type": "Outside territory",
                "Location": stop["name"],
                "Time": stop["start"].strftime("%H:%M"),
                "Duration (min)": stop["duration_min"],
            })
        for stop in unknown_stops:
            exception_rows.append({
                "Type": "Unmatched stop",
                "Location": "Unidentified stop",
                "Time": stop["start"].strftime("%H:%M"),
                "Duration (min)": stop["duration_min"],
            })
        if exception_rows:
            st.dataframe(
                exception_rows,
                hide_index=True,
                alt="Out-of-territory and unmatched stops requiring manager review.",
            )
        else:
            st.caption("No stop-level exceptions detected.")

with st.expander("Recorded activities and GPS points"):
    st.dataframe(
        [{"Activity": item["name"], "Time": item["timestamp"].strftime("%H:%M"), "Latitude": item["lat"], "Longitude": item["lon"]}
         for item in summary["activities"]],
        hide_index=True,
        alt="Activities logged during the selected field day.",
    )
    st.dataframe(
        [{"Time": timestamp.strftime("%H:%M:%S"), "Latitude": lat, "Longitude": lon}
         for timestamp, lat, lon in summary["gps_points"]],
        hide_index=True,
        alt="Recorded GPS samples for the selected field day.",
    )

show_trends = st.toggle("Show multi-day performance trends", value=False)
if show_trends:
    daily = build_daily_kpis()
    weekly = build_weekly_kpis()
    leads = build_lead_kpis()
    hourly = build_hourly_activity()

    if not daily.empty:
        st.subheader("Daily territory compliance")
        st.line_chart(
            daily.set_index("Date")["Territory Compliance (%)"],
            alt="Daily territory compliance across the selected dataset.",
        )
        st.subheader("Planned visit outcomes")
        st.bar_chart(
            daily.set_index("Date")[["Completed Planned Visits", "Missed Visits", "Unplanned Visits"]],
            alt="Completed, missed, and unplanned visits by date.",
        )
        st.dataframe(daily, hide_index=True, alt="Daily distance, GPS coverage, compliance, and planned visit KPIs.")

    if not weekly.empty:
        st.subheader("Weekly performance")
        st.dataframe(weekly, hide_index=True, alt="Weekly distance, compliance, and visit outcome KPIs.")

    if not leads.empty:
        st.subheader("Lead visit completion")
        st.dataframe(leads, hide_index=True, alt="Planned and actual visits, completion rate, and dwell time by lead.")
        st.bar_chart(
            leads.set_index("Lead")["Avg Dwell (min)"],
            alt="Average detected dwell time at each lead location.",
        )

    if not hourly.empty:
        st.subheader("Visit activity by hour")
        st.bar_chart(
            hourly.set_index("Time")["Visits"],
            alt="Detected lead visits by hour of day.",
        )

    if not daily.empty:
        st.download_button(
            "Download daily review CSV",
            daily.to_csv(index=False),
            "daily_field_review.csv",
            "text/csv",
            icon=":material/download:",
        )
    if not leads.empty:
        st.download_button(
            "Download lead review CSV",
            leads.to_csv(index=False),
            "lead_visit_review.csv",
            "text/csv",
            icon=":material/download:",
        )
