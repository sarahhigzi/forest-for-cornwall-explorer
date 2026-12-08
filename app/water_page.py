# This file builds the Water page. It groups planting projects
# by the areas that drain into rivers and streams, so people can
# explore delivery at different catchment scales.

from pathlib import Path
from html import escape
from urllib.parse import unquote, urlparse
import ast
import hashlib
import json
import re

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from home_page import HOME_STYLE, NAVIGATION, page_link, image_tag
from shared_typography import apply_page_typography


APP = Path(__file__).resolve().parent
ROOT = APP.parent
LAYERS = ROOT / "data/processed/app/layers"

TEAL = "#3f9294"
FOREST = "#24664f"
BLUE = "#527fa5"
PURPLE = "#8765a3"
GOLD = "#b48732"
CLAY = "#b26e52"

PALETTE = [
    FOREST, BLUE, PURPLE,
    GOLD, CLAY, TEAL, "#91b269",
]

LEVELS = {
    "Management": (
        "management_id",
        "management_name",
        "management_catchments.geojson",
    ),
    "Operational": (
        "operational_id",
        "operational_name",
        "operational_catchments.geojson",
    ),
    "River waterbody": (
        "river_waterbody_id",
        "river_waterbody_name",
        "river_waterbody_catchments.geojson",
    ),
}

METRICS = {
    "Projects": "_projects",
    "Trees": "_trees",
    "Gross project area (ha)": "_area",
    "Hedgerow (km)": "_hedge_km",
}

MATCHED = "Matched to 2022 classification row"
NO_ROW = "Source waterbody has no 2022 classification row"
NO_ASSIGNMENT = "No river waterbody assignment"
UNKNOWN = "Coverage not recorded"

IMAGES = {
    "hero": "water_catchments_hero.png",
    "journey": "water_catchment_journey.png",
    "footer": "water_river_banner.png",
}


STYLE = """
<style>
body:has(.st-key-water_design)
[data-testid="stMainBlockContainer"] {
    max-width: 1600px !important;
    padding: 28px 32px 44px
        calc(var(--ffc-rail, 210px) + 32px) !important;
}

.st-key-water_design {
    font-family: Arial, Helvetica, sans-serif;
    color: #153d32;
}

.st-key-water_design .wt-copy,
.st-key-water_design [data-testid="stMarkdownContainer"] p {
    max-width: none !important;
    width: 100%;
    font: 14px/1.7 Arial, Helvetica, sans-serif;
    color: #687363;
    overflow-wrap: anywhere;
}

.wt-copy {
    margin: 10px 0 18px;
}

.wt-crumb {
    font-size: 13px;
    color: #687363;
    border-bottom: 1px solid #dce0d3;
    padding-bottom: 16px;
}

.wt-hero {
    display: grid;
    grid-template-columns: 1fr 1.1fr;
    gap: 20px;
    align-items: center;
    margin: 20px 0 14px;
    min-height: 350px;
}

.wt-hero > div {
    min-width: 0;
}

.wt-hero-art {
    display: block;
    width: 100%;
    max-width: 100%;
    height: 390px;
    object-fit: contain;
    background: transparent;
}

html body [data-testid="stAppViewContainer"]
[data-testid="stMain"] [data-testid="stMainBlockContainer"]
.st-key-water_design .wt-hero h1 {
    font-size: var(
        --ffc-title-size,
        clamp(44px, 5.1vw, 78px)
    ) !important;
    line-height: 1.02 !important;
    letter-spacing: -.065em !important;
    margin: 14px 0 24px !important;
}

.st-key-water_design .wt-hero .wt-copy {
    font-size: 17px;
    line-height: 1.65;
    max-width: 440px !important;
}

.st-key-water_design [class*="st-key-wt_section_"] {
    background: #f0efe7;
    border: 1px solid #e1e4d7;
    border-radius: 24px;
    padding: 28px;
    margin-top: 22px;
}

.st-key-water_design h2 {
    margin: 10px 0 14px !important;
}

.st-key-water_design h3 {
    margin: 14px 0 16px !important;
}

.wt-journey {
    display: block;
    width: 100%;
    height: 280px;
    object-fit: contain;
    background: transparent;
}

.wt-legend {
    display: flex;
    gap: 10px 16px;
    flex-wrap: wrap;
    color: #354c42;
    font: 13px/1.5 Arial, Helvetica, sans-serif;
    margin: 12px 0 18px;
}

.wt-legend span {
    display: inline-flex;
    align-items: center;
    gap: 7px;
}

.wt-legend i {
    display: inline-block;
    width: 12px;
    height: 12px;
    border-radius: 50%;
    flex: none;
}

.st-key-water_design [data-testid="stColumn"] {
    min-width: 0;
}

.st-key-water_design iframe {
    border-radius: 16px;
}

.st-key-water_design [data-testid="stExpander"] {
    background: #f7f6f0;
    border: 1px solid #cdd4c9;
    border-radius: 14px;
}

.st-key-water_design [data-testid="stLatex"] {
    text-align: center;
    overflow-x: auto;
    padding: 18px 0;
}

.wt-figures {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    margin: 22px 0 14px;
}

.wt-figures > div {
    padding: 6px 22px;
    border-left: 1px solid #dce0d3;
    min-width: 0;
}

.wt-figures > div:first-child {
    border: 0;
    padding-left: 0;
}

.wt-figures strong {
    display: block;
    font-size: clamp(25px, 2.8vw, 39px);
    line-height: 1.15;
    letter-spacing: -.04em;
    margin-bottom: 12px;
    color: #153d32;
}

.wt-figures span {
    display: block;
    font-size: 13px;
    line-height: 1.5;
    color: #687363;
}

.wt-guide {
    margin: 26px 0;
}

.wt-guide-line {
    height: 1px;
    background: linear-gradient(
        90deg, #83965a, #387f78, #b48732
    );
    margin: 28px 10% 24px;
    position: relative;
}

.wt-guide-line::before,
.wt-guide-line::after {
    content: "";
    position: absolute;
    top: -3px;
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: #83965a;
}

.wt-guide-line::after {
    right: 0;
    background: #b48732;
}

.wt-guide-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 18px;
}

.wt-guide-card {
    position: relative;
    background: #faf9f4;
    border: 1px solid #dce2d2;
    border-radius: 24px;
    padding: 26px;
    min-width: 0;
    box-shadow: 0 10px 25px #153d3205;
}

.wt-step {
    font-size: 12px;
    font-weight: 700;
    letter-spacing: .14em;
    color: #83965a;
    margin: 8px 50px 26px 0;
}

.wt-step-number {
    position: absolute;
    right: 22px;
    top: 22px;
    width: 42px;
    height: 42px;
    border-radius: 50%;
    display: grid;
    place-items: center;
    background: #eaf0df;
    color: #83965a;
    font-size: 15px;
}

.wt-guide-card:nth-child(2) .wt-step {
    color: #387f78;
}

.wt-guide-card:nth-child(2) .wt-step-number {
    background: #e3efeb;
    color: #387f78;
}

.wt-guide-card:nth-child(3) .wt-step {
    color: #b48732;
}

.wt-guide-card:nth-child(3) .wt-step-number {
    background: #f2eadc;
    color: #b48732;
}

.st-key-water_design .wt-guide-card h3 {
    font-size: 23px !important;
    line-height: 1.2 !important;
    letter-spacing: -.025em !important;
    margin: 0 0 18px !important;
}

.wt-availability {
    padding: 22px;
    background: #e4ede6;
    border-radius: 18px;
    margin: 16px 0 22px;
}

.wt-availability strong {
    font-size: 25px;
    letter-spacing: -.03em;
    color: #153d32;
}

.wt-availability-bar {
    height: 12px;
    border-radius: 10px;
    background: #e8d7ca;
    overflow: hidden;
    margin: 16px 0;
}

.wt-availability-bar span {
    display: block;
    height: 100%;
    background: #3f9294;
}

.wt-profile-note {
    padding: 18px 22px;
    border-radius: 16px;
    background: #f7f6f0;
    margin: 12px 0;
}

.wt-footer {
    position: relative;
    isolation: isolate;
    display: flex;
    align-items: center;
    min-height: 280px;
    border-radius: 24px;
    overflow: hidden;
    margin-top: 28px;
}

.wt-footer > img {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    object-fit: cover;
    z-index: -2;
}

.wt-footer::before {
    content: "";
    position: absolute;
    inset: 0;
    z-index: -1;
    background: linear-gradient(
        90deg,
        rgba(14,45,35,.9),
        rgba(14,45,35,.55) 60%,
        rgba(14,45,35,.15)
    );
}

.wt-footer > div {
    padding: 32px;
    max-width: 700px;
}

html body [data-testid="stAppViewContainer"]
[data-testid="stMain"] [data-testid="stMainBlockContainer"]
.st-key-water_design .wt-footer h2 {
    color: white !important;
    -webkit-text-fill-color: white !important;
}

.st-key-water_design .wt-footer .wt-copy {
    color: #f7f6f0 !important;
}

.wt-links {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
}

.wt-links a {
    background: #cddd79;
    border-radius: 30px;
    padding: 10px 16px;
    color: #153d32 !important;
    text-decoration: none;
    font-size: 13px;
    font-weight: 700;
}

@media (max-width: 900px) {
    .wt-hero {
        grid-template-columns: 1fr 1fr;
    }

    .wt-hero-art {
        height: 320px;
    }

    .wt-guide-grid {
        grid-template-columns: 1fr;
    }

    .wt-guide-line {
        display: none;
    }

    .wt-figures {
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 20px 0;
    }

    .wt-figures > div:nth-child(3) {
        border: 0;
        padding-left: 0;
    }
}

@media (max-width: 850px) {
    .st-key-water_design [data-testid="stHorizontalBlock"] {
        flex-direction: column;
    }

    .st-key-water_design [data-testid="stColumn"] {
        width: 100% !important;
        flex: 1 1 100% !important;
    }

    .wt-hero {
        grid-template-columns: 1fr;
        gap: 0;
    }

    .wt-hero-art {
        height: 300px;
    }

    .wt-journey {
        height: 300px;
    }
}

@media (max-width: 600px) {
    body:has(.st-key-water_design)
    [data-testid="stMainBlockContainer"] {
        padding: 20px 18px 32px !important;
    }

    .st-key-water_design [class*="st-key-wt_section_"] {
        padding: 18px;
        border-radius: 18px;
    }

    .wt-footer > div {
        padding: 22px;
    }

    .wt-hero-art {
        height: 260px;
    }

    .wt-guide-card {
        padding: 22px;
        border-radius: 18px;
    }

    .wt-figures strong {
        font-size: 27px;
    }

    .wt-figures > div {
        padding-right: 12px;
        padding-left: 14px;
    }
}
</style>
"""


