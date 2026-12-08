# I used this script to tidy up the Explore map. It refines how
# the map and its information are displayed so people can read
# it more easily as they move around Cornwall.

from pathlib import Path
import ast
import shutil


ROOT = Path(__file__).resolve().parents[1]


POINT_COLOURS = {
    "Woodland": "#00A66C",
    "Hedgerow": "#00BFE5",
    "Agroforestry / parkland": "#F58232",
    "Orchard": "#F3CC39",
    "Shelterbelt": "#9463E8",
    "Other / not recorded": "#647482",
    "Multiple planting groups": "#E45B91",
}


LAYER_COLOURS = {
    "Existing woodland": "#099447",
    "Priority habitats": "#C42D91",
    "Management catchments": "#0969ED",
    "Operational catchments": "#E87500",
    "River waterbody catchments": "#783CE0",
    "LSOA boundaries": "#263645",
}


POLISH_CSS = """
<style>
.ex9-guide-title {
    font-family: Arial, Helvetica, sans-serif !important;
    font-size: clamp(23px, 2.3vw, 31px) !important;
    font-weight: 600 !important;
    letter-spacing: -.045em;
    line-height: 1.15 !important;
    color: #153d32 !important;
    margin: 17px 0 13px !important;
}

.ex9-guide-bubble {
    background: #eff0e7;
    border: 1px solid #dfe4d5;
    border-radius: 22px;
    padding: 22px 24px 15px;
    margin-bottom: 23px;
}

.ex9-guide-bubble .ex7-step-label {
    font-size: 11px;
}

.ex9-guide-bubble .ex7-step p {
    font-size: 12px !important;
}

.ex9-guide-bubble .ex7-route {
    margin-top: 14px;
    height: 25px;
}

.ex8-swatch {
    opacity: 1 !important;
    border-radius: 2px;
}

.ex8-key {
    color: #65715e !important;
}

.st-key-explore_v7 [data-baseweb="select"] > div {
    min-height: 42px !important;
    height: 42px !important;
    background: #fcfcf8 !important;
    border: 1px solid #cdd7c5 !important;
    border-radius: 8px !important;
    box-shadow: none !important;
    font-family: Arial, Helvetica, sans-serif !important;
    font-size: 14px !important;
    font-weight: 500 !important;
    color: #244b3b !important;
}

.st-key-explore_v7 [data-baseweb="select"] > div > div {
    font-family: Arial, Helvetica, sans-serif !important;
    font-size: 14px !important;
    font-weight: 500 !important;
    color: #244b3b !important;
}

.st-key-explore_v7 [data-baseweb="select"] input {
    font-size: 14px !important;
}

.st-key-explore_v7 [data-testid="stButton"] button,
.st-key-explore_v7 [data-testid="stPopover"] button,
.st-key-explore_v7 [data-testid="stDownloadButton"] button {
    min-height: 42px !important;
    height: 42px !important;
    padding: 8px 14px !important;
    background: #fcfcf8 !important;
    border: 1px solid #cdd7c5 !important;
    border-radius: 8px !important;
    box-shadow: none !important;
    color: #244b3b !important;
    font-family: Arial, Helvetica, sans-serif !important;
    font-size: 14px !important;
    font-weight: 500 !important;
}

.st-key-explore_v7 [data-testid="stButton"] button p,
.st-key-explore_v7 [data-testid="stPopover"] button p,
.st-key-explore_v7 [data-testid="stDownloadButton"] button p {
    font-family: Arial, Helvetica, sans-serif !important;
    font-size: 14px !important;
    font-weight: 500 !important;
    line-height: 20px !important;
    margin: 0 !important;
}

.st-key-explore_v7 button:focus-visible {
    outline: 2px solid #387f78 !important;
    outline-offset: 2px;
}

@media (max-width: 600px) {
    .ex9-guide-bubble {
        padding: 19px;
        border-radius: 17px;
    }

    .st-key-explore_v7 [data-testid="stButton"] button,
    .st-key-explore_v7 [data-testid="stPopover"] button,
    .st-key-explore_v7 [data-testid="stDownloadButton"] button {
        height: auto !important;
    }
}
</style>
"""


