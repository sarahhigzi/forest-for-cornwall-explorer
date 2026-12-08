# This file handles loading the prepared data for the dashboard.
# Keeping the loading code here gives different pages a shared way
# to read the same information.

import json
from pathlib import Path

import pandas as pd

pd.options.future.infer_string = False

import streamlit as st


ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
APP_DATA = PROCESSED / "app"
OUTPUTS = ROOT / "outputs"


@st.cache_data(show_spinner=False)
def load_all_projects():
    path = PROCESSED / "planting_all_audited.csv"
    if not path.is_file():
        raise FileNotFoundError(f"Run Stage 1 first: {path}")

    data = pd.read_csv(path, low_memory=False)

    for column in (
        "Number of Trees",
        "Gross Area (Ha)",
        "Hedgerow Planted (m)",
        "Planting Year",
    ):
        data[column] = pd.to_numeric(data[column], errors="coerce")

    return data


@st.cache_data(show_spinner=False)
def load_map_projects():
    path = APP_DATA / "projects_for_map.geojson"
    if not path.is_file():
        raise FileNotFoundError(f"Run Stage 20 first: {path}")

    document = json.loads(path.read_text(encoding="utf-8"))
    if document.get("type") != "FeatureCollection":
        raise ValueError(
            "The project map file is not a FeatureCollection."
        )

    records = [
        feature["properties"]
        for feature in document["features"]
    ]
    data = pd.DataFrame(records)

    if data.empty or data["planting_number"].duplicated().any():
        raise ValueError("The map needs one row per project.")

    data["year_label"] = data["planting_year"].apply(
        lambda value: (
            str(int(value))
            if pd.notna(value)
            else "Date not recorded"
        )
    )

    return data


@st.cache_data(show_spinner=False)
def load_layer(filename):
    allowed = {
        "management_catchments.geojson",
        "operational_catchments.geojson",
        "river_waterbody_catchments.geojson",
        "cornwall_lsoa_context.geojson",
    }
    if filename not in allowed:
        raise ValueError("Unknown map layer")

    path = APP_DATA / "layers" / filename
    if not path.is_file():
        raise FileNotFoundError(f"Run Stages 21–22 first: {path}")

    return json.loads(path.read_text(encoding="utf-8"))


@st.cache_data(show_spinner=False)
def load_table(relative_path):
    allowed = {
        "progress_analysis/by_year_cumulative.csv",
        "progress_analysis/planting_type_by_year.csv",
        "progress_analysis/funding_overall.csv",
        "landscape_context/landscape_proximity_overall.csv",
        "priority_habitats/priority_habitat_by_description.csv",
        "landscape_communities/landscape_context_by_imd_decile.csv",
    }
    if relative_path not in allowed:
        raise ValueError("Unknown analysis table")

    path = OUTPUTS / relative_path
    if not path.is_file():
        raise FileNotFoundError(
            f"The analysis table is missing: {path}"
        )

    return pd.read_csv(path, low_memory=False)