def copy(text):
    st.markdown(
        '<div class="wt-copy">'
        + escape(str(text))
        + "</div>",
        unsafe_allow_html=True,
    )


def heading(number, title, description):
    st.markdown(
        '<div class="pg-kicker">'
        + number
        + " · WATER EVIDENCE</div><h2>"
        + escape(title)
        + "</h2>",
        unsafe_allow_html=True,
    )
    copy(description)


def picture(kind, css=""):
    path = APP / "assets/images" / IMAGES[kind]

    return image_tag(
        path if path.is_file() else None,
        alt=(
            "Conceptual catchment illustration"
            if kind != "footer"
            else "Illustrative wooded river valley"
        ),
        css_class=css,
        lazy=kind != "hero",
    )


def figures(items):
    st.markdown(
        '<div class="wt-figures">'
        + "".join(
            "<div><strong>"
            + escape(str(value))
            + "</strong><span>"
            + escape(label)
            + "</span></div>"
            for label, value in items
        )
        + "</div>",
        unsafe_allow_html=True,
    )


def normal_id(value):
    if value is None or isinstance(
        value, (list, dict, tuple, set)
    ):
        return ""

    if pd.isna(value):
        return ""

    value = str(value).strip()

    if value.casefold() in {
        "", "nan", "none", "not recorded",
        "unassigned", "<na>",
    }:
        return ""

    if value.startswith(("http://", "https://")):
        value = unquote(
            urlparse(value).path.rstrip("/").split("/")[-1]
        )

    return re.sub(r"^(\d+)\.0+$", r"\1", value)


def text_series(data, column):
    if column not in data:
        return pd.Series(
            "", index=data.index, dtype=object
        )

    return data[column].map(normal_id)


def numeric(data, column):
    if column not in data:
        return pd.Series(
            np.nan, index=data.index, dtype=float
        )

    values = pd.to_numeric(
        data[column], errors="coerce"
    ).astype(float)

    return values.where(
        np.isfinite(values) & values.ge(0)
    )


def labels(value):
    if isinstance(value, str):
        if value.strip().startswith("["):
            try:
                value = ast.literal_eval(value)
            except (ValueError, SyntaxError):
                value = [value]
        else:
            value = [value]

    if not isinstance(
        value, (list, tuple, set, np.ndarray)
    ):
        return ["Not recorded"]

    return sorted({
        str(item).strip()
        for item in value
        if str(item).strip()
    }) or ["Not recorded"]


def prepare(mapped):
    data = mapped.copy().reset_index(drop=True)

    if "planting_number" not in data:
        raise ValueError(
            "Water needs planting_number "
            "from load_map_projects()."
        )

    data["planting_number"] = text_series(
        data, "planting_number"
    )

    if (
        data.planting_number.eq("").any()
        or data.planting_number.duplicated().any()
    ):
        raise ValueError(
            "Water requires one record per unique, "
            "non-empty planting_number."
        )

    for identifier, name, _ in LEVELS.values():
        data[identifier] = text_series(data, identifier)
        data[name] = text_series(data, name)

    data["_trees"] = numeric(
        data, "number_of_trees"
    )

    area = next(
        (
            column
            for column in [
                "gross_project_area_ha",
                "area_ha",
                "area_hectares",
                "total_area_ha",
                "project_area_ha",
                "Gross Area (Ha)",
            ]
            if column in data
        ),
        None,
    )

    data["_area"] = (
        numeric(data, area) if area else np.nan
    )

    data["_hedge_km"] = (
        numeric(data, "hedgerow_planted_m") / 1000
    )

    year = next(
        (
            column
            for column in [
                "planting_year",
                "Planting Year",
            ]
            if column in data
        ),
        None,
    )

    data["_year"] = (
        numeric(data, year) if year else np.nan
    )

    data["_year"] = data["_year"].where(
        data["_year"].mod(1).eq(0)
    )

    if "planting_types" in data:
        data["_types"] = data.planting_types.map(labels)
    else:
        data["_types"] = [
            ["Not recorded"] for _ in range(len(data))
        ]

    supplied = text_series(
        data, "waterbody_classification_status"
    )

    data["_coverage"] = supplied.where(
        supplied.isin([
            MATCHED,
            NO_ROW,
            NO_ASSIGNMENT,
        ]),
        UNKNOWN,
    )

    data.loc[
        data.river_waterbody_id.eq(""),
        "_coverage",
    ] = NO_ASSIGNMENT

    data.loc[
        data.river_waterbody_id.ne("")
        & data["_coverage"].eq(NO_ASSIGNMENT),
        "_coverage",
    ] = UNKNOWN

    return data