NEW_INSTRUCTIONS = '''
def instructions():
    steps = [
        (
            "#879b54",
            "01 / SEARCH",
            "Find a town or project identifier. "
            "Choose a suggestion to move the map.",
        ),
        (
            "#387f78",
            "02 / FILTER",
            "Choose years, planting types and funding. "
            "Projects can have more than one planting type.",
        ),
        (
            "#b18b4c",
            "03 / EXPLORE",
            "Select a project point to open its details. "
            "Pan and zoom to explore the wider landscape.",
        ),
    ]

    content = "".join(
        f'<div class="ex7-step" style="--step:{colour}">'
        '<div class="ex7-step-top">'
        f'<span class="ex7-step-label">{title}</span>'
        '</div>'
        f'<p>{description}</p>'
        '</div>'
        for colour, title, description in steps
    )

    return (
        '<section aria-label="Map instructions">'
        '<div class="ex7-title ex9-guide-title" '
        'role="heading" aria-level="2">'
        'How to use this map'
        '</div>'
        '<div class="ex9-guide-bubble">'
        '<div class="ex7-steps">'
        + content
        + '</div>'
        '<svg class="ex7-route" viewBox="0 0 1200 44" '
        'preserveAspectRatio="none" aria-hidden="true">'
        '<path d="M2 32H355V12H400" fill="none" '
        'stroke="#879b54" stroke-width="5" '
        'stroke-linejoin="round"/>'
        '<path d="M400 12H755V32H800" fill="none" '
        'stroke="#387f78" stroke-width="5" '
        'stroke-linejoin="round"/>'
        '<path d="M800 32H1180" fill="none" '
        'stroke="#b18b4c" stroke-width="5"/>'
        '<path d="M1174 23l18 9-18 9Z" fill="#b18b4c"/>'
        '</svg>'
        '</div>'
        '</section>'
    )
'''


NEW_MAP = '''
def build_map(
    projects,
    overlays,
    basemap,
    selected,
    centre,
    zoom,
):
    m = folium.Map(
        location=centre,
        zoom_start=zoom,
        tiles=None,
        zoom_control=False,
        control_scale=True,
        prefer_canvas=True,
    )

    if basemap == "Satellite":
        folium.TileLayer(
            tiles=(
                "https://services.arcgisonline.com/ArcGIS/rest/"
                "services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
            ),
            attr=(
                "Tiles &copy; Esri — Source: Esri, Vantor, "
                "Earthstar Geographics, and the GIS User Community"
            ),
            name="World Imagery",
            max_zoom=19,
        ).add_to(m)

        folium.TileLayer(
            tiles=(
                "https://services.arcgisonline.com/ArcGIS/rest/"
                "services/Reference/World_Boundaries_and_Places/"
                "MapServer/tile/{z}/{y}/{x}"
            ),
            attr="Labels &copy; Esri and contributors",
            name="Place labels",
            overlay=True,
            control=False,
            max_zoom=19,
            max_native_zoom=15,
        ).add_to(m)

    else:
        folium.TileLayer(
            "OpenStreetMap",
            name="Street map",
        ).add_to(m)

    for name in overlays:
        filename, colour = LAYERS[name]

        layer = json.loads(
            (LAYER_DIR / filename).read_text(
                encoding="utf-8"
            )
        )

        filled = name in (
            "Existing woodland",
            "Priority habitats",
        )

        if not filled:
            # White casing makes boundaries visible on dark imagery.
            folium.GeoJson(
                layer,
                name=name + " outline",
                control=False,
                style_function=lambda feature: {
                    "color": "#ffffff",
                    "weight": 4.8,
                    "opacity": 0.9,
                    "fillOpacity": 0,
                },
                interactive=False,
            ).add_to(m)

        folium.GeoJson(
            layer,
            name=name,
            style_function=lambda feature, c=colour, fill=filled: {
                "color": c,
                "weight": 0.7 if fill else 2.5,
                "opacity": 1,
                "fillColor": c,
                "fillOpacity": 0.32 if fill else 0,
            },
            highlight_function=lambda feature: {
                "weight": 3.5,
                "fillOpacity": 0.18,
            },
        ).add_to(m)

    for row in projects.itertuples(index=False):
        active = str(row.planting_number) == selected

        location = [
            float(row.latitude),
            float(row.longitude),
        ]

        radius = 8 if active else 5

        # White halo separates each point from the basemap.
        folium.CircleMarker(
            location,
            radius=radius + 1.7,
            color="#ffffff",
            weight=1.7,
            fill=True,
            fill_color="#ffffff",
            fill_opacity=1,
            interactive=False,
        ).add_to(m)

        # A dark rim also keeps points clear on light streets.
        folium.CircleMarker(
            location,
            radius=radius,
            color="#233b38",
            weight=0.9,
            fill=True,
            fill_color=COLOURS[
                point_group(row.planting_types)
            ],
            fill_opacity=1,
            tooltip=str(row.planting_number),
        ).add_to(m)

    controls = MacroElement()

    controls._template = Template(
        """
        {% macro script(this, kwargs) %}
        L.control.zoom({
            position: 'topright'
        }).addTo({{this._parent.get_name()}});
        {% endmacro %}
        """
    )

    controls.add_to(m)

    m.get_root().header.add_child(
        folium.Element(
            """
            <style>
            .leaflet-container {
                font-family: Arial, Helvetica, sans-serif;
                background: #cadbd8;
            }

            .leaflet-control-zoom {
                border: 0 !important;
                box-shadow: 0 2px 12px #153d3230 !important;
            }

            .leaflet-control-zoom a {
                color: #153d32 !important;
            }

            .leaflet-tooltip {
                border: 0;
                border-radius: 5px;
                padding: 6px 10px;
            }
            </style>
            """
        )
    )

    return m
'''


