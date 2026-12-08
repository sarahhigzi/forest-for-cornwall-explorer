"""
Forest for Cornwall Explorer — Nature Recovery page.

Explore project points inside and near mapped priority habitat.
Filters change the map and summaries together. Points are not project
boundaries, and proximity does not measure restoration or connectivity.
"""
from html import escape
from pathlib import Path
import folium
from branca.element import MacroElement, Template
import pandas as pd
import streamlit as st
from streamlit_folium import st_folium

ROOT = Path(__file__).resolve().parents[1]
INSIDE = "Inside mapped priority habitat"
OUTSIDE = "Outside mapped priority habitat"
GREEN = "#397A57"
GOLD = "#C49A45"

CSS = """<style>
.nr-kicker{color:#9a783d;font-size:12px;font-weight:700;letter-spacing:.12em;text-transform:uppercase}
.nr-title{color:#16382C;font-family:Georgia,serif;font-size:clamp(27px,3vw,38px);margin:6px 0}
.nr-intro,.nr-note{color:#607166;font-size:13px;line-height:1.6}
.nr-stats{display:grid;grid-template-columns:repeat(3,1fr);gap:24px;margin:18px 0 24px}
.nr-stat{border-bottom:1px solid #cdd5c8;padding:8px 0 14px}
.nr-stat strong{display:block;font-size:clamp(25px,2.5vw,36px);color:#16382C;line-height:1.2}
.nr-stat span{display:block;font-size:12px;color:#607166;margin-top:6px}
.nr-heading{font-size:18px;color:#16382C;font-weight:650;margin:8px 0 14px}
.nr-panel{padding:18px;background:#eaeade;border-radius:8px;margin-bottom:24px}
.nr-ring-row{display:flex;align-items:center;gap:18px;margin:16px 0}
.nr-ring{width:88px;height:88px;border-radius:50%;display:grid;place-items:center;flex-shrink:0}
.nr-ring-core{background:#eaeade;width:65px;height:65px;border-radius:50%}
.nr-percent{font-size:30px;font-weight:700;color:#16382C}
.nr-group{border-top:1px solid #ccd3c5;padding:12px 0 0;margin-top:12px}
.nr-line{display:flex;justify-content:space-between;gap:12px;font-size:13px;margin:7px 0;color:#44594d}
.nr-dot{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:7px}
.nr-legend{display:flex;flex-wrap:wrap;gap:18px;font-size:12px;color:#44594d;margin:8px 0 12px}
.nr-bar-label{display:flex;justify-content:space-between;gap:14px;font-size:12px;margin:12px 0 5px;color:#44594d}
.nr-track{background:#e1e5d9;height:9px;border-radius:4px;overflow:hidden}
.nr-bar{height:9px;background:#397A57;border-radius:4px}
@media(max-width:600px){.nr-stats{gap:12px}.nr-stat strong{font-size:25px}}
</style>"""


def html(value):
    st.markdown(value, unsafe_allow_html=True)


def labels(value):
    if isinstance(value, (list, tuple)):
        return [str(x) for x in value if x is not None]
    return []


def measurement(data, column, suffix="", decimals=0):
    values = pd.to_numeric(data[column], errors="coerce")
    values = values.where(values.ge(0) & values.lt(float("inf")))
    if data.empty:
        return "No projects"
    if not values.notna().any():
        return "Not recorded"
    total = f"{values.sum(min_count=1):,.{decimals}f}{suffix}"
    if values.isna().any():
        total += " (partial)"
    return total