def aggregate(data, level):
    identifier, name, _ = LEVELS[level]
    rows = []

    assigned = data.loc[
        data[identifier].ne("")
    ]

    for identity, part in assigned.groupby(
        identifier, sort=False
    ):
        names = part[name].loc[
            part[name].ne("")
        ]

        row = {
            "Catchment ID": identity,
            "Catchment": (
                names.iloc[0]
                if len(names)
                else identity
            ),
            "_projects": len(part),
        }

        for field in [
            "_trees", "_area", "_hedge_km"
        ]:
            row[field] = part[field].sum(
                min_count=1
            )
            row[field + "_known"] = int(
                part[field].notna().sum()
            )

        rows.append(row)

    return pd.DataFrame(
        rows,
        columns=[
            "Catchment ID",
            "Catchment",
            "_projects",
            "_trees",
            "_trees_known",
            "_area",
            "_area_known",
            "_hedge_km",
            "_hedge_km_known",
        ],
    )


def finish(fig, x=None, y=None, height=400):
    fig.update_layout(
        template="none",
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="Arial,Helvetica,sans-serif",
            size=14,
            color="#354c42",
        ),
        showlegend=False,
        margin=dict(
            l=25, r=35, t=20, b=60
        ),
        hoverlabel=dict(
            bgcolor="#f7f6f0",
            font=dict(
                size=14,
                color="#153d32",
            ),
        ),
    )

    fig.update_xaxes(
        title=x,
        automargin=True,
        title_standoff=18,
        tickfont=dict(size=14),
        title_font=dict(size=16),
        gridcolor="#dce0d3",
        zeroline=False,
    )

    fig.update_yaxes(
        title=y,
        automargin=True,
        title_standoff=18,
        tickfont=dict(size=14),
        title_font=dict(size=16),
        gridcolor="#dce0d3",
        zeroline=False,
    )

    return fig


def draw(fig, key):
    st.plotly_chart(
        fig,
        width="stretch",
        theme=None,
        key=key,
        config={"displayModeBar": False},
    )


def legend(items):
    st.markdown(
        '<div class="wt-legend">'
        + "".join(
            '<span><i style="background:'
            + colour
            + '"></i>'
            + escape(name)
            + "</span>"
            for name, colour in items
        )
        + "</div>",
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner=False)
def load_geojson(path, stamp):
    return json.loads(
        Path(path).read_text(encoding="utf-8")
    )


def coordinate_pairs(value):
    if isinstance(value, (list, tuple)):
        if (
            len(value) >= 2
            and isinstance(value[0], (int, float))
            and isinstance(value[1], (int, float))
        ):
            yield value[:2]
        else:
            for child in value:
                yield from coordinate_pairs(child)


def choose_boundary_key(features, identities):
    keys = {
        key
        for feature in features
        for key, value in feature.get(
            "properties", {}
        ).items()
        if (
            not isinstance(value, (list, dict))
            and re.search(
                r"(id|code|identifier)$",
                key,
                re.I,
            )
        )
    }

    scores = {
        key: len(
            {
                normal_id(
                    feature.get(
                        "properties", {}
                    ).get(key)
                )
                for feature in features
            }
            & identities
        )
        for key in keys
    }

    best = (
        max(sorted(scores), key=scores.get)
        if scores
        else None
    )

    if best is not None and scores[best] > 0:
        return best

    return None


def project_bounds(data):
    if not {"latitude", "longitude"}.issubset(
        data.columns
    ):
        return None

    lat = pd.to_numeric(
        data.latitude, errors="coerce"
    )

    lon = pd.to_numeric(
        data.longitude, errors="coerce"
    )

    good = (
        np.isfinite(lat)
        & np.isfinite(lon)
        & lat.between(-90, 90)
        & lon.between(-180, 180)
    )

    if not good.any():
        return None

    return [
        [
            float(lat[good].min()),
            float(lon[good].min()),
        ],
        [
            float(lat[good].max()),
            float(lon[good].max()),
        ],
    ]


