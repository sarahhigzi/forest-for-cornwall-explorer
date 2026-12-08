# I used this script to fix how the interactive parts of Explore
# work together. It helps keep the map and the information shown
# on the page in step when someone makes a choice.

from pathlib import Path
import ast
import shutil


ROOT = Path(__file__).resolve().parents[1]


APP_CODE = '''
"""
Forest for Cornwall Explorer — application entry point.
"""

from pathlib import Path
import base64
import importlib

import streamlit as st


APP_DIR = Path(__file__).resolve().parent

st.set_page_config(
    page_title="Forest for Cornwall Explorer",
    layout="wide",
    initial_sidebar_state="collapsed",
)

requested_page = st.query_params.get("page", "Home")


# Home and Explore provide their own complete layouts.
# Do not render the legacy navigation or styles first.
if requested_page in {"Home", "Explore"}:
    from home_page import HOME_STYLE

    st.markdown(
        HOME_STYLE,
        unsafe_allow_html=True,
    )

    if requested_page == "Explore":
        from explore_page import (
            explore,
            STYLE,
            EXTRA_STYLE,
        )

        st.markdown(
            STYLE + EXTRA_STYLE,
            unsafe_allow_html=True,
        )

        render = explore

    else:
        from home_page import home
        render = home

    from data import (
        load_all_projects,
        load_map_projects,
    )

    try:
        all_projects = load_all_projects()
        mapped = load_map_projects()

    except (FileNotFoundError, ValueError) as exc:
        st.error(str(exc))
        st.stop()

    render(all_projects, mapped)
    st.stop()


# Keep the existing page system for the other sections.
from pages import PAGES
from ui import navigation
from data import load_all_projects, load_map_projects


css = (
    APP_DIR / "styles.css"
).read_text(encoding="utf-8")

for filename in (
    "explore_style.css",
    "landscape_style.css",
    "home_style.css",
):
    path = APP_DIR / filename

    if path.is_file():
        css += "\\n" + path.read_text(
            encoding="utf-8"
        )

photo = APP_DIR / "assets/images/cornwall_coast.png"

if not photo.is_file():
    photo = APP_DIR / "assets/cornwall_coast.png"

image_value = (
    "url(data:image/png;base64,"
    + base64.b64encode(
        photo.read_bytes()
    ).decode()
    + ")"
) if photo.is_file() else "none"

st.markdown(
    "<style>"
    + css.replace("__HERO_IMAGE__", image_value)
    + "</style>",
    unsafe_allow_html=True,
)


for page_name, module_name, function_name in (
    ("Explore", "explore_page", "explore"),
    ("Landscape", "landscape_page", "landscape"),
    ("Progress", "progress_page", "progress"),
):
    if (
        APP_DIR / (module_name + ".py")
    ).is_file():
        module = importlib.import_module(
            module_name
        )

        PAGES[page_name] = getattr(
            module,
            function_name,
        )


from home_page import home
from future_page import projections, clustering
from delivery_page import delivery

PAGES.update({
    "Home": home,
    "Projections": projections,
    "Clustering": clustering,
    "Delivery & Distribution": delivery,
})

page = requested_page

if page not in PAGES:
    st.query_params["page"] = "Home"
    st.rerun()

navigation(page, list(PAGES))

from page_guidance import render_page_guidance
render_page_guidance(page)

summary = APP_DIR / "summary_cards.css"

if summary.is_file():
    st.markdown(
        "<style>"
        + summary.read_text(encoding="utf-8")
        + "</style>",
        unsafe_allow_html=True,
    )

if page in {
    "Delivery & Distribution",
    "Projections",
    "Clustering",
}:
    PAGES[page]()
    st.stop()

try:
    all_projects = load_all_projects()
    mapped = load_map_projects()

except (FileNotFoundError, ValueError) as exc:
    st.error(str(exc))
    st.stop()

PAGES[page](all_projects, mapped)
'''


