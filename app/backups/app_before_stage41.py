"""Forest for Cornwall Explorer — interactive dissertation dashboard.

Display checked project, catchment and LSOA outputs. The map uses
project points; pages explain what their context can and cannot show.
"""
from pathlib import Path
import base64

import pandas as pd
pd.options.future.infer_string = False

import streamlit as st  

from data import load_all_projects, load_map_projects
from pages import PAGES
from home_page import home
from ui import navigation


APP_DIR = Path(__file__).resolve().parent

st.set_page_config(
    page_title="Forest for Cornwall Explorer",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# HOME_STARTUP_NO_FLASH
if st.query_params.get("page", "Home") == "Home":
    st.markdown("""<style>
    .stApp {
        background: #f7f6f0 !important;
    }

    .site-nav,
    .st-key-page_guidance_intro,
    header[data-testid="stHeader"],
    [data-testid="stMain"] [data-testid="stExpander"] {
        display: none !important;
    }

    [data-testid="stMainBlockContainer"] {
        max-width: none !important;
        padding: 0 0 0 210px !important;
    }

    @media (max-width: 1150px) {
        [data-testid="stMainBlockContainer"] {
            padding-left: 185px !important;
        }
    }

    @media (max-width: 600px) {
        [data-testid="stMainBlockContainer"] {
            padding-left: 0 !important;
        }
    }
    </style>""", unsafe_allow_html=True)

css = (APP_DIR / "styles.css").read_text(encoding="utf-8")

for stylesheet in (
    "explore_style.css",
    "landscape_style.css",
    "home_style.css",
):
    path = APP_DIR / stylesheet
    if path.is_file():
        css += "\n" + path.read_text(encoding="utf-8")

photo = APP_DIR / "assets" / "cornwall_coast.png"
image_value = (
    "url(data:image/png;base64,"
    + base64.b64encode(photo.read_bytes()).decode()
    + ")"
) if photo.is_file() else "none"

st.markdown(
    "<style>" + css.replace("__HERO_IMAGE__", image_value) + "</style>",
    unsafe_allow_html=True,
)

# Use separate page files where they exist. Otherwise keep the existing
# versions already defined in pages.py.
if (APP_DIR / "explore_page.py").is_file():
    from explore_page import explore
    PAGES["Explore"] = explore

if (APP_DIR / "landscape_page.py").is_file():
    from landscape_page import landscape
    PAGES["Landscape"] = landscape

if (APP_DIR / "progress_page.py").is_file():
    from progress_page import progress
    PAGES["Progress"] = progress

from future_page import projections, clustering
PAGES["Home"] = home
PAGES["Projections"] = projections
PAGES["Clustering"] = clustering

from delivery_page import delivery
PAGES['Delivery & Distribution']=delivery

page = st.query_params.get("page", "Home")
if page not in PAGES:
    page = "Home"

if st.query_params.get("page", "Home") != "Home":
    navigation(page, list(PAGES))

from page_guidance import render_page_guidance
if st.query_params.get("page", "Home") != "Home":
    render_page_guidance(page)

st.markdown("<style>" + (Path(__file__).resolve().parent / "summary_cards.css").read_text(encoding="utf-8") + "</style>", unsafe_allow_html=True)

if page in {'Delivery & Distribution', 'Projections', 'Clustering'}:
    PAGES[page]()
    st.stop()

try:
    all_projects = load_all_projects()
    mapped = load_map_projects()
except (FileNotFoundError, ValueError) as exc:
    st.error(str(exc))
    st.stop()

PAGES[page](all_projects, mapped)