def boundary_map(
    data,
    summary,
    level,
    metric,
    street=True,
    show_points=False,
    key_override=None,
    document=None,
):
    import folium
    from branca.colormap import LinearColormap
    from folium.plugins import MarkerCluster

    identifier, _, filename = LEVELS[level]
    path = LAYERS / filename

    if document is None:
        if not path.is_file():
            return (
                None,
                "Prepared boundary layer not found: "
                + str(path),
                0,
            )

        document = load_geojson(
            str(path),
            path.stat().st_mtime_ns,
        )

    features = [
        feature
        for feature in document.get("features", [])
        if (
            feature.get("geometry") or {}
        ).get("type") in {
            "Polygon", "MultiPolygon"
        }
    ]

    identities = set(
        summary["Catchment ID"]
    )

    join_key = (
        key_override
        or choose_boundary_key(
            features, identities
        )
    )

    if not join_key:
        return (
            None,
            "The prepared boundary IDs do not match the project "
            "catchment IDs. The delivery graphs remain available.",
            0,
        )

    lookup = summary.set_index(
        "Catchment ID"
    ).to_dict("index")

    field = METRICS[metric]

    selected = [
        feature
        for feature in features
        if normal_id(
            feature.get(
                "properties", {}
            ).get(join_key)
        ) in identities
    ]

    pairs = [
        pair
        for feature in selected
        for pair in coordinate_pairs(
            feature["geometry"].get(
                "coordinates", []
            )
        )
    ]

    if not pairs:
        return (
            None,
            "No selected catchment IDs match this boundary layer.",
            0,
        )

    coords = np.asarray(
        pairs, dtype=float
    )

    if (
        not np.isfinite(coords).all()
        or np.any(np.abs(coords[:, 0]) > 180)
        or np.any(np.abs(coords[:, 1]) > 90)
    ):
        return (
            None,
            "The display layer must use longitude/latitude "
            "coordinates (EPSG:4326). This page does not "
            "reinterpret projected coordinates as degrees.",
            0,
        )

    west, south = coords.min(axis=0)
    east, north = coords.max(axis=0)

    # Open around the selected projects, not the full
    # extent of catchments that may extend beyond Cornwall.
    view_bounds = project_bounds(data)

    if view_bounds is not None:
        (south, west), (north, east) = view_bounds

    display = []

    for feature in features:
        xy = np.asarray(
            list(coordinate_pairs(
                feature["geometry"].get(
                    "coordinates", []
                )
            )),
            dtype=float,
        )

        if (
            xy.size
            and xy[:, 0].max() >= west
            and xy[:, 0].min() <= east
            and xy[:, 1].max() >= south
            and xy[:, 1].min() <= north
        ):
            display.append(feature)

    values = pd.to_numeric(
        summary[field],
        errors="coerce",
    ).dropna()

    maximum = (
        max(float(values.max()), 1.)
        if len(values)
        else 1.
    )

    ramp = LinearColormap(
        [
            "#d9eeee",
            "#acd4d3",
            "#72b2b3",
            "#3f9294",
            "#176b77",
        ],
        vmin=0,
        vmax=maximum,
    )

    output = []
    joined = set()

    for feature in display:
        identity = normal_id(
            feature.get(
                "properties", {}
            ).get(join_key)
        )

        row = lookup.get(identity)

        count = (
            int(row["_projects"])
            if row
            else 0
        )

        value = (
            row[field]
            if row
            else 0.
        )

        label = (
            row["Catchment"]
            if row
            else identity
            or "Boundary outside selected records"
        )

        if count == 0:
            fill = "#e7e5d9"
        elif pd.isna(value):
            fill = "#d4a285"
        else:
            fill = ramp(float(value))

        if row:
            joined.add(identity)

        known = (
            count
            if field == "_projects"
            else int(row[field + "_known"])
            if row
            else 0
        )

        display_value = (
            "Not recorded"
            if pd.isna(value)
            else f"{value:,.0f}"
            if field in {"_projects", "_trees"}
            else f"{value:,.2f}"
        )

        output.append({
            "type": "Feature",
            "geometry": feature["geometry"],
            "properties": {
                "Catchment": label,
                "ID": identity,
                "Projects": count,
                metric: display_value,
                "Measurement coverage": (
                    f"{known:,} / {count:,}"
                ),
                "_fill": fill,
            },
        })

    m = folium.Map(
        location=[
            (south + north) / 2,
            (west + east) / 2,
        ],
        tiles=(
            "OpenStreetMap"
            if street
            else None
        ),
        zoom_start=9,
        zoom_control="topright",
        control_scale=True,
        prefer_canvas=True,
    )

    tooltip_fields = (
        [
            "Catchment",
            "ID",
            "Projects",
            metric,
            "Measurement coverage",
        ]
        if metric != "Projects"
        else [
            "Catchment",
            "ID",
            "Projects",
            "Measurement coverage",
        ]
    )

    folium.GeoJson(
        {
            "type": "FeatureCollection",
            "features": output,
        },
        name=level + " catchments",
        style_function=lambda feature: dict(
            fillColor=feature["properties"]["_fill"],
            fillOpacity=.42,
            color="#246b72",
            weight=1.4,
        ),
        highlight_function=lambda feature: dict(
            weight=3,
            color="#153d32",
            fillOpacity=.68,
        ),
        tooltip=folium.GeoJsonTooltip(
            fields=tooltip_fields,
            sticky=False,
        ),
    ).add_to(m)

    if show_points and {
        "latitude", "longitude"
    }.issubset(data.columns):
        lat = pd.to_numeric(
            data.latitude, errors="coerce"
        )

        lon = pd.to_numeric(
            data.longitude, errors="coerce"
        )

        good = (
            np.isfinite(lat)
            & np.isfinite(lon)
            & lat.between(-90, 90)
            & lon.between(-180, 180)
        )

        cluster = MarkerCluster(
            name="Project locations",
            options={
                "showCoverageOnHover": False,
                "spiderfyOnMaxZoom": True,
            },
        ).add_to(m)

        for index, row in data.loc[good].iterrows():
            folium.CircleMarker(
                [
                    float(lat.loc[index]),
                    float(lon.loc[index]),
                ],
                radius=5,
                color="white",
                weight=1.4,
                fill=True,
                fill_color=FOREST,
                fill_opacity=.95,
                tooltip=escape(
                    row.planting_number
                ),
                popup=(
                    escape(row.planting_number)
                    + "<br>"
                    + escape(str(row[identifier]))
                ),
            ).add_to(cluster)

    m.fit_bounds(
        [
            [south, west],
            [north, east],
        ],
        padding=(24, 24),
        max_zoom=11,
    )

    m.get_root().header.add_child(
        folium.Element(
            "<style>"
            ".leaflet-container{"
            "background:#f0efe7;"
            "font-family:Arial,Helvetica,sans-serif;}"
            "</style>"
        )
    )

    message = (
        f"Joined {len(joined):,} of "
        f"{len(summary):,} selected catchment IDs "
        f"using boundary property {join_key}."
    )

    return m, message, len(joined)


def amount(value, unit=""):
    if pd.isna(value):
        return "Not recorded"

    if unit:
        return f"{value:,.1f}{unit}"

    return f"{value:,.0f}"


def ecology_field(data):
    candidates = [
        "ecological_class",
        "ecological_status_2022",
        "waterbody_ecological_status_2022",
        "waterbody_ecological_class",
        "ecological_status",
        "waterbody_ecological_status",
    ]

    return next(
        (
            column
            for column in candidates
            if column in data
        ),
        None,
    )


def ecology_values(data):
    field = ecology_field(data)

    if field is None:
        return pd.Series(
            "", index=data.index, dtype=object
        )

    def clean(value):
        if pd.isna(value):
            return ""

        value = (
            str(value)
            .strip()
            .replace("_", " ")
        )

        if value.casefold() in {
            "", "nan", "none", "<na>",
            "not recorded", "unknown",
        }:
            return ""

        return value[:1].upper() + value[1:]

    return data[field].map(clean)


def ecology_palette(name):
    return {
        "High": BLUE,
        "Good": FOREST,
        "Moderate": GOLD,
        "Poor": CLAY,
        "Bad": PURPLE,
        "Not classified": TEAL,
    }.get(name, TEAL)


def ordered_ecology(values):
    counts = values.loc[
        values.ne("")
    ].value_counts()

    order = [
        name
        for name in [
            "High",
            "Good",
            "Moderate",
            "Poor",
            "Bad",
            "Not classified",
        ]
        if name in counts
    ]

    order += sorted(
        set(counts.index) - set(order)
    )

    return counts.reindex(order)


def clean_export(data):
    export = data.drop(
        columns=["_types"],
        errors="ignore",
    ).copy()

    for column in export:
        export[column] = export[column].map(
            lambda value: (
                " | ".join(map(str, value))
                if isinstance(
                    value,
                    (list, tuple, set, np.ndarray),
                )
                else value
            )
        )

    return export.rename(columns={
        "planting_number": "Project reference",
        "management_id": "Management catchment ID",
        "management_name": "Management catchment",
        "operational_id": "Operational catchment ID",
        "operational_name": "Operational catchment",
        "river_waterbody_id": "River waterbody ID",
        "river_waterbody_name": "River waterbody",
        "_trees": "Recorded trees",
        "_area": "Gross project area (ha)",
        "_hedge_km": "Recorded hedgerow (km)",
        "_year": "Planting year",
        "_coverage": "Waterbody information availability",
    })