CLICK_CODE = '''
def _ex40_clicked_project(response, projects):
    from html import unescape
    import math
    import re

    if projects.empty:
        return None

    identifiers = projects[
        "planting_number"
    ].astype(str)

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

    # Accept the explicit project ID first.
    # A mouse click need not match the stored coordinates exactly.
    if token in set(identifiers):
        return token

    clicked = response.get(
        "last_object_clicked"
    )

    if not isinstance(clicked, dict):
        return None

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

    same_location = (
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
        same_location
    ].tolist()

    return (
        candidates[0]
        if len(candidates) == 1
        else None
    )
'''


KEY_CODE = '''
def _ex41_layer_key(name, colour, description):
    if name in (
        "Existing woodland",
        "Priority habitats",
    ):
        swatch = (
            f"background:{colour};"
            f"border:1px solid {colour};"
            "height:11px;opacity:.75;"
        )

    else:
        pattern = (
            "solid"
            if name == "Management catchments"
            else "dashed"
            if name == "Operational catchments"
            else "dotted"
        )

        swatch = (
            "background:transparent;"
            "border:0;"
            f"border-top:3px {pattern} {colour};"
            "height:0;opacity:1;"
        )

    return (
        '<div class="ex8-key">'
        '<span class="ex8-swatch" style="'
        + swatch
        + '"></span>'
        + escape(description)
        + "</div>"
    )
'''


DASHES = {
    "Management catchments": "",
    "Operational catchments": "10 5",
    "River waterbody catchments": "3 5",
    "LSOA boundaries": "1 4",
}


class RepairPage(ast.NodeTransformer):
    def __init__(self):
        self.maps = 0
        self.builders = 0
        self.reruns = 0
        self.keys = 0

    def visit_Call(self, node):
        self.generic_visit(node)

        if (
            isinstance(node.func, ast.Name)
            and node.func.id == "_ex41_layer_key"
        ):
            self.keys += 1

        if (
            isinstance(node.func, ast.Name)
            and node.func.id == "build_map"
        ):
            if len(node.args) != 6:
                raise ValueError(
                    "Unexpected map-call format. "
                    "No files saved."
                )

            # Keep the generated map script stable.
            # Pass changes of view through st_folium instead.
            node.args[3] = ast.Constant(value=None)

            node.args[4] = ast.parse(
                "[50.35, -4.85]",
                mode="eval",
            ).body

            node.args[5] = ast.Constant(value=9)

            self.builders += 1

        if (
            isinstance(node.func, ast.Name)
            and node.func.id == "st_folium"
        ):
            node.keywords = [
                keyword
                for keyword in node.keywords
                if keyword.arg not in {
                    "center",
                    "zoom",
                }
            ]

            centre_expression = (
                "{"
                "'lat': st.session_state['ex7_centre'][0], "
                "'lng': st.session_state['ex7_centre'][1]"
                "}"
            )

            node.keywords.extend([
                ast.keyword(
                    arg="center",
                    value=ast.parse(
                        centre_expression,
                        mode="eval",
                    ).body,
                ),
                ast.keyword(
                    arg="zoom",
                    value=ast.parse(
                        "int(st.session_state['ex7_zoom'])",
                        mode="eval",
                    ).body,
                ),
            ])

            for keyword in node.keywords:
                if keyword.arg == "key":
                    for value in ast.walk(
                        keyword.value
                    ):
                        if (
                            isinstance(value, ast.Constant)
                            and isinstance(
                                value.value,
                                str,
                            )
                        ):
                            value.value = (
                                value.value.replace(
                                    "ex40_map_",
                                    "ex41_map_",
                                )
                            )

            self.maps += 1

        if (
            isinstance(node.func, ast.Attribute)
            and node.func.attr == "markdown"
            and node.args
        ):
            contains_layer_key = any(
                isinstance(value, ast.Constant)
                and isinstance(value.value, str)
                and 'class="ex8-key"' in value.value
                for value in ast.walk(node.args[0])
            )

            if contains_layer_key:
                node.args[0] = ast.parse(
                    "_ex41_layer_key("
                    "name, colour, description"
                    ")",
                    mode="eval",
                ).body

                self.keys += 1

        return node

    def visit_If(self, node):
        self.generic_visit(node)

        handles_click = any(
            isinstance(value, ast.Name)
            and value.id == "clicked"
            for value in ast.walk(node.test)
        )

        if handles_click:
            body = []

            for child in node.body:
                is_forced_rerun = (
                    isinstance(child, ast.Expr)
                    and isinstance(
                        child.value,
                        ast.Call,
                    )
                    and isinstance(
                        child.value.func,
                        ast.Attribute,
                    )
                    and child.value.func.attr
                    == "rerun"
                )

                if is_forced_rerun:
                    self.reruns += 1
                else:
                    body.append(child)

            node.body = body

        return node