def relationship_panel(data):
    inside = data.priority_habitat_status.eq(INSIDE)
    outside = data.priority_habitat_status.eq(OUTSIDE)
    unknown = ~(inside | outside)
    percent = 100 * int(inside.sum()) / len(data) if len(data) else 0
    blocks = []
    for title, mask, colour in (
        ("Inside mapped habitat", inside, GREEN),
        ("Outside mapped habitat", outside, GOLD),
        ("Status not recorded", unknown, "#8b938b"),
    ):
        if title == "Status not recorded" and not mask.any():
            continue
        subset = data.loc[mask]
        rows = [("Project points", f"{len(subset):,}"),
                ("Recorded trees", measurement(subset, "number_of_trees")),
                ("Project area", measurement(subset, "project_area_ha", " ha", 1))]
        blocks.append(f'<div class="nr-group"><b><span class="nr-dot" style="background:{colour}"></span>{title}</b>' +
                      ''.join(f'<div class="nr-line"><span>{name}</span><strong>{escape(value)}</strong></div>' for name, value in rows) + '</div>')
    html('<div class="nr-panel"><div class="nr-heading">Priority habitat relationship</div>'
         f'<div class="nr-ring-row"><div class="nr-ring" style="background:conic-gradient({GREEN} 0% {percent}%,#d4d6c9 {percent}% 100%)"><div class="nr-ring-core"></div></div>'
         f'<div><div class="nr-percent">{percent:.1f}%</div><div class="nr-note">of selected project points<br>inside mapped habitat</div></div></div>' + ''.join(blocks) +
         '<p class="nr-note">Trees and area are whole-project totals, grouped by point location. They are not measurements of planting within the habitat polygon. Partial totals exclude missing measurements.</p></div>')


def habitat_chart(data):
    """Count selected habitat matches using Python's CSV reader."""
    import csv
    from collections import defaultdict

    path = ROOT / "outputs/priority_habitats/priority_habitat_matches.csv"

    html(
        '<div class="nr-heading">'
        'Habitats containing project points'
        '</div>'
    )

    if not path.is_file():
        st.caption("Run Stage 15 to create the habitat matches.")
        return

    def normalise_id(value):
        value = str(value).strip()
        if value.endswith(".0") and value[:-2].isdigit():
            return value[:-2]
        return value

    selected_ids = {
        normalise_id(row.planting_number)
        for row in data.itertuples(index=False)
        if row.priority_habitat_status == INSIDE
    }

    groups = defaultdict(set)

    with path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as handle:
        reader = csv.DictReader(handle)

        required = {
            "planting_number",
            "habitat_description",
        }

        if not required.issubset(reader.fieldnames or []):
            st.caption(
                "The habitat matches need planting_number "
                "and habitat_description columns."
            )
            return

        for row in reader:
            project_id = normalise_id(
                row.get("planting_number", "")
            )

            if project_id not in selected_ids:
                continue

            description = (
                row.get("habitat_description") or ""
            ).strip()

            groups[
                description or "Description not recorded"
            ].add(project_id)

    counts = sorted(
        (
            (description, len(project_ids))
            for description, project_ids in groups.items()
        ),
        key=lambda item: (-item[1], item[0]),
    )

    if not counts:
        st.caption(
            "No selected project points have a recorded habitat match."
        )
        return

    maximum = max(count for _, count in counts)

    for description, count in counts:
        width = 100 * count / maximum

        html(
            f'<div title="Project points: {count}">'
            '<div class="nr-bar-label">'
            f'<span>{escape(description)}</span>'
            f'<strong>{count}</strong>'
            '</div>'
            '<div class="nr-track">'
            f'<div class="nr-bar" style="width:{width:.2f}%"></div>'
            '</div>'
            '</div>'
        )

    st.caption(
        "Each bar counts distinct project points. A point can "
        "match more than one habitat description."
    )



