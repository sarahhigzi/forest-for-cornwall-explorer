# I used this script to fix how a project is selected on Explore.
# The aim is for the project someone chooses to match the details
# they see on the page.

from pathlib import Path
import ast
import shutil


ROOT = Path(__file__).resolve().parents[1]


MARKER_HELPER = '''
def _ex40_project_marker(
    location,
    tooltip,
    colour,
    radius=5,
):
    from html import escape

    diameter = int(round(float(radius) * 2)) + 2

    marker_html = (
        '<div style="width:28px;height:28px;display:flex;'
        'align-items:center;justify-content:center;cursor:pointer">'
        f'<span style="display:block;width:{diameter}px;'
        f'height:{diameter}px;'
        f'background:{escape(str(colour), quote=True)};'
        'border:2px solid white;border-radius:50%;'
        'box-shadow:0 0 0 1px #233b38;'
        'box-sizing:border-box"></span></div>'
    )

    return folium.Marker(
        location=location,
        tooltip=str(tooltip),
        title="Project " + str(tooltip),
        icon=folium.DivIcon(
            html=marker_html,
            icon_size=(28, 28),
            icon_anchor=(14, 14),
            class_name="ex40-project-marker",
        ),
    )
'''


SELECTION_HELPER = '''
def _ex40_clicked_project(response, projects):
    from html import unescape
    import math
    import re

    if projects.empty:
        return None

    identifiers = projects["planting_number"].astype(str)

    tooltip = response.get(
        "last_object_clicked_tooltip"
    )

    token = (
        unescape(
            re.sub(r"<[^>]*>", "", tooltip)
        ).strip()
        if isinstance(tooltip, str)
        else None
    )

    clicked = response.get("last_object_clicked")

    if isinstance(clicked, dict):
        try:
            latitude = float(clicked["lat"])
            longitude = float(clicked["lng"])
        except (KeyError, TypeError, ValueError):
            return None

        if not (
            math.isfinite(latitude)
            and math.isfinite(longitude)
        ):
            return None

        # Match the marker's stored location.
        # Do not select an arbitrary nearest project.
        matches = (
            pd.to_numeric(
                projects["latitude"],
                errors="coerce",
            )
            .sub(latitude)
            .abs()
            .le(1e-7)
            &
            pd.to_numeric(
                projects["longitude"],
                errors="coerce",
            )
            .sub(longitude)
            .abs()
            .le(1e-7)
        )

        candidates = identifiers.loc[
            matches
        ].tolist()

        if token in candidates:
            return token

        if len(candidates) == 1:
            return candidates[0]

        # Do not guess if several records share a location.
        return None

    # Support responses that supply an ID without coordinates.
    return (
        token
        if token in set(identifiers)
        else None
    )
'''


class FixMap(ast.NodeTransformer):
    def __init__(self):
        self.markers = 0

    def visit_Call(self, node):
        self.generic_visit(node)

        if (
            isinstance(node.func, ast.Name)
            and node.func.id == "_ex40_project_marker"
        ):
            self.markers += 1
            return node

        if not (
            isinstance(node.func, ast.Attribute)
            and node.func.attr == "CircleMarker"
        ):
            return node

        keywords = {
            keyword.arg: keyword.value
            for keyword in node.keywords
            if keyword.arg
        }

        # Leave decorative, noninteractive halos unchanged.
        if "tooltip" not in keywords:
            return node

        location = keywords.get("location")

        if location is None:
            location = (
                node.args[0]
                if node.args
                else None
            )

        if (
            location is None
            or "fill_color" not in keywords
        ):
            raise ValueError(
                "The project-marker format needs checking. "
                "No files were saved."
            )

        self.markers += 1

        replacement = ast.Call(
            func=ast.Name(
                id="_ex40_project_marker",
                ctx=ast.Load(),
            ),
            args=[location],
            keywords=[
                ast.keyword(
                    arg="tooltip",
                    value=keywords["tooltip"],
                ),
                ast.keyword(
                    arg="colour",
                    value=keywords["fill_color"],
                ),
                ast.keyword(
                    arg="radius",
                    value=keywords.get(
                        "radius",
                        ast.Constant(value=5),
                    ),
                ),
            ],
        )

        return ast.copy_location(
            replacement,
            node,
        )