def replace_function(source, name, replacement):
    node = next(
        item
        for item in ast.parse(source).body
        if isinstance(item, ast.FunctionDef)
        and item.name == name
    )

    lines = source.splitlines(keepends=True)

    return (
        "".join(lines[:node.lineno - 1])
        + replacement.strip()
        + "\n"
        + "".join(lines[node.end_lineno:])
    )


def is_polish_assignment(node):
    return (
        isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name)
            and target.id == "EXPLORE_POLISH_CSS"
            for target in node.targets
        )
    )


def is_polish_application(node):
    return (
        isinstance(node, ast.AugAssign)
        and isinstance(node.target, ast.Name)
        and node.target.id == "STYLE"
        and isinstance(node.value, ast.Name)
        and node.value.id == "EXPLORE_POLISH_CSS"
    )


def main():
    page_path = ROOT / "app/explore_page.py"
    map_path = ROOT / "app/explore_map.py"

    page_source = replace_function(
        page_path.read_text(encoding="utf-8"),
        "instructions",
        NEW_INSTRUCTIONS,
    )

    page_tree = ast.parse(page_source)

    # Keep the point legend and map colours synchronised.
    for node in page_tree.body:
        if not (
            isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Call)
        ):
            continue

        call = node.value

        if (
            isinstance(call.func, ast.Attribute)
            and isinstance(call.func.value, ast.Name)
            and call.func.value.id == "COLOURS"
            and call.func.attr == "update"
        ):
            call.args = [
                ast.parse(
                    repr(POINT_COLOURS),
                    mode="eval",
                ).body
            ]

    # Replace this script's styling if it has been run before.
    page_tree.body = [
        node
        for node in page_tree.body
        if not (
            is_polish_assignment(node)
            or is_polish_application(node)
        )
    ]

    page_source = (
        ast.unparse(page_tree)
        + "\nEXPLORE_POLISH_CSS = "
        + repr(POLISH_CSS)
        + "\nSTYLE += EXPLORE_POLISH_CSS\n"
    )

    map_source = replace_function(
        map_path.read_text(encoding="utf-8"),
        "build_map",
        NEW_MAP,
    )

    map_tree = ast.parse(map_source)

    for node in map_tree.body:
        if not isinstance(node, ast.Assign):
            continue

        names = [
            target.id
            for target in node.targets
            if isinstance(target, ast.Name)
        ]

        if "COLOURS" in names:
            node.value = ast.parse(
                repr(POINT_COLOURS),
                mode="eval",
            ).body

        if "LAYERS" in names:
            layers = ast.literal_eval(node.value)

            layers = {
                name: (
                    specification[0],
                    LAYER_COLOURS.get(
                        name,
                        specification[1],
                    ),
                )
                for name, specification in layers.items()
            }

            node.value = ast.parse(
                repr(layers),
                mode="eval",
            ).body

    map_source = ast.unparse(map_tree) + "\n"

    # Check both updated files before writing either one.
    ast.parse(page_source)
    ast.parse(map_source)

    for path, source in (
        (page_path, page_source),
        (map_path, map_source),
    ):
        backup = (
            ROOT
            / "app/backups"
            / f"{path.stem}_before_stage39.py"
        )

        backup.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        if not backup.exists():
            shutil.copy2(path, backup)

        path.write_text(source, encoding="utf-8")

        print("Updated:", path.relative_to(ROOT))

    print("Stage 39 complete.")
    print(
        "Data, display-layer files and analytical "
        "outputs were not changed."
    )


if __name__ == "__main__":
    main()