def guide():
    cards = [
        (
            "UPLANDS",
            "01",
            "Start with the land",
            "Rainfall reaches hills, fields and settlements. "
            "The slope, soil and land cover influence whether "
            "water soaks into the ground or moves over its surface.",
            "Trees and hedgerows are part of this landscape "
            "context; this page does not model runoff.",
        ),
        (
            "RIVERS",
            "02",
            "Follow the connected waters",
            "Small streams join larger rivers, connecting land "
            "upstream with places downstream. Catchments let us "
            "group recorded planting by the waters towards "
            "which the land drains.",
            "Switch between management, operational and river "
            "waterbody catchments to change the scale.",
        ),
        (
            "COAST",
            "03",
            "Read the downstream context",
            "Rivers continue towards estuaries and the sea. "
            "Waterbody classifications add environmental "
            "context where a matching source record is available.",
            "Use the maps and comparisons below to explore "
            "locations; they do not demonstrate a planting "
            "effect on water quality.",
        ),
    ]

    st.markdown(
        '<section class="wt-guide">'
        '<div class="pg-kicker">FROM HILLS TO COAST</div>'
        "<h2>How water connects the landscape</h2>"
        '<div class="wt-guide-line"></div>'
        '<div class="wt-guide-grid">'
        + "".join(
            '<article class="wt-guide-card">'
            '<div class="wt-step">'
            + label
            + '</div><div class="wt-step-number">'
            + number
            + "</div><h3>"
            + title
            + '</h3><div class="wt-copy">'
            + text
            + '</div><div class="wt-copy">'
            + detail
            + "</div></article>"
            for label, number, title, text, detail in cards
        )
        + "</div></section>",
        unsafe_allow_html=True,
    )


def availability(data):
    matched = int(
        data["_coverage"].eq(MATCHED).sum()
    )

    percent = (
        100 * matched / len(data)
        if len(data)
        else 0
    )

    st.markdown(
        '<div class="wt-availability"><strong>'
        + f"{percent:.1f}% have linked 2022 waterbody information"
        + "</strong>"
        '<div class="wt-availability-bar" role="img" '
        'aria-label="'
        + f"{percent:.1f} percent of selected project locations "
        "have linked 2022 waterbody information"
        + '"><span style="width:'
        + f"{percent:.4f}"
        + '%"></span></div><div class="wt-copy">'
        + f"{matched:,} of {len(data):,} selected project "
        "locations link to a 2022 classification record. "
        + f"The remaining {len(data) - matched:,} do not have "
        "a confirmed link. This describes information "
        "availability, not whether a river is healthy."
        + "</div></div>",
        unsafe_allow_html=True,
    )

    gaps = [
        (
            NO_ROW,
            "are assigned to river waterbodies with "
            "no 2022 classification record",
        ),
        (
            NO_ASSIGNMENT,
            "have no river waterbody assignment",
        ),
        (
            UNKNOWN,
            "have incomplete information about the source link",
        ),
    ]

    details = [
        f"{int(data['_coverage'].eq(status).sum()):,} "
        + description
        for status, description in gaps
        if data["_coverage"].eq(status).any()
    ]

    if details:
        copy(
            "Of the locations without a confirmed link: "
            + "; ".join(details)
            + "."
        )


def chart_names(identities, names):
    identities = list(identities)

    values = [
        str(names.get(identity, identity) or identity)
        for identity in identities
    ]

    counts = pd.Series(
        values, dtype=object
    ).value_counts()

    return [
        name + " [" + str(identity) + "]"
        if counts[name] > 1
        else name
        for identity, name in zip(
            identities, values
        )
    ]


def ecological_charts(data, level):
    linked = data.loc[
        data["_coverage"].eq(MATCHED)
    ].copy()

    linked["_ecology"] = ecology_values(linked)

    counts = ordered_ecology(
        linked["_ecology"]
    )

    if counts.empty:
        st.info(
            "Ecological condition is not recorded for the linked "
            "locations in this selection. The information-availability "
            "summary above still applies."
        )
        return

    a, b = st.columns(
        2, gap="large"
    )

    with a:
        st.markdown(
            "<h3>Ecological condition at project locations</h3>",
            unsafe_allow_html=True,
        )

        fig = go.Figure(
            go.Bar(
                x=counts.tolist(),
                y=counts.index.tolist(),
                orientation="h",
                marker_color=[
                    ecology_palette(name)
                    for name in counts.index
                ],
                text=counts.tolist(),
                textposition="outside",
                cliponaxis=False,
                hovertemplate=(
                    "%{y}<br>%{x:,} linked project locations"
                    "<extra></extra>"
                ),
            )
        )

        finish(
            fig,
            "Project locations",
            None,
            360,
        )

        fig.update_yaxes(
            autorange="reversed",
            showgrid=False,
        )

        fig.update_xaxes(
            range=[
                0,
                max(counts.max(), 1) * 1.18,
            ]
        )

        draw(fig, "wt_ecology")

        copy(
            f"{int(counts.sum()):,} of {len(linked):,} linked "
            "project locations have an ecological category. "
            "Several projects may share the same waterbody, "
            "so these are project-location counts, not "
            "independent river assessments."
        )

    with b:
        st.markdown(
            "<h3>Compare ecological context by catchment</h3>",
            unsafe_allow_html=True,
        )

        identifier, name, _ = LEVELS[level]

        work = linked.loc[
            linked["_ecology"].ne("")
            & linked[identifier].ne("")
        ].copy()

        totals = (
            work.groupby(identifier)
            .size()
            .nlargest(8)
        )

        if len(totals):
            names = (
                work.groupby(identifier)[name]
                .first()
                .to_dict()
            )

            fig = go.Figure()

            for condition in counts.index:
                n = (
                    work.loc[
                        work["_ecology"].eq(condition)
                    ]
                    .groupby(identifier)
                    .size()
                    .reindex(
                        totals.index,
                        fill_value=0,
                    )
                )

                fig.add_bar(
                    x=(100 * n / totals).tolist(),
                    y=chart_names(
                        totals.index,
                        names,
                    ),
                    orientation="h",
                    name=condition,
                    marker_color=ecology_palette(condition),
                    customdata=np.column_stack([
                        n.to_numpy(),
                        totals.to_numpy(),
                    ]),
                    hovertemplate=(
                        escape(condition)
                        + "<br>%{y}<br>"
                        "%{customdata[0]:,.0f} of "
                        "%{customdata[1]:,.0f} locations "
                        "(%{x:.1f}%)"
                        "<extra></extra>"
                    ),
                )

            finish(
                fig,
                "Locations with an ecological category (%)",
                None,
                max(
                    360,
                    45 * len(totals) + 90,
                ),
            )

            fig.update_layout(
                barmode="stack"
            )

            fig.update_xaxes(
                range=[0, 100],
                ticksuffix="%",
            )

            fig.update_yaxes(
                autorange="reversed",
                showgrid=False,
            )

            draw(
                fig,
                "wt_ecology_catchment",
            )

            legend([
                (
                    condition,
                    ecology_palette(condition),
                )
                for condition in counts.index
            ])

            copy(
                "Up to eight catchments with the most linked "
                "locations carrying an ecological category are "
                "shown. Each bar has its own denominator. "
                "Locations without an assignment or category "
                "are excluded from this comparison."
            )

        else:
            copy(
                "Catchment assignments and ecological categories "
                "are both needed for this comparison."
            )

    copy(
        "Ecological categories describe the source waterbody "
        "assessment. They are separate from chemical status. "
        "This comparison does not show that planting caused "
        "the observed condition."
    )