class FixPage(ast.NodeTransformer):
    def __init__(self):
        self.maps = 0
        self.selections = 0

    def visit_Call(self, node):
        self.generic_visit(node)

        if not (
            isinstance(node.func, ast.Name)
            and node.func.id == "st_folium"
        ):
            return node

        self.maps += 1

        for keyword in node.keywords:
            if keyword.arg == "returned_objects":
                fields = ast.literal_eval(
                    keyword.value
                )

                for field in (
                    "last_object_clicked",
                    "last_object_clicked_tooltip",
                    "last_object_clicked_count",
                ):
                    if field not in fields:
                        fields.append(field)

                keyword.value = ast.parse(
                    repr(fields),
                    mode="eval",
                ).body

            if keyword.arg == "key":
                for value in ast.walk(keyword.value):
                    if (
                        isinstance(value, ast.Constant)
                        and isinstance(value.value, str)
                    ):
                        value.value = (
                            value.value
                            .replace(
                                "ex8_map_",
                                "ex40_map_",
                            )
                            .replace(
                                "ex7_map_",
                                "ex40_map_",
                            )
                        )

        if not any(
            keyword.arg == "returned_objects"
            for keyword in node.keywords
        ):
            fields = [
                "last_object_clicked",
                "last_object_clicked_tooltip",
                "last_object_clicked_count",
                "bounds",
                "zoom",
            ]

            node.keywords.append(
                ast.keyword(
                    arg="returned_objects",
                    value=ast.parse(
                        repr(fields),
                        mode="eval",
                    ).body,
                )
            )

        return node

    def visit_Assign(self, node):
        self.generic_visit(node)

        if any(
            isinstance(target, ast.Name)
            and target.id == "clicked"
            for target in node.targets
        ):
            self.selections += 1

            node.value = ast.parse(
                "_ex40_clicked_project(response, filtered)",
                mode="eval",
            ).body

        return node


def prepare(path, helper, transformer):
    tree = ast.parse(
        path.read_text(encoding="utf-8")
    )

    helper_nodes = ast.parse(helper).body

    helper_names = {
        node.name
        for node in helper_nodes
        if isinstance(node, ast.FunctionDef)
    }

    # Avoid duplicate helpers if the script is run again.
    tree.body = [
        node
        for node in tree.body
        if not (
            isinstance(node, ast.FunctionDef)
            and node.name in helper_names
        )
    ]

    target_name = (
        "build_map"
        if isinstance(transformer, FixMap)
        else "explore"
    )

    function = next(
        (
            node
            for node in tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name == target_name
        ),
        None,
    )

    if function is None:
        raise ValueError(
            f"{path.name}: {target_name} was not found. "
            "No files were saved."
        )

    transformer.visit(function)

    tree.body.extend(helper_nodes)
    tree = ast.fix_missing_locations(tree)

    source = ast.unparse(tree) + "\n"

    compile(
        source,
        str(path),
        "exec",
    )

    return source


def main():
    map_path = ROOT / "app/explore_map.py"
    page_path = ROOT / "app/explore_page.py"

    map_fix = FixMap()
    page_fix = FixPage()

    map_source = prepare(
        map_path,
        MARKER_HELPER,
        map_fix,
    )

    page_source = prepare(
        page_path,
        SELECTION_HELPER,
        page_fix,
    )

    if (
        map_fix.markers != 1
        or page_fix.maps != 1
        or page_fix.selections != 1
    ):
        raise ValueError(
            "The app differs from the expected Explore version. "
            "No files were saved. Send the current "
            "explore_page.py and explore_map.py for checking."
        )

    # Both changes are validated before either file is saved.
    for path, source in (
        (map_path, map_source),
        (page_path, page_source),
    ):
        backup = (
            ROOT
            / "app/backups"
            / f"{path.stem}_before_stage40.py"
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

    print("Stage 40 complete.")
    print(
        "Project data and analysis outputs "
        "were not changed."
    )


if __name__ == "__main__":
    main()
