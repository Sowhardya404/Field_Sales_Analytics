"""Build the shared Folium map used by the dashboard and HTML exporter."""

from html import escape

import folium

MAX_ROUTE_GAP_SECONDS = 15 * 60


def build_map(summary):
    territory = summary["territory"]
    center = (
        [territory["center_lat"], territory["center_lon"]]
        if territory
        else [22.5726, 88.3639]
    )
    map_view = folium.Map(location=center, zoom_start=13)

    if territory:
        folium.Circle(
            location=[territory["center_lat"], territory["center_lon"]],
            radius=territory["radius_km"] * 1000,
            popup=f"Assigned territory: {escape(str(territory['name']))}",
            color="#3388ff",
            fill=True,
            fill_opacity=0.08,
        ).add_to(map_view)

    route_segments = []
    current_segment = []
    previous_time = None
    for timestamp, lat, lon in summary["gps_points"]:
        if previous_time is not None and (timestamp - previous_time).total_seconds() > MAX_ROUTE_GAP_SECONDS:
            if current_segment:
                route_segments.append(current_segment)
            current_segment = []
        current_segment.append((lat, lon))
        previous_time = timestamp
    if current_segment:
        route_segments.append(current_segment)
    for segment in route_segments:
        if len(segment) > 1:
            folium.PolyLine(segment, color="gray", weight=3, opacity=0.7).add_to(map_view)

    for lead in summary["leads"]:
        folium.Marker(
            [lead["lat"], lead["lon"]],
            popup=f"Lead: {escape(str(lead['name']))}",
            icon=folium.Icon(color="blue", icon="info-sign"),
        ).add_to(map_view)

    for stop in summary["stops"]:
        inside = stop["in_territory"]
        if inside is True:
            color, status, icon = "green", "Inside", "ok-sign"
        elif inside is False:
            color, status, icon = "red", "Outside", "remove-sign"
        else:
            color, status, icon = "gray", "Unverified", "question-sign"

        name = escape(str(stop["name"]))
        popup = (
            f"<b>{name}</b><br>"
            f"{stop['start'].strftime('%H:%M')} - {stop['end'].strftime('%H:%M')} "
            f"({stop['duration_min']} min)<br>"
            f"{status} territory ({stop['distance_from_center_km']} km from center)"
        )
        folium.Marker(
            [stop["lat"], stop["lon"]],
            popup=popup,
            tooltip=f"{name} - {stop['duration_min']} min",
            icon=folium.Icon(color=color, icon=icon),
        ).add_to(map_view)

    return map_view
