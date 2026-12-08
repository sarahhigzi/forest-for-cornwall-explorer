# I used this script to make the Explore map behave more
# consistently as people use the controls and the page updates.

from pathlib import Path
import ast
import shutil


ROOT = Path(__file__).resolve().parents[1]


HELPERS = '''
@st.cache_data(show_spinner=False, max_entries=8)
def _ex42_read_layer(path_string, modified_ns):
    return json.loads(
        Path(path_string).read_text(
            encoding="utf-8"
        )
    )


def _ex40_project_marker(
    location,
    tooltip,
    colour,
    radius=5,
):
    # One canvas circle instead of an HTML marker
    # and a separate decorative halo.
    return folium.CircleMarker(
        location=location,
        radius=max(5.5, float(radius)),
        color="#ffffff",
        weight=2,
        fill=True,
        fill_color=colour,
        fill_opacity=1,
        tooltip=str(tooltip),
        bubbling_mouse_events=False,
    )


def default_view(projects):
    # Consistent Cornwall overview.
    # Searching still provides closer views.
    return [50.42, -4.94], 9
'''


class FixPage(ast.NodeTransformer):
    def __init__(self):
        self.maps = 0

    def visit_Call(self, node):
        self.generic_visit(node)

        if not (
            isinstance(node.func, ast.Name)
            and node.func.id == "st_folium"
        ):
            return node

        node.keywords = [
            keyword
            for keyword in node.keywords
            if keyword.arg not in {
                "returned_objects",
                "return_on_hover",
            }
        ]

        # Movement stays in the browser.
        # Only project-click information returns to Streamlit.
        fields = [
            "last_object_clicked",
            "last_object_clicked_tooltip",
            "last_object_clicked_count",
        ]

        node.keywords.extend([
            ast.keyword(
                arg="returned_objects",
                value=ast.parse(
                    repr(fields),
                    mode="eval",
                ).body,
            ),
            ast.keyword(
                arg="return_on_hover",
                value=ast.Constant(value=False),
            ),
        ])

        for keyword in node.keywords:
            if keyword.arg == "key":
                for value in ast.walk(keyword.value):
                    if (
                        isinstance(value, ast.Constant)
                        and isinstance(value.value, str)
                    ):
                        value.value = (
                            value.value.replace(
                                "ex41_map_",
                                "ex42_map_",
                            )
                        )

        self.maps += 1
        return node


class FixMap(ast.NodeTransformer):
    def __init__(self):
        self.maps = 0
        self.reads = 0

    def visit_Call(self, node):
        self.generic_visit(node)

        if not (
            isinstance(node.func, ast.Attribute)
            and node.func.attr == "Map"
        ):
            return node

        settings = {
            "prefer_canvas": True,
            "scroll_wheel_zoom": False,
            "double_click_zoom": False,
            "inertia": False,
            "zoom_animation": False,
            "zoom_snap": 1,
            "zoom_delta": 1,
            "minZoom": 8,
            "maxZoom": 18,
            "max_bounds": True,
            "min_lat": 49.6,
            "max_lat": 51.35,
            "min_lon": -6.5,
            "max_lon": -3.6,
            "max_bounds_viscosity": 1.0,
        }

        node.keywords = [
            keyword
            for keyword in node.keywords
            if keyword.arg not in settings
        ]

        node.keywords.extend(
            ast.keyword(
                arg=name,
                value=ast.Constant(value=value),
            )
            for name, value in settings.items()
        )

        self.maps += 1
        return node

    def visit_Assign(self, node):
        self.generic_visit(node)

        assigns_layer = any(
            isinstance(target, ast.Name)
            and target.id == "layer"
            for target in node.targets
        )

        if assigns_layer:
            expression = (
                "_ex42_read_layer("
                "str(LAYER_DIR / filename), "
                "(LAYER_DIR / filename).stat().st_mtime_ns"
                ")"
            )

            node.value = ast.parse(
                expression,
                mode="eval",
            ).body

            self.reads += 1

        return node

    def visit_Expr(self, node):
        self.generic_visit(node)

        call = node.value

        if not (
            isinstance(call, ast.Call)
            and isinstance(call.func, ast.Attribute)
            and call.func.attr == "add_to"
        ):
            return node

        marker = call.func.value

        if not (
            isinstance(marker, ast.Call)
            and isinstance(marker.func, ast.Attribute)
            and marker.func.attr == "CircleMarker"
        ):
            return node

        decorative_halo = any(
            keyword.arg == "interactive"
            and isinstance(
                keyword.value,
                ast.Constant,
            )
            and keyword.value.value is False
            for keyword in marker.keywords
        )

        if decorative_halo:
            return None

        return node


def main():
    page_path = ROOT / "app/explore_page.py"
    map_path = ROOT / "app/explore_map.py"

    page_tree = ast.parse(
        page_path.read_text(encoding="utf-8")
    )

    explore = next(
        node
        for node in page_tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "explore"
    )

    page_fix = FixPage()
    page_fix.visit(explore)

    if page_fix.maps != 1:
        raise ValueError(
            "Expected one Explore map. "
            "No files saved."
        )

    map_tree = ast.parse(
        map_path.read_text(encoding="utf-8")
    )

    build = next(
        node
        for node in map_tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "build_map"
    )

    map_fix = FixMap()
    map_fix.visit(build)

    if (
        map_fix.maps != 1
        or map_fix.reads != 1
    ):
        raise ValueError(
            "The map file differs from the "
            "expected version. No files saved."
        )

    replaced_helpers = {
        "_ex42_read_layer",
        "_ex40_project_marker",
        "default_view",
    }

    map_tree.body = [
        node
        for node in map_tree.body
        if not (
            isinstance(node, ast.FunctionDef)
            and node.name in replaced_helpers
        )
    ]

    has_streamlit_import = any(
        isinstance(node, ast.Import)
        and any(
            alias.name == "streamlit"
            and alias.asname == "st"
            for alias in node.names
        )
        for node in map_tree.body
    )

    if not has_streamlit_import:
        map_tree.body.insert(
            1,
            ast.Import(
                names=[
                    ast.alias(
                        name="streamlit",
                        asname="st",
                    )
                ]
            ),
        )

    map_tree.body.extend(
        ast.parse(HELPERS).body
    )

    sources = [
        (
            page_path,
            ast.unparse(
                ast.fix_missing_locations(page_tree)
            ) + "\n",
        ),
        (
            map_path,
            ast.unparse(
                ast.fix_missing_locations(map_tree)
            ) + "\n",
        ),
    ]

    # Validate both changes before saving either file.
    for path, source in sources:
        compile(
            source,
            str(path),
            "exec",
        )

    for path, source in sources:
        backup = (
            ROOT
            / "app/backups"
            / f"{path.stem}_before_stage42.py"
        )

        backup.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        if not backup.exists():
            shutil.copy2(path, backup)

        path.write_text(
            source,
            encoding="utf-8",
        )

        print(
            "Updated:",
            path.relative_to(ROOT),
        )

    print("Stage 42 complete.")
    print(
        "Use + and − to zoom. "
        "Dragging still pans the map."
    )
    print(
        "No project data or analysis outputs "
        "were changed."
    )


if __name__ == "__main__":
    main()