def delivery_charts(shown, summary, metric):
    field = METRICS[metric]

    valid = summary.loc[
        summary[field].notna()
    ].sort_values(
        field, ascending=False
    )

    a, b = st.columns(
        2, gap="large"
    )

    with a:
        st.markdown(
            "<h3>Where the largest totals are recorded</h3>",
            unsafe_allow_html=True,
        )

        top = valid.head(12).sort_values(field)

        if len(top):
            fig = go.Figure(
                go.Bar(
                    x=top[field].tolist(),
                    y=chart_names(
                        top["Catchment ID"],
                        top.set_index(
                            "Catchment ID"
                        ).Catchment.to_dict(),
                    ),
                    orientation="h",
                    marker_color=TEAL,
                    customdata=top[
                        "Catchment ID"
                    ].tolist(),
                    hovertemplate=(
                        "%{y}<br>Catchment %{customdata}<br>"
                        "%{x:,.2f}<extra></extra>"
                    ),
                )
            )

            finish(
                fig,
                metric,
                None,
                max(
                    340,
                    34 * len(top) + 90,
                ),
            )

            fig.update_yaxes(
                showgrid=False
            )

            draw(fig, "wt_rank")

        else:
            copy(
                "No recorded measurements are "
                "available for this comparison."
            )

    with b:
        st.markdown(
            "<h3>How the total is shared between catchments</h3>",
            unsafe_allow_html=True,
        )

        total = valid[field].sum(
            min_count=1
        )

        if (
            len(valid)
            and pd.notna(total)
            and total > 0
        ):
            x = np.r_[
                0,
                np.arange(
                    1, len(valid) + 1
                ) / len(valid) * 100,
            ]

            y = np.r_[
                0,
                valid[field]
                .cumsum()
                .to_numpy()
                / total
                * 100,
            ]

            fig = go.Figure(
                go.Scatter(
                    x=x.tolist(),
                    y=y.tolist(),
                    mode="lines",
                    line=dict(
                        color=PURPLE,
                        width=3,
                    ),
                    fill="tozeroy",
                    fillcolor="rgba(135,101,163,.12)",
                    hovertemplate=(
                        "%{x:.1f}% of catchments<br>"
                        "%{y:.1f}% of recorded total"
                        "<extra></extra>"
                    ),
                )
            )

            fig.add_scatter(
                x=[0, 100],
                y=[0, 100],
                mode="lines",
                line=dict(
                    color="#a8b8a6",
                    dash="dot",
                ),
                hoverinfo="skip",
            )

            finish(
                fig,
                "Catchments ranked largest first (%)",
                "Recorded total (%)",
            )

            fig.update_xaxes(
                range=[0, 100],
                ticksuffix="%",
            )

            fig.update_yaxes(
                range=[0, 100],
                ticksuffix="%",
            )

            draw(fig, "wt_concentration")

            copy(
                f"{len(valid):,} catchments have a recorded total. "
                "A steeper curve means that fewer catchments "
                "account for more of the selected total. "
                "The dotted diagonal represents equal totals "
                "per catchment, not a target."
            )

        else:
            copy(
                "A positive recorded total is needed "
                "to show how it is distributed."
            )

    report = summary.rename(columns={
        "_projects": "Projects",
        "_trees": "Recorded trees",
        "_trees_known": "Projects with tree measurements",
        "_area": "Gross project area (ha)",
        "_area_known": "Projects with area measurements",
        "_hedge_km": "Recorded hedgerow (km)",
        "_hedge_km_known": (
            "Projects with hedgerow measurements"
        ),
    })

    st.download_button(
        "Download catchment comparisons",
        report.to_csv(index=False),
        "water_catchment_comparisons.csv",
        "text/csv",
        key="wt_summary_csv",
    )


def year_chart(shown, summary, level):
    dated = shown.loc[
        shown["_year"].notna()
    ].copy()

    if dated.empty:
        copy(
            "No selected projects have "
            "a recorded planting year."
        )
        return

    identifier = LEVELS[level][0]

    largest = summary.nlargest(
        5, "_projects"
    )["Catchment ID"].tolist()

    names = summary.set_index(
        "Catchment ID"
    ).Catchment.to_dict()

    dated["_group"] = dated[identifier].map(
        lambda identity: (
            str(names.get(identity, identity))
            + " ["
            + identity
            + "]"
        )
        if identity in largest
        else "Other assigned catchments"
        if identity
        else "No catchment assignment"
    )

    years = sorted(
        dated["_year"]
        .astype(int)
        .unique()
        .tolist()
    )

    groups = (
        dated["_group"]
        .unique()
        .tolist()
    )

    fig = go.Figure()

    for index, group in enumerate(groups):
        n = (
            dated.loc[
                dated["_group"].eq(group)
            ]
            .groupby("_year")
            .size()
            .reindex(
                years,
                fill_value=0,
            )
        )

        fig.add_bar(
            x=[
                str(year)
                for year in years
            ],
            y=n.tolist(),
            name=group,
            marker_color=PALETTE[
                index % len(PALETTE)
            ],
            hovertemplate=(
                escape(group)
                + "<br>%{x}: %{y:,} projects"
                "<extra></extra>"
            ),
        )

    finish(
        fig,
        "Planting year",
        "Projects",
        360,
    )

    fig.update_layout(
        barmode="stack"
    )

    draw(fig, "wt_year")

    legend([
        (
            group,
            PALETTE[index % len(PALETTE)],
        )
        for index, group in enumerate(groups)
    ])

    copy(
        f"{len(dated):,} selected projects have a planting year; "
        f"{len(shown) - len(dated):,} are undated and remain "
        "outside this chart. The five catchments with the most "
        "selected projects are shown separately. The latest "
        "year may be incomplete and is not annualised."
    )