def project_map(data):
    """Display real mapped habitat and individual project points."""
    import json
    map_obj = folium.Map(
        location=[50.35, -4.85], zoom_start=9,
        tiles="OpenStreetMap", zoom_control=False,
        control_scale=True, prefer_canvas=True,
    )
    zoom = MacroElement()
    zoom._template = Template("""{% macro script(this, kwargs) %}
    L.control.zoom({position: 'topright'}).addTo({{this._parent.get_name()}});
    {% endmacro %}""")
    map_obj.add_child(zoom)
    habitat_path = ROOT / "data/processed/app/layers/priority_habitats.geojson"
    if habitat_path.is_file():
        document = json.loads(habitat_path.read_text(encoding="utf-8"))
        if document.get("features"):
            folium.GeoJson(
                document, name="Mapped priority habitat",
                style_function=lambda feature: {
                    "color": "#397A57", "weight": 0.65,
                    "fillColor": "#91B79B", "fillOpacity": 0.5,
                },
                highlight_function=lambda feature: {
                    "weight": 1.5, "fillOpacity": 0.7,
                },
                tooltip=folium.GeoJsonTooltip(
                    fields=["habitat_description"], aliases=["Habitat"],
                    sticky=False,
                ),
            ).add_to(map_obj)
    groups = {
        label: folium.FeatureGroup(name=label).add_to(map_obj)
        for label in ["Inside mapped habitat", "Outside mapped habitat", "Status not recorded"]
        if label != "Status not recorded" or not data.priority_habitat_status.isin([INSIDE, OUTSIDE]).all()
    }
    for row in data.itertuples(index=False):
        label = row.priority_habitat_status
        if label not in (INSIDE, OUTSIDE):
            label = "Status not recorded"
        colour = "#16382C" if label == INSIDE else "#C49A45" if label == OUTSIDE else "#858d85"
        project_id = escape(str(row.planting_number))
        types = escape(", ".join(labels(row.planting_types)) or "Not recorded")
        popup = f"<b>Project {project_id}</b><br>{escape(label)}<br>Planting type: {types}"
        folium.CircleMarker(
            [row.latitude, row.longitude], radius=4,
            color="white", weight=0.9, fill=True,
            fill_color=colour, fill_opacity=0.95,
            tooltip=f"Project {project_id} · {escape(label)}",
            popup=folium.Popup(popup, max_width=300),
        ).add_to(groups[label])
    if not data.empty:
        map_obj.fit_bounds([
            [float(data.latitude.min()), float(data.longitude.min())],
            [float(data.latitude.max()), float(data.longitude.max())],
        ], max_zoom=12)
    legend = """<div style="position:absolute;bottom:28px;right:12px;z-index:1000;background:#F4F1E8;padding:12px 15px;border:1px solid #cbd2c4;border-radius:7px;color:#26332D;font:12px Arial;line-height:1.9;box-shadow:0 2px 8px #0002"><b>Map legend</b><br><span style="color:#16382C">●</span> Project point inside habitat<br><span style="color:#C49A45">●</span> Project point outside habitat<br><span style="background:#91B79B;border:1px solid #397A57;display:inline-block;width:10px;height:10px"></span> Mapped priority habitat</div>"""
    map_obj.get_root().html.add_child(folium.Element(legend))
    folium.LayerControl(collapsed=True, position="topleft").add_to(map_obj)
    return map_obj

