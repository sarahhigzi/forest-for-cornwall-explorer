# This script prepares the map data for the Nature Recovery page.
# It gets the habitat information into a form the app can show
# alongside the project locations.

import ast
import json
from pathlib import Path
import shutil

import geopandas as gpd
import pyogrio
from pyproj import Transformer
from shapely.geometry import box

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'data/raw/habitats/priority_habitats_extracted/Priority_Habitat_Inventory_England.gpkg'
PROJECTS = ROOT / 'data/processed/app/projects_for_map.geojson'
LAYER = ROOT / 'data/processed/app/layers/priority_habitats.geojson'
PAGE = ROOT / 'app/nature_page.py'
REPORT = ROOT / 'outputs/app_data/app_priority_habitat_layer_report.json'

MAP_FUNCTION = '''def project_map(data):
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
'''


def main():
    for path in [SOURCE, PROJECTS, PAGE]:
        if not path.is_file():
            raise FileNotFoundError(path)
    text = PAGE.read_text(encoding='utf-8')
    tree = ast.parse(text)
    functions = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'project_map']
    if len(functions) != 1:
        raise ValueError('Expected one project_map function; no files changed.')
    node = functions[0]
    lines = text.splitlines(keepends=True)
    updated = ''.join(lines[:node.lineno-1]) + MAP_FUNCTION.rstrip() + '\n\n' + ''.join(lines[node.end_lineno:]).lstrip('\n')
    updated = updated.replace('year_options + ["Date not recorded"]', 'year_options')
    # Remove only the unknown status entry in the filter's option list.
    parsed = ast.parse(updated)
    nature = next(node for node in parsed.body if isinstance(node, ast.FunctionDef) and node.name == 'nature')
    changes = []
    for node in ast.walk(nature):
        if isinstance(node, ast.List) and any(isinstance(item, ast.Constant) and item.value == 'All project points' for item in node.elts):
            node.elts = [item for item in node.elts if not (isinstance(item, ast.Constant) and item.value == 'Status not recorded')]
            changes.append((node.lineno, node.end_lineno, ast.unparse(node)))
    lines = updated.splitlines(keepends=True)
    for first, last, replacement in sorted(changes, reverse=True):
        # The original list may occupy only part of a line.
        node = next(n for n in ast.walk(nature) if isinstance(n, ast.List) and n.lineno == first and n.end_lineno == last)
        original = ast.get_source_segment(updated, node)
        updated = updated.replace(original, replacement, 1)
    state_fix = '''    # Clear selections belonging to the previous filter options.
    if st.session_state.get("nr_status") == "Status not recorded":
        st.session_state["nr_status"] = "All project points"
    if "Date not recorded" in st.session_state.get("nr_years", []):
        st.session_state["nr_years"] = [value for value in st.session_state["nr_years"] if value != "Date not recorded"]
'''
    if '# Clear selections belonging to the previous filter options.' not in updated:
        pos = updated.index('\n', updated.index('def nature(')) + 1
        updated = updated[:pos] + state_fix + updated[pos:]
    updated = updated.replace('Habitat polygons are not yet included in this display.', 'Green polygons show mapped priority habitat, simplified for display.')
    ast.parse(updated)

    features = json.loads(PROJECTS.read_text(encoding='utf-8'))['features']
    points = gpd.GeoDataFrame.from_features(features, crs='EPSG:4326').to_crs('EPSG:27700')
    bounds = points.total_bounds
    extent = box(bounds[0]-5000, bounds[1]-5000, bounds[2]+5000, bounds[3]+5000)
    source_layer = 'Priority_Habitat_Inventory_England'
    info = pyogrio.read_info(SOURCE, layer=source_layer)
    if not info.get('crs'):
        raise ValueError('The habitat source has no CRS; export stopped.')
    transformer = Transformer.from_crs('EPSG:27700', info['crs'], always_xy=True)
    bbox = transformer.transform_bounds(*extent.bounds, densify_pts=21)
    print('Reading the actual habitat polygons near the projects...')
    habitats = gpd.read_file(SOURCE, layer=source_layer, bbox=bbox, engine='pyogrio')
    if 'mainhabs' not in habitats.columns:
        raise ValueError('Expected mainhabs in the habitat source.')
    habitats = habitats.to_crs('EPSG:27700')
    habitats = habitats.loc[habitats.geometry.notna() & ~habitats.geometry.is_empty].copy()
    habitats.geometry = habitats.geometry.make_valid()
    habitats = gpd.clip(habitats, extent, keep_geom_type=True)
    habitats.geometry = habitats.geometry.simplify(10, preserve_topology=True)
    habitats = habitats.loc[~habitats.geometry.is_empty].copy()
    if habitats.empty:
        raise ValueError('No habitat polygons found. Page not changed.')
    display = habitats[['mainhabs', 'geometry']].rename(columns={'mainhabs':'habitat_description'})
    display['habitat_description'] = display.habitat_description.fillna('Description not recorded')
    display = display.to_crs('EPSG:4326')
    LAYER.parent.mkdir(parents=True, exist_ok=True)
    LAYER.write_text(display.to_json(drop_id=True), encoding='utf-8')
    backup = ROOT / 'app/backups/nature_page_before_habitat_polygons.py'
    backup.parent.mkdir(parents=True, exist_ok=True)
    if not backup.exists():
        shutil.copy2(PAGE, backup)
    PAGE.write_text(updated, encoding='utf-8')
    report = {'stage':26, 'source':str(SOURCE.relative_to(ROOT)), 'display_features':len(display), 'bbox_buffer_metres':5000, 'simplification_metres':10, 'display_only':True, 'interpretation':'Priority habitat polygons, not Nature Recovery opportunity areas. Analysis and project attributes unchanged.'}
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))
    print('Saved:', LAYER)
    print('Updated:', PAGE)
    print('Backup:', backup)
    print('Saved:', REPORT)


if __name__ == '__main__':
    main()
