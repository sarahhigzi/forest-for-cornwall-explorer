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


# SHARED_PAGE_HEADINGS_53
from shared_typography import apply_page_typography as _apply_headings53

if st.query_params.get("page", "Home") in {
    "Home",
    "Explore",
    "Progress",
}:
    _apply_headings53()



# PROGRESS_DESIGN_ROUTE_46
# Progress loads audited records without importing map loaders.
if st.query_params.get("page", "Home") == "Progress":
    from progress_page import (
        progress as _progress_design,
        load_progress_records,
    )

    try:
        _progress_records = load_progress_records()

    except (FileNotFoundError, ValueError) as exc:
        st.error(str(exc))
        st.stop()

    _progress_design(_progress_records)

    _apply_headings53()

    st.stop()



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

    _apply_headings53()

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
        css += "\n" + path.read_text(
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