def nature(all_projects, mapped):
    # Clear selections belonging to the previous filter options.
    if st.session_state.get("nr_status") == "Status not recorded":
        st.session_state["nr_status"] = "All project points"
    if "Date not recorded" in st.session_state.get("nr_years", []):
        st.session_state["nr_years"] = [value for value in st.session_state["nr_years"] if value != "Date not recorded"]
    html(CSS)
    html('<div class="nr-kicker">Nature Recovery</div><h1 class="nr-title">Planting and priority habitat</h1><p class="nr-intro">Explore where recorded planting points sit inside or near mapped priority habitat.</p>')
    required = {"planting_number", "planting_year", "planting_types", "latitude", "longitude", "priority_habitat_status", "nearest_priority_habitat_m", "number_of_trees", "project_area_ha"}
    if not required.issubset(mapped.columns):
        st.error("Missing app attributes: " + ", ".join(sorted(required - set(mapped.columns))))
        return
    if mapped.planting_number.duplicated().any():
        st.error("The app data contains duplicate project IDs. Run the app-data checks before continuing.")
        return
    data = mapped.copy()
    year_values = pd.to_numeric(data.planting_year, errors="coerce")
    year_options = sorted({str(int(x)) for x in year_values.dropna()})
    data["_year"] = year_values.map(lambda x: str(int(x)) if pd.notna(x) else "Date not recorded")
    type_options = sorted({x for value in data.planting_types for x in labels(value)})
    controls, main = st.columns([1, 4.3], gap="large")
    with controls:
        html('<div class="nr-heading">Explore habitat context</div>')
        st.caption("Selections apply to the map, figures and habitat chart.")
        years = st.multiselect("Planting year", year_options, key="nr_years")
        types = st.multiselect("Planting type", type_options, key="nr_types")
        status = st.selectbox("Habitat relationship", ['All project points', INSIDE, OUTSIDE], key="nr_status")
        distance = st.selectbox("Distance to mapped habitat", ["Any distance", "Within 100 m", "Within 500 m", "Within 1 km"], key="nr_distance")
        st.caption("An empty year or planting-type selection includes all values.")
        st.button("Reset filters", on_click=reset_filters, key="nr_reset", width="stretch")
    if years:
        data = data.loc[data._year.isin(years)]
    if types:
        data = data.loc[data.planting_types.map(lambda value: bool(set(labels(value)) & set(types)))]
    if status in (INSIDE, OUTSIDE):
        data = data.loc[data.priority_habitat_status.eq(status)]
    elif status == "Status not recorded":
        data = data.loc[~data.priority_habitat_status.isin([INSIDE, OUTSIDE])]
    distances = pd.to_numeric(data.nearest_priority_habitat_m, errors="coerce")
    limit = {"Within 100 m":100, "Within 500 m":500, "Within 1 km":1000}.get(distance)
    if limit is not None:
        data = data.loc[distances.ge(0) & distances.le(limit)]
    with main:
        distances = pd.to_numeric(data.nearest_priority_habitat_m, errors="coerce")
        distances = distances.where(distances.ge(0) & distances.lt(float("inf")))
        median = f"{distances.median():,.0f} m" if distances.notna().any() else "Not available"
        stats = [(f"{len(data):,}", "Selected project points"),
                 (f"{int(data.priority_habitat_status.eq(INSIDE).sum()):,}", "Inside mapped habitat"),
                 (median, "Median distance to habitat")]
        html('<div class="nr-stats">' + ''.join(f'<div class="nr-stat"><strong>{value}</strong><span>{label}</span></div>' for value,label in stats) + '</div>')
        if data.empty:
            st.info("No projects match these filters. Reset or broaden your selections.")
            return
        left, right = st.columns([2.2, 1], gap="large")
        with left:
            html('<div class="nr-heading">Project locations</div><div class="nr-legend"><span><i class="nr-dot" style="background:#397A57"></i>Inside mapped habitat</span><span><i class="nr-dot" style="background:#C49A45"></i>Outside mapped habitat</span></div>')
            st_folium(project_map(data), height=540, use_container_width=True,
                      returned_objects=[], key="nr_project_map")
            st.caption("Each marker is one project point. Hover for its status; click for planting type. Green polygons show mapped priority habitat, simplified for display. Map-layer visibility does not change the summaries.")
            st.download_button("Download selected project data", data.drop(columns="_year").to_csv(index=False).encode("utf-8"),
                               "nature_recovery_selected_projects.csv", "text/csv", key="nr_download")
        with right:
            relationship_panel(data)
            habitat_chart(data)
        with st.expander("What these results mean"):
            st.write("Priority Habitats Inventory describes mapped habitat. It is not the same as a Nature Recovery opportunity-area layer. Point overlap does not establish that the entire project is inside habitat, or that planting is suitable there. Projects outside mapped habitat can also have value; that value has not been measured here.")
            st.write(f"Distance is available for {distances.notna().sum():,} of {len(data):,} selected points. Missing measurements stay missing; recorded zeros are retained. These figures cover mappable projects, not all delivery records.")


def reset_filters():
    st.session_state["nr_years"] = []
    st.session_state["nr_types"] = []
    st.session_state["nr_status"] = "All project points"
    st.session_state["nr_distance"] = "Any distance"