def catchment_profile(shown, summary, level):
    if summary.empty:
        copy(
            "No assigned catchments are "
            "available for this selection."
        )
        return

    names = summary.set_index(
        "Catchment ID"
    ).Catchment.to_dict()

    identity = st.selectbox(
        "Choose a catchment",
        summary["Catchment ID"].tolist(),
        format_func=lambda value: (
            names.get(value, value)
            + " ["
            + value
            + "]"
        ),
        key="wt_detail_" + level,
    )

    part = shown.loc[
        shown[
            LEVELS[level][0]
        ].eq(identity)
    ].copy()

    figures([
        (
            "Recorded projects",
            amount(len(part)),
        ),
        (
            "Recorded trees",
            amount(
                part["_trees"].sum(min_count=1)
            ),
        ),
        (
            "Gross project area",
            amount(
                part["_area"].sum(min_count=1),
                " ha",
            ),
        ),
        (
            "Recorded hedgerow",
            amount(
                part["_hedge_km"].sum(min_count=1),
                " km",
            ),
        ),
    ])

    linked_count = int(
        part["_coverage"].eq(MATCHED).sum()
    )

    copy(
        "This catchment contains "
        f"{100 * len(part) / len(shown):.1f}% of the selected "
        f"mapped projects. {linked_count:,} locations have "
        "linked 2022 waterbody information. The figures "
        "above use available measurements and retain "
        "genuine zeros."
    )

    a, b = st.columns(
        2, gap="large"
    )

    with a:
        st.markdown(
            "<h3>What planting is recorded here</h3>",
            unsafe_allow_html=True,
        )

        counts = (
            part["_types"]
            .explode()
            .value_counts()
            .head(10)
            .sort_values()
        )

        fig = go.Figure(
            go.Bar(
                x=counts.tolist(),
                y=counts.index.tolist(),
                orientation="h",
                marker_color=[
                    PALETTE[
                        index % len(PALETTE)
                    ]
                    for index in range(len(counts))
                ],
                hovertemplate=(
                    "%{y}<br>%{x:,} projects listing this label"
                    "<extra></extra>"
                ),
            )
        )

        finish(
            fig,
            "Projects listing each label",
            None,
            max(
                320,
                35 * len(counts) + 90,
            ),
        )

        fig.update_yaxes(
            showgrid=False
        )

        draw(
            fig,
            "wt_profile_types",
        )

        copy(
            "A project may list more than one planting label. "
            "These counts describe labels and must "
            "not be added together."
        )

    with b:
        st.markdown(
            "<h3>How complete are its measurements</h3>",
            unsafe_allow_html=True,
        )

        for field, label in [
            ("_trees", "Tree quantities"),
            ("_area", "Project areas"),
            ("_hedge_km", "Hedgerow lengths"),
        ]:
            known = int(
                part[field].notna().sum()
            )

            percent = (
                100 * known / len(part)
            )

            st.markdown(
                '<div class="wt-profile-note"><strong>'
                + label
                + "</strong>"
                '<div class="wt-availability-bar">'
                '<span style="width:'
                + f"{percent:.4f}"
                + '%"></span></div>'
                '<div class="wt-copy">'
                + f"{known:,} of {len(part):,} projects have "
                "a recorded measurement "
                + f"({percent:.1f}%)."
                + "</div></div>",
                unsafe_allow_html=True,
            )

        copy(
            "A recorded zero is a measurement. "
            "An empty value is missing; the page "
            "does not replace it with zero."
        )

    st.download_button(
        "Download this catchment’s project records",
        clean_export(part).to_csv(index=False),
        "water_catchment_project_records.csv",
        "text/csv",
        key="wt_profile_csv",
    )


def methods():
    with st.expander(
        "How the comparisons are calculated"
    ):
        st.latex(
            r"N_c=\sum_{i\in S}\mathbf{1}(g_i=c),"
            r"\qquad T_c=\sum_{i\in O_c}q_i"
        )

        copy(
            "S is the selected set of unique mapped projects. "
            "A project contributes once to its assigned catchment "
            "at each hierarchy level. These levels are alternative "
            "groupings, so their totals must not be added together. "
            "O contains projects with valid recorded quantities. "
            "Genuine zeros remain; missing, negative and non-finite "
            "measurements are excluded. An entirely missing "
            "total remains unknown."
        )

        copy(
            "The map joins prepared catchment IDs to boundary IDs. "
            "It does not repeat the spatial assignment or match "
            "locations using similar names. Its opening view "
            "follows selected project coordinates, while catchment "
            "boundaries may continue beyond Cornwall. Boundary "
            "colours show recorded totals, not density, land "
            "availability or environmental quality."
        )

        st.latex(
            r"C=\frac{N_{\mathrm{linked\ to\ 2022}}}"
            r"{N_{\mathrm{selected}}}\times100\%"
        )

        copy(
            "The information bar uses all selected mapped project "
            "locations as its denominator. Only an explicit source "
            "match establishes a link to 2022 information. "
            "Ecological charts use linked locations with a recorded "
            "ecological category. Catchment percentage bars use "
            "that eligible set within each displayed catchment; "
            "missing categories and missing assignments "
            "are stated separately."
        )

    with st.expander(
        "What these results can and cannot tell us"
    ):
        copy(
            "These comparisons describe recorded delivery and "
            "the available environmental context. Several projects "
            "can share a waterbody, so project-location counts are "
            "not counts of independent river assessments. Ecological "
            "and chemical classifications describe different aspects "
            "of the source assessment and must not be combined "
            "into a single category."
        )

        copy(
            "The page does not measure pollution removal, flood "
            "reduction, water flow or change caused by planting. "
            "Project points are recorded locations, not verified "
            "planting boundaries. Project dates and source waterbody "
            "assessments can refer to different periods. The "
            "hills-to-coast artwork is explanatory, not a measured "
            "map or flow model."
        )

        st.markdown(
            "[Environment Agency: understanding catchments "
            "and classifications]"
            "(https://environment.data.gov.uk/"
            "catchment-planning/help/usage)"
        )


