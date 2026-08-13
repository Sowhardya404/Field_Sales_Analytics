"""
mapping.py
-----------
Builds the folium map used both by the live Streamlit dashboard (app.py)
and the static HTML exporter (map_generator.py), so the two don't drift
out of sync the way they had before (app.py and map_generator.py used to
duplicate near-identical, but not identical, map-building code).
"""

import folium


def build_map(summary):
    territory = summary["territory"]
    center = [territory["center_lat"], territory["center_lon"]] if territory else [22.5726, 88.3639]

    m = folium.Map(location=center, zoom_start=13)

    # Assigned territory geofence
    if territory:
        folium.Circle(
            location=[territory["center_lat"], territory["center_lon"]],
            radius=territory["radius_km"] * 1000,
            popup=f"Assigned Territory: {territory['name']}",
            color="#3388ff",
            fill=True,
            fill_opacity=0.08,
        ).add_to(m)

    # Full route travelled today
    route_points = [(lat, lon) for _, lat, lon in summary["gps_points"]]
    if len(route_points) > 1:
        folium.PolyLine(route_points, color="gray", weight=3, opacity=0.7).add_to(m)

    # Known leads (not necessarily visited today)
    for lead in summary["leads"]:
        folium.Marker(
            [lead["lat"], lead["lon"]],
            popup=f"Lead: {lead['name']}",
            icon=folium.Icon(color="blue", icon="info-sign"),
        ).add_to(m)

    # Detected stops = where time was actually spent, colored by territory status
    for stop in summary["stops"]:
        inside = stop["in_territory"]
        color = "green" if inside else "red"
        popup = (
            f"<b>{stop['name']}</b><br>"
            f"{stop['start'].strftime('%H:%M')} – {stop['end'].strftime('%H:%M')} "
            f"({stop['duration_min']} min)<br>"
            f"{'Inside' if inside else 'OUTSIDE'} territory "
            f"({stop['distance_from_center_km']} km from center)"
        )
        folium.Marker(
            [stop["lat"], stop["lon"]],
            popup=popup,
            tooltip=f"{stop['name']} · {stop['duration_min']} min",
            icon=folium.Icon(color=color, icon="ok-sign" if inside else "remove-sign"),
        ).add_to(m)

    return m