def main():
    page_path = ROOT / "app/explore_page.py"
    map_path = ROOT / "app/explore_map.py"
    app_path = ROOT / "app/app.py"

    page_tree = ast.parse(
        page_path.read_text(encoding="utf-8")
    )

    transformer = RepairPage()

    explore = next(
        node
        for node in page_tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "explore"
    )

    transformer.visit(explore)

    if (
        transformer.maps != 1
        or transformer.builders != 1
        or transformer.keys != 1
    ):
        raise ValueError(
            "The Explore file differs from "
            "the uploaded version. No files saved."
        )

    page_tree.body = [
        node
        for node in page_tree.body
        if not (
            isinstance(node, ast.FunctionDef)
            and node.name in {
                "_ex40_clicked_project",
                "_ex41_layer_key",
            }
        )
    ]

    page_tree.body.extend(
        ast.parse(
            CLICK_CODE + "\n" + KEY_CODE
        ).body
    )

    page_source = (
        ast.unparse(
            ast.fix_missing_locations(page_tree)
        )
        + "\n"
    )

    map_tree = ast.parse(
        map_path.read_text(encoding="utf-8")
    )

    map_tree.body = [
        node
        for node in map_tree.body
        if not (
            isinstance(node, ast.Assign)
            and any(
                isinstance(target, ast.Name)
                and target.id == "LAYER_DASHES"
                for target in node.targets
            )
        )
    ]

    map_tree.body.append(
        ast.parse(
            "LAYER_DASHES = " + repr(DASHES)
        ).body[0]
    )

    for node in ast.walk(map_tree):
        if not (
            isinstance(node, ast.Call)
            and isinstance(
                node.func,
                ast.Attribute,
            )
            and node.func.attr == "GeoJson"
        ):
            continue

        # Context polygons should not intercept project selection.
        node.keywords = [
            keyword
            for keyword in node.keywords
            if keyword.arg != "interactive"
        ]

        node.keywords.append(
            ast.keyword(
                arg="interactive",
                value=ast.Constant(value=False),
            )
        )

        for keyword in node.keywords:
            if keyword.arg != "style_function":
                continue

            uses_layer_colour = any(
                isinstance(value, ast.Name)
                and value.id == "colour"
                for value in ast.walk(keyword.value)
            )

            if uses_layer_colour:
                expression = """
lambda feature, c=colour, fill=filled, n=name: {
    "color": c,
    "weight": 0.7 if fill else 2.5,
    "opacity": 1,
    "fillColor": c,
    "fillOpacity": 0.32 if fill else 0,
    "dashArray": LAYER_DASHES.get(n, ""),
}
"""

                keyword.value = ast.parse(
                    expression.strip(),
                    mode="eval",
                ).body

    map_source = (
        ast.unparse(
            ast.fix_missing_locations(map_tree)
        )
        + "\n"
    )

    sources = [
        (
            app_path,
            APP_CODE.strip() + "\n",
        ),
        (
            page_path,
            page_source,
        ),
        (
            map_path,
            map_source,
        ),
    ]

    # Validate every updated file before saving.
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
            / f"{path.stem}_before_stage41.py"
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

    print("Stage 41 complete.")
    print(
        "Data and analysis outputs were not changed."
    )


if __name__ == "__main__":
    main()