def water(all_projects, mapped):
    st.html(HOME_STYLE + STYLE)
    apply_page_typography()

    links = "".join(
        '<a class="ffc-nav'
        + (
            " ffc-active"
            if page == "Water"
            else ""
        )
        + '" href="'
        + page_link(page)
        + '" target="_self">'
        + escape(label)
        + "</a>"
        for label, page in NAVIGATION
    )

    st.markdown(
        '<aside id="ffc-sidebar">'
        '<a class="ffc-brand" href="'
        + page_link("Home")
        + '" target="_self">'
        '<span class="ffc-brand-mark"></span>'
        "<strong>FOREST FOR<br>CORNWALL</strong>"
        "<small>EXPLORER</small>"
        "</a><nav>"
        + links
        + "</nav></aside>",
        unsafe_allow_html=True,
    )

    with st.container(key="water_design"):
        st.markdown(
            '<div class="wt-crumb">'
            "Forest for Cornwall &nbsp; › &nbsp; Water"
            "</div>"
            '<section class="wt-hero"><div>'
            '<div class="pg-kicker">'
            "WATER. HEALTHY CATCHMENTS"
            "</div>"
            "<h1>Follow the<br>catchments</h1>"
            '<div class="wt-copy">'
            "Explore where planting is recorded, follow its "
            "catchment context and read the available information "
            "about the associated river waterbodies."
            "</div></div>"
            + picture("hero", "wt-hero-art")
            + "</section>",
            unsafe_allow_html=True,
        )

        try:
            data = prepare(mapped)
        except ValueError as error:
            st.error(str(error))
            return

        if data.empty:
            st.info(
                "No mapped project records "
                "are available for Water."
            )
            return

        overview = st.container()

        with st.expander(
            "Choose the records to compare"
        ):
            years = sorted(
                data["_year"]
                .dropna()
                .astype(int)
                .unique()
                .tolist()
            )

            chosen_years = (
                st.multiselect(
                    "Planting years",
                    years,
                    default=years,
                    key="wt_years",
                )
                if years
                else []
            )

            undated = st.checkbox(
                "Include undated projects",
                True,
                key="wt_undated",
            )

            chosen_types = st.multiselect(
                "Planting types",
                sorted({
                    label
                    for values in data["_types"]
                    for label in values
                }),
                key="wt_types",
            )

            copy(
                "Leave planting types empty to include every "
                "label. Filters update the map, summary figures "
                "and comparisons throughout this page."
            )

        shown = data.loc[
            data["_year"].isin(chosen_years)
            | (
                data["_year"].isna()
                & undated
            )
        ].copy()

        if chosen_types:
            shown = shown.loc[
                shown["_types"].map(
                    lambda values: bool(
                        set(values)
                        & set(chosen_types)
                    )
                )
            ]

        if shown.empty:
            st.info(
                "No projects match these filters."
            )
            return

        matched = int(
            shown["_coverage"].eq(MATCHED).sum()
        )

        with overview:
            figures([
                (
                    "Selected mapped projects",
                    f"{len(shown):,}",
                ),
                (
                    "Assigned to a river waterbody",
                    f"{shown.river_waterbody_id.ne('').sum():,}",
                ),
                (
                    "With linked 2022 information",
                    f"{matched:,}",
                ),
                (
                    "Without a confirmed 2022 link",
                    f"{len(shown) - matched:,}",
                ),
            ])

            copy(
                f"{len(shown):,} of {len(data):,} available mapped "
                "projects are selected. Delivery reporting includes "
                f"{len(all_projects):,} records in total. A missing "
                "waterbody record is a gap in information, "
                "not a water-quality rating."
            )

        guide()

        with st.container(key="wt_section_01"):
            heading(
                "01",
                "Explore the catchments",
                "Choose the geographic scale and the quantity "
                "to compare. The street map is shown automatically. "
                "Hover over a catchment to read its recorded total.",
            )

            level = st.radio(
                "Catchment level",
                list(LEVELS),
                horizontal=True,
                key="wt_level",
            )

            metric = st.radio(
                "Compare recorded",
                list(METRICS),
                horizontal=True,
                key="wt_metric",
            )

            summary = aggregate(
                shown, level
            )

            a, b = st.columns(
                [1.3, 1],
                gap="large",
            )

            with a:
                st.markdown(
                    "<h3>One landscape, different catchment scales</h3>",
                    unsafe_allow_html=True,
                )

                copy(
                    "Management catchments give a broad overview. "
                    "Operational catchments show smaller groupings "
                    "within that hierarchy. River waterbody catchments "
                    "connect project locations to individual source "
                    "waterbody records. Changing scale changes "
                    "the grouping, not the underlying projects."
                )

                copy(
                    "Use the map to locate a catchment, then "
                    "use the profile further down to compare "
                    "its planting mix, quantities and "
                    "measurement completeness."
                )

            with b:
                st.markdown(
                    picture(
                        "journey",
                        "wt-journey",
                    ),
                    unsafe_allow_html=True,
                )

            show_points = st.checkbox(
                "Show project locations",
                False,
                key="wt_points",
            )

            if len(summary):
                m, message, joined = boundary_map(
                    shown,
                    summary,
                    level,
                    metric,
                    street=True,
                    show_points=show_points,
                )

                if m is not None:
                    from streamlit_folium import st_folium

                    signature = (
                        shown[
                            [
                                "planting_number",
                                "_trees",
                                "_area",
                                "_hedge_km",
                            ]
                        ].to_csv(index=False)
                        + str((
                            level,
                            metric,
                            show_points,
                        ))
                    )

                    token = hashlib.sha256(
                        signature.encode()
                    ).hexdigest()[:12]

                    st_folium(
                        m,
                        height=530,
                        use_container_width=True,
                        returned_objects=[],
                        key="wt_map_" + token,
                    )

                    legend([
                        (
                            "Lower recorded total",
                            "#d9eeee",
                        ),
                        (
                            "Higher recorded total",
                            "#176b77",
                        ),
                        (
                            "No selected projects",
                            "#e7e5d9",
                        ),
                        (
                            "Quantity not recorded",
                            "#d4a285",
                        ),
                    ])

                    copy(
                        f"{joined:,} of {len(summary):,} selected "
                        "catchments are linked to display boundaries. "
                        "Hover to see quantities and how many projects "
                        "have measurements. Catchments can extend "
                        "beyond the county boundary."
                    )

                else:
                    st.info(message)

            else:
                st.info(
                    "No selected projects have a "
                    "catchment assignment at this scale."
                )

            missing_assignment = int(
                shown[
                    LEVELS[level][0]
                ].eq("").sum()
            )

            copy(
                f"{missing_assignment:,} selected projects have "
                "no assignment at this scale and remain outside "
                "catchment totals. Boundary colours show totals, "
                "not planting density or water quality."
            )

        with st.container(key="wt_section_02"):
            heading(
                "02",
                "Compare recorded delivery",
                "See where the selected quantities are recorded "
                "and whether the total is concentrated in a small "
                "number of catchments. Gross project area is "
                "not a verified planting footprint.",
            )

            delivery_charts(
                shown,
                summary,
                metric,
            )

        with st.container(key="wt_section_03"):
            heading(
                "03",
                "What do we know about the waterbodies",
                "First check how much information is available. "
                "Then compare ecological condition among the "
                "project locations that can be linked to "
                "the source assessment.",
            )

            availability(shown)
            ecological_charts(shown, level)

        with st.container(key="wt_section_04"):
            heading(
                "04",
                "When was planting recorded",
                "Compare planting years across the selected "
                "catchments. Undated projects remain in "
                "page totals when selected.",
            )

            year_chart(
                shown,
                summary,
                level,
            )

        with st.container(key="wt_section_05"):
            heading(
                "05",
                "A closer look at one catchment",
                "Explore its recorded quantities, planting "
                "mix and measurement completeness.",
            )

            catchment_profile(
                shown,
                summary,
                level,
            )

        with st.container(key="wt_section_06"):
            heading(
                "06",
                "How to read the evidence",
                "Keep the definitions, missing information "
                "and limits beside the comparisons.",
            )

            methods()

            st.download_button(
                "Download selected Water records",
                clean_export(shown).to_csv(
                    index=False
                ),
                "water_selected_projects.csv",
                "text/csv",
                key="wt_all_csv",
            )

        buttons = "".join(
            '<a href="'
            + page_link(page)
            + '" target="_self">'
            + label
            + "</a>"
            for label, page in [
                ("Landscape", "Landscape"),
                ("Nature Recovery", "Nature Recovery"),
                ("People & Access", "People & Access"),
            ]
        )

        st.markdown(
            '<section class="wt-footer">'
            + picture("footer")
            + "<div>"
            "<h2>Follow the wider connections</h2>"
            '<div class="wt-copy">'
            "Explore the habitats and communities "
            "around recorded planting."
            "</div>"
            '<div class="wt-links">'
            + buttons
            + "</div></div></section>",
            unsafe_allow_html=True,
        )

        missing = [
            name
            for name in IMAGES.values()
            if not (
                APP / "assets/images" / name
            ).is_file()
        ]

        if missing:
            st.caption(
                "Add these images to app/assets/images: "
                + ", ".join(missing)
            )