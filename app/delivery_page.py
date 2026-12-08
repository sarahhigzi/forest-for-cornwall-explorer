# This file builds the Delivery page. It shows how recorded planting
# is distributed across Cornwall and makes it easier to compare
# what has been delivered in different areas.

from pathlib import Path
from html import escape

import csv
import hashlib
import json
import math
import textwrap

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from home_page import (
    HOME_STYLE,
    NAVIGATION,
    page_link,
    image_tag,
)
from shared_typography import apply_page_typography


pd.options.mode.string_storage = "python"
pd.options.future.infer_string = False

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "delivery_distribution"

ID = "Planting Number"

MEASURES = {
    "Trees": (
        "Number of Trees",
        1,
        "Recorded trees",
    ),
    "Area": (
        "Gross Area (Ha)",
        1,
        "Gross project area (ha)",
    ),
    "Hedgerow": (
        "Hedgerow Planted (m)",
        0.001,
        "Recorded hedgerow (km)",
    ),
    "Projects": (
        None,
        1,
        "Projects",
    ),
}

RANK_COLOURS35 = [
    "#24664f",
    "#527fa5",
    "#8765a3",
    "#b48732",
    "#b26e52",
    "#3f9294",
    "#91b269",
]

PALETTE = RANK_COLOURS35

TYPE_COLOURS35 = {
    "Woodland": "#24664f",
    "Hedgerow": "#b48732",
    "Orchard": "#527fa5",
    "Agroforestry": "#8765a3",
    "Shelterbelt": "#91b269",
    "Copse/Field Corner": "#657fab",
    "Multiple planting types": "#b66d93",
    "Other": "#b26e52",
    "Not recorded": "#3f9294",
}


STYLE = """
<style>
html body [data-testid="stAppViewContainer"] {
    background: #f7f6f0;
}

html body [data-testid="stMainBlockContainer"] {
    max-width: 1600px !important;
    padding:
        28px
        32px
        44px
        calc(var(--ffc-rail, 210px) + 32px) !important;
}

.st-key-delivery_design {
    color: #153d32;
    font-family: Arial, Helvetica, sans-serif;
}

.st-key-delivery_design p,
.st-key-delivery_design label,
.st-key-delivery_design
[data-testid="stCaptionContainer"] p,
.st-key-delivery_design .dl-copy {
    font: 14px/1.65 Arial, Helvetica, sans-serif !important;
    color: #687363 !important;
}

.st-key-delivery_design .dl-copy {
    margin: 0 0 12px;
    width: 100%;
    max-width: none;
}

.st-key-delivery_design
[data-testid="stVerticalBlock"] {
    gap: 16px;
}

.st-key-delivery_design
[data-testid="stPlotlyChart"] {
    background: transparent !important;
    border: 0 !important;
    padding: 0 !important;
}

.dl-crumb {
    font: 13px Arial, sans-serif;
    color: #687363;
    border-bottom: 1px solid #dce0d3;
    padding-bottom: 16px;
}

.dl-hero {
    position: relative;
    isolation: isolate;
    min-height: 360px;
    display: flex;
    align-items: center;
    margin: 12px 0 22px;
    overflow: hidden;
}

.dl-hero .dl-art {
    position: absolute;
    inset: 0 0 0 auto;
    width: 77%;
    height: 100%;
    object-fit: cover;
    object-position: 65% center;
    z-index: -2;
    border-radius: 0;
    mask-image: none;
    -webkit-mask-image: none;
}

.dl-hero::after {
    content: "";
    position: absolute;
    inset: 0;
    z-index: -1;
    pointer-events: none;
    background:
        linear-gradient(
            90deg,
            #f7f6f0 0%,
            #f7f6f0 28%,
            rgba(247, 246, 240, .93) 38%,
            rgba(247, 246, 240, 0) 72%
        ),
        linear-gradient(
            0deg,
            #f7f6f0,
            transparent 24%
        );
}

.dl-intro {
    position: relative;
    z-index: 1;
    width: 62%;
    padding: 24px 0;
    box-sizing: border-box;
}

.st-key-delivery_design
.dl-hero .dl-intro p {
    max-width: 390px;
    margin: 0 !important;
    font: 400 17px/1.65 Arial, Helvetica, sans-serif !important;
    color: #60695c !important;
}

.st-key-delivery_design
[class*="st-key-dl_section_"] {
    background: #f0efe7;
    border: 1px solid #e2e5d9;
    border-radius: 24px;
    padding: 26px;
    margin: 12px 0 20px;
}

.dl-number {
    font: 700 11px Arial, sans-serif;
    color: #387f78;
    letter-spacing: .15em;
    margin: 0 0 12px;
}

html body
[data-testid="stAppViewContainer"]
[data-testid="stMain"]
[data-testid="stMainBlockContainer"]
.st-key-delivery_design :is(h1, h2, h3) {
    display: block !important;
    text-align: left !important;
}

html body
[data-testid="stAppViewContainer"]
[data-testid="stMain"]
[data-testid="stMainBlockContainer"]
.st-key-delivery_design :is(h1, h2, h3)::after {
    position: static !important;
    display: inline !important;
    margin-left: 0 !important;
}

.dl-rank {
    display: flex;
    gap: 10px;
    padding: 12px 0;
    border-bottom: 1px solid #dce1d3;
    align-items: center;
}

.dl-rank b {
    display: block;
    flex: 0 0 28px;
    height: 28px;
    border-radius: 50%;
    text-align: center;
    font: 700 14px/28px Arial;
}

.dl-rank span {
    flex: 1;
    min-width: 0;
    font: 14px/1.5 Arial, sans-serif;
    color: #153d32;
}

.dl-rank small {
    display: block;
    color: #687363;
    font: 12px/1.5 Arial, sans-serif;
}

.dl-rank span:last-child {
    flex: 0 0 auto;
    font-weight: 700;
    text-align: right;
}

.dl-totals35 {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 20px;
    margin: 8px 0 30px;
}

.dl-total35 {
    border-right: 1px solid #dce0d3;
    padding: 0 18px 0 4px;
}

.dl-total35:last-child {
    border: 0;
}

.dl-total35 strong {
    display: block;
    font: 700 clamp(24px, 2.5vw, 36px)/1.2
        Arial, Helvetica, sans-serif;
    letter-spacing: -.04em;
    color: #153d32;
}

.dl-total35 span {
    display: block;
    font: 14px/1.65 Arial, Helvetica, sans-serif;
    color: #687363;
    margin-top: 7px;
}

.dl-highlight {
    border-left: 3px solid #aabd64;
    padding: 12px 16px;
    background: #f7f6f0;
    border-radius: 0 12px 12px 0;
    margin: 8px 0 18px;
}

.dl-highlight .dl-copy {
    margin: 0 !important;
}

.dl-method-divider {
    border-top: 1px solid #d7ddcf;
    margin: 16px 0 20px;
}

.st-key-delivery_design
[data-baseweb="select"] > div,
.st-key-delivery_design
[data-testid="stExpander"] {
    background: #f7f6f0 !important;
    border-color: #dce1d3 !important;
    border-radius: 14px !important;
}

.st-key-delivery_design .sankey-node text {
    text-shadow: none !important;
    fill: #153d32 !important;
    font-family: Arial, sans-serif !important;
}

.st-key-delivery_design iframe {
    border-radius: 16px;
}

.st-key-delivery_design
.st-key-dl_section_07 .dl-copy {
    max-width: none !important;
    width: 100% !important;
    box-sizing: border-box;
}

.st-key-delivery_design
[data-testid="stLatex"] {
    overflow-x: auto;
    text-align: center;
}

.dl-footer {
    position: relative;
    min-height: 250px;
    border-radius: 18px;
    overflow: hidden;
    margin: 20px 0;
    display: flex;
    align-items: center;
}

.dl-footer img {
    position: absolute;
    width: 100%;
    height: 100%;
    object-fit: cover;
}

.dl-footer::after {
    content: "";
    position: absolute;
    inset: 0;
    background: linear-gradient(
        90deg,
        rgba(8, 36, 28, .85),
        rgba(8, 36, 28, .05)
    );
}

.dl-footer-copy {
    position: relative;
    z-index: 1;
    padding: 28px;
    max-width: 500px;
}

html body
[data-testid="stAppViewContainer"]
[data-testid="stMain"]
[data-testid="stMainBlockContainer"]
.st-key-delivery_design .dl-footer h2 {
    color: #fff !important;
    -webkit-text-fill-color: #fff !important;
}

.st-key-delivery_design
.dl-footer .dl-copy {
    color: white !important;
}

.dl-button {
    display: inline-block;
    background: #cddd79;
    color: #153d32 !important;
    padding: 10px 18px;
    border-radius: 30px;
    text-decoration: none !important;
    font: 700 14px Arial, sans-serif;
    margin-top: 12px;
}

@media (max-width: 900px) {
    .dl-intro {
        width: 85%;
    }

    .dl-hero .dl-art {
        width: 100%;
        opacity: .65;
    }
}

@media (max-width: 700px) {
    .dl-totals35 {
        grid-template-columns: repeat(2, 1fr);
        gap: 20px;
    }

    .dl-total35:nth-child(2) {
        border: 0;
    }
}

@media (max-width: 600px) {
    html body [data-testid="stMainBlockContainer"] {
        padding: 18px !important;
    }

    .dl-intro {
        width: 100%;
    }

    .dl-hero {
        min-height: 340px;
    }

    .st-key-delivery_design
    .dl-hero .dl-intro p {
        max-width: 90%;
        font-size: 16px !important;
    }

    .st-key-delivery_design
    [class*="st-key-dl_section_"] {
        padding: 18px;
    }
}
</style>
"""


def normalise(value):
    text = str(value or "").strip()
    return text[:-2] if text.endswith(".0") else text


@st.cache_data(show_spinner=False)
def read_rows(path, stamp):
    with Path(path).open(
        encoding="utf-8-sig",
        newline="",
    ) as handle:
        return list(csv.DictReader(handle))


def table(name):
    path = OUT / name

    if not path.is_file():
        raise ValueError(
            "Missing "
            + str(path.relative_to(ROOT))
            + ". Run python "
            "src/34_prepare_delivery_distribution.py first."
        )

    stat = path.stat()

    return pd.DataFrame(
        read_rows(
            str(path),
            (
                stat.st_mtime_ns,
                stat.st_size,
            ),
        ),
        dtype=object,
    )


def load():
    projects, types, funding, areas = [
        table(name)
        for name in (
            "projects.csv",
            "type_links.csv",
            "funding_links.csv",
            "areas.csv",
        )
    ]

    for frame in (projects, types, funding):
        frame[ID] = frame[ID].map(normalise)

    if (
        projects[ID].eq("").any()
        or projects[ID].duplicated().any()
    ):
        raise ValueError(
            "Stage 34 projects must have unique, "
            "non-empty project references."
        )

    numeric_fields = [
        "Number of Trees",
        "Gross Area (Ha)",
        "Hedgerow Planted (m)",
        "Planting Year",
        "Eastings",
        "Northings",
    ]

    for field in numeric_fields:
        raw = (
            projects[field]
            .fillna("")
            .map(str)
            .str.strip()
        )

        values = pd.to_numeric(
            raw.replace("", np.nan),
            errors="coerce",
        )

        if (
            (raw.ne("") & values.isna()).any()
            or np.isinf(values).any()
        ):
            raise ValueError(
                "Invalid numeric values in "
                + field
                + ". Review Stage 34 outputs."
            )

        projects[field] = values

    if any(
        projects[field].dropna().lt(0).any()
        for field, _, _ in list(MEASURES.values())[:3]
    ):
        raise ValueError(
            "Negative delivery measurements need review."
        )

    if (
        projects["Planting Year"]
        .dropna()
        .mod(1)
        .ne(0)
        .any()
    ):
        raise ValueError(
            "Planting years must be whole years."
        )

    projects["map_eligible"] = projects["map_eligible"].map(
        lambda item: str(item).lower() == "true"
    )

    for frame, label in (
        (types, "planting_type"),
        (funding, "funding_source"),
    ):
        frame[label] = frame[label].fillna("").map(
            lambda item: str(item).strip() or "Not recorded"
        )

        if not set(frame[ID]).issubset(set(projects[ID])):
            raise ValueError(
                "Unknown project reference in "
                + label
                + " links."
            )

        frame.drop_duplicates(
            [ID, label],
            inplace=True,
        )

        if set(frame[ID]) != set(projects[ID]):
            raise ValueError(
                "Incomplete label links. Rerun Stage 34."
            )

    areas["LSOA21CD"] = areas["LSOA21CD"].map(normalise)

    if areas["LSOA21CD"].duplicated().any():
        raise ValueError(
            "Area denominators must contain one row per LSOA."
        )

    for field in (
        "population_2024",
        "land_area_km2",
    ):
        areas[field] = pd.to_numeric(
            areas[field],
            errors="coerce",
        )

    report = json.loads(
        (OUT / "readiness_report.json").read_text(
            encoding="utf-8"
        )
    )

    return projects, types, funding, areas, report


def copy(text):
    st.markdown(
        '<div class="dl-copy">'
        + escape(text)
        + "</div>",
        unsafe_allow_html=True,
    )


def value(frame, measure):
    field, scale, _ = MEASURES[measure]

    if field is None:
        return float(len(frame))

    return frame[field].sum(min_count=1) * scale


def fmt(amount):
    if pd.isna(amount):
        return "Not recorded"

    if float(amount).is_integer():
        return f"{amount:,.0f}"

    return f"{amount:,.2f}"


def grouped(frame, group, measure):
    rows = [
        {
            group: name,
            "value": value(part, measure),
        }
        for name, part in frame.groupby(
            group,
            sort=False,
        )
    ]

    return pd.DataFrame(
        rows,
        columns=[group, "value"],
    )


def type_colour35(label):
    if label in TYPE_COLOURS35:
        return TYPE_COLOURS35[label]

    digest = int(
        hashlib.sha256(
            str(label).encode()
        ).hexdigest()[:8],
        16,
    )

    return RANK_COLOURS35[
        digest % len(RANK_COLOURS35)
    ]


def finish(fig, ylabel=None, height=340):
    fig.update_layout(
        template="none",
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={
            "family": "Arial, Helvetica, sans-serif",
            "size": 14,
            "color": "#687363",
        },
        colorway=PALETTE,
        margin={
            "l": 35,
            "r": 55,
            "t": 30,
            "b": 85,
        },
        hoverlabel={
            "bgcolor": "#f7f6f0",
            "font": {
                "family": "Arial",
                "size": 14,
                "color": "#153d32",
            },
        },
        legend={
            "orientation": "h",
            "y": -0.25,
            "x": 0,
            "font": {"size": 13},
        },
    )

    fig.update_xaxes(
        automargin=True,
        zeroline=False,
        ticks="outside",
        ticklen=8,
        tickcolor="rgba(0,0,0,0)",
        title_standoff=24,
    )

    fig.update_yaxes(
        automargin=True,
        zeroline=False,
        ticks="outside",
        ticklen=10,
        tickcolor="rgba(0,0,0,0)",
        gridcolor="#dadecf",
        title_text=ylabel,
        title_standoff=28,
    )

    return fig


def draw(fig, key):
    for trace in fig.data:
        if trace.type == "bar":
            if trace.orientation == "h":
                names = [
                    str(item).replace("<br>", " ")
                    for item in trace.y
                ]

                if key == "dl_mix_chart":
                    trace.marker.color = [
                        type_colour35(name)
                        for name in names
                    ]
                else:
                    trace.marker.color = [
                        RANK_COLOURS35[
                            index % len(RANK_COLOURS35)
                        ]
                        for index in range(len(names))
                    ]

            elif key == "dl_annual_chart":
                trace.marker.color = type_colour35(
                    trace.name
                )

            elif key == "dl_rural_chart":
                trace.marker.color = [
                    "#24664f",
                    "#527fa5",
                ]

        elif trace.type == "sankey":
            labels = list(trace.node.label)

            left_count = min(
                int(item)
                for item in trace.link.target
            )

            trace.node.color = (
                ["#d6dfb0"] * left_count
                + [
                    type_colour35(label)
                    for label in labels[left_count:]
                ]
            )

            def translucent(colour):
                rgb = ",".join(
                    str(
                        int(
                            colour[index:index + 2],
                            16,
                        )
                    )
                    for index in (1, 3, 5)
                )

                return "rgba(" + rgb + ",0.45)"

            trace.link.color = [
                translucent(
                    type_colour35(
                        labels[int(target)]
                    )
                )
                for target in trace.link.target
            ]

            trace.node.line = {
                "color": "#f7f6f0",
                "width": 0.8,
            }

            fig.update_layout(
                margin={
                    "l": 8,
                    "r": 8,
                    "t": 45,
                    "b": 20,
                },
                annotations=[
                    {
                        "text": "FUNDING LABELS",
                        "x": 0,
                        "y": 1.08,
                        "xref": "paper",
                        "yref": "paper",
                        "showarrow": False,
                        "xanchor": "left",
                        "font": {
                            "family": "Arial",
                            "size": 12,
                            "color": "#687363",
                        },
                    },
                    {
                        "text": "PLANTING TYPES",
                        "x": 1,
                        "y": 1.08,
                        "xref": "paper",
                        "yref": "paper",
                        "showarrow": False,
                        "xanchor": "right",
                        "font": {
                            "family": "Arial",
                            "size": 12,
                            "color": "#687363",
                        },
                    },
                ],
            )

    st.plotly_chart(
        fig,
        width="stretch",
        key=key,
        theme=None,
        config={
            "displayModeBar": False,
            "responsive": True,
        },
    )


def bars(data, label, measure, key, top=7):
    work = (
        data.dropna(subset=["value"])
        .nlargest(top, "value")
        .iloc[::-1]
    )

    if work.empty:
        copy(
            "No recorded quantities match this selection."
        )
        return

    names = [
        "<br>".join(
            textwrap.wrap(str(item), 24)
        )
        for item in work[label]
    ]

    fig = go.Figure(
        go.Bar(
            x=work["value"].tolist(),
            y=names,
            orientation="h",
            marker_color=PALETTE[2],
            text=[
                fmt(amount)
                for amount in work["value"]
            ],
            textposition="outside",
            cliponaxis=False,
            hovertemplate=(
                "%{y}<br>%{x:,.2f}"
                "<extra></extra>"
            ),
        )
    )

    finish(
        fig,
        height=max(
            300,
            len(work) * 43 + 80,
        ),
    )

    fig.update_yaxes(showgrid=False)

    fig.update_xaxes(
        title_text=MEASURES[measure][2],
        showgrid=True,
        gridcolor="#dadecf",
        range=[
            0,
            max(
                float(work["value"].max()),
                1,
            ) * 1.25,
        ],
        nticks=4,
    )

    draw(fig, key)


def base_project_map(
    frame,
    measure,
    key,
    catchment=None,
):
    import folium
    from streamlit_folium import st_folium
    from pyproj import Transformer

    map_obj = folium.Map(
        location=[50.35, -4.8],
        zoom_start=8,
        tiles="OpenStreetMap",
        scrollWheelZoom=False,
        zoom_control="topright",
        prefer_canvas=True,
    )

    if catchment:
        path = (
            ROOT
            / "data/processed/app/layers"
            / (catchment + "_catchments.geojson")
        )

        if not path.is_file():
            copy(
                "Catchment map unavailable: "
                + str(path.relative_to(ROOT))
            )
            return

        document = json.loads(
            path.read_text(encoding="utf-8")
        )

        work = frame.copy()
        work["_catch"] = work[
            catchment + "_id"
        ].map(normalise)

        totals = (
            grouped(
                work.loc[work["_catch"].ne("")],
                "_catch",
                measure,
            )
            .set_index("_catch")["value"]
            .to_dict()
        )

        maximum = max(
            [
                amount
                for amount in totals.values()
                if pd.notna(amount)
            ] + [1]
        )

        for feature in document["features"]:
            props = feature["properties"]
            code = normalise(
                props.get("catchment_id")
            )

            amount = totals.get(code, 0)

            props["Recorded delivery"] = fmt(amount)
            props["Catchment"] = (
                props.get("catchment_name")
                or code
            )
            props["_amount"] = (
                None
                if pd.isna(amount)
                else float(amount)
            )

        def style(feature):
            amount = feature["properties"]["_amount"]

            fraction = (
                0
                if amount is None
                else max(
                    0,
                    min(amount / maximum, 1),
                )
            )

            shades = [
                "#e4e8dc",
                "#b6cbbc",
                "#83b0a6",
                "#4b9187",
                "#155b50",
            ]

            return {
                "color": "#f7f6f0",
                "weight": 1,
                "fillColor": (
                    "#aaaaaa"
                    if amount is None
                    else shades[
                        min(
                            int(fraction * 4),
                            4,
                        )
                    ]
                ),
                "fillOpacity": 0.85,
            }

        folium.GeoJson(
            document,
            style_function=style,
            tooltip=folium.GeoJsonTooltip(
                fields=[
                    "Catchment",
                    "Recorded delivery",
                ]
            ),
        ).add_to(map_obj)

    else:
        work = frame.loc[
            frame.map_eligible
            & np.isfinite(frame.Eastings)
            & np.isfinite(frame.Northings)
        ]

        if work.empty:
            copy(
                "No checked map coordinates "
                "for these projects."
            )
            return

        lon, lat = Transformer.from_crs(
            27700,
            4326,
            always_xy=True,
        ).transform(
            work.Eastings.to_numpy(),
            work.Northings.to_numpy(),
        )

        maximum = max(
            [
                value(work.iloc[[index]], measure)
                for index in range(len(work))
                if pd.notna(
                    value(
                        work.iloc[[index]],
                        measure,
                    )
                )
            ] + [1]
        )

        for index, (_, row) in enumerate(
            work.iterrows()
        ):
            amount = value(
                work.iloc[[index]],
                measure,
            )

            radius = (
                4
                if pd.isna(amount)
                else 4 + 11 * math.sqrt(
                    max(amount, 0) / maximum
                )
            )

            folium.CircleMarker(
                [
                    float(lat[index]),
                    float(lon[index]),
                ],
                radius=radius,
                color="#f7f6f0",
                weight=1,
                fill=True,
                fill_color="#387f78",
                fill_opacity=0.8,
                tooltip=(
                    escape(str(row[ID]))
                    + " · "
                    + fmt(amount)
                    + " "
                    + MEASURES[measure][2]
                ),
            ).add_to(map_obj)

    st_folium(
        map_obj,
        height=320,
        use_container_width=True,
        returned_objects=[],
        key=key,
    )


def annual_data(frame, types, measure, years):
    labels = (
        types.groupby(ID)["planting_type"]
        .agg(list)
        .to_dict()
    )

    work = frame.loc[
        frame["Planting Year"].notna()
    ].copy()

    work["_type"] = work[ID].map(
        lambda project: (
            labels[project][0]
            if len(labels[project]) == 1
            else "Multiple planting types"
        )
    )

    order = (
        work["_type"]
        .value_counts()
        .index
        .tolist()
    )

    keep = order[:5]

    work["_type"] = work["_type"].map(
        lambda label: (
            label
            if label in keep
            else "Other"
        )
    )

    categories = keep + (
        ["Other"]
        if len(order) > 5
        else []
    )

    result = {}

    for name in categories:
        amounts = []

        for year in years:
            part = work.loc[
                work["_type"].eq(name)
                & work["Planting Year"].eq(year)
            ]

            field = MEASURES[measure][0]

            amount = (
                0.0
                if part.empty
                else value(part, measure)
            )

            amounts.append(
                np.nan
                if field and part[field].isna().any()
                else amount
            )

        result[name] = amounts

    return result


def annual_chart(
    frame,
    types,
    measure,
    cumulative,
    partial,
    latest,
    years,
):
    data = annual_data(
        frame,
        types,
        measure,
        years,
    )

    fig = go.Figure()

    unknown = [
        any(
            pd.isna(values[index])
            for values in data.values()
        )
        for index in range(len(years))
    ]

    for index, (name, amounts) in enumerate(
        data.items()
    ):
        amounts = np.array(
            [
                np.nan
                if unknown[position]
                else amount
                for position, amount in enumerate(amounts)
            ],
            dtype=float,
        )

        if cumulative:
            amounts = np.cumsum(amounts)

        fig.add_bar(
            name=name,
            x=[
                str(year)
                + (
                    " · partial"
                    if partial and year == latest
                    else ""
                )
                for year in years
            ],
            y=[
                None
                if pd.isna(amount)
                else float(amount)
                for amount in amounts
            ],
            marker={
                "color": PALETTE[
                    index % len(PALETTE)
                ],
                "pattern_shape": [
                    "/"
                    if partial and year == latest
                    else ""
                    for year in years
                ],
            },
            hovertemplate=(
                "%{x}<br>"
                + escape(name)
                + ": %{y:,.2f}"
                + "<extra></extra>"
            ),
        )

    finish(
        fig,
        MEASURES[measure][2],
        390,
    )

    fig.update_layout(
        barmode="stack",
        bargap=0.25,
    )

    fig.update_xaxes(
        type="category",
        nticks=8,
    )

    return fig


def funding_chart(frame, types, funding):
    pairs = (
        funding.loc[
            funding[ID].isin(frame[ID])
        ]
        .merge(
            types,
            on=ID,
            validate="many_to_many",
        )
    )

    for field in (
        "funding_source",
        "planting_type",
    ):
        keep = (
            pairs[field]
            .value_counts()
            .index[:5]
        )

        pairs[field] = pairs[field].map(
            lambda label: (
                label
                if label in keep
                else "Other"
            )
        )

    counts = (
        pairs.groupby(
            [
                "funding_source",
                "planting_type",
            ]
        )
        .size()
        .reset_index(name="links")
    )

    left = sorted(
        counts.funding_source.unique()
    )
    right = sorted(
        counts.planting_type.unique()
    )

    fig = go.Figure(
        go.Sankey(
            node={
                "label": left + right,
                "pad": 22,
                "thickness": 12,
                "color": (
                    [PALETTE[2]] * len(left)
                    + [
                        PALETTE[index % len(PALETTE)]
                        for index in range(len(right))
                    ]
                ),
            },
            link={
                "source": [
                    left.index(label)
                    for label in counts.funding_source
                ],
                "target": [
                    len(left) + right.index(label)
                    for label in counts.planting_type
                ],
                "value": counts.links.tolist(),
                "color": "rgba(56,127,120,.23)",
                "hovertemplate": (
                    "%{value:,.0f} "
                    "project–label connections"
                    "<extra></extra>"
                ),
            },
        )
    )

    finish(
        fig,
        height=max(
            370,
            56 * max(
                len(left),
                len(right),
            ),
        ),
    )

    fig.update_layout(
        margin={
            "l": 8,
            "r": 8,
            "t": 20,
            "b": 20,
        }
    )

    return fig


def rural_rates(
    frame,
    areas,
    measure,
    mode,
    area_ready,
):
    context = areas.copy()

    context["_class"] = (
        context.urban_rural_flag
        .fillna("")
        .map(
            lambda label: (
                "Rural"
                if "rural" in str(label).lower()
                else "Urban"
                if "urban" in str(label).lower()
                else "Unclassified"
            )
        )
    )

    context = context.loc[
        context["_class"].isin(
            ["Rural", "Urban"]
        )
    ]

    assigned = frame.merge(
        context[
            [
                "LSOA21CD",
                "_class",
            ]
        ],
        on="LSOA21CD",
        how="inner",
        validate="many_to_one",
    )

    rows = []

    for name in ("Rural", "Urban"):
        geography = context.loc[
            context["_class"].eq(name)
        ]

        if geography.empty:
            continue

        part = assigned.loc[
            assigned["_class"].eq(name)
        ]

        amount = (
            0.0
            if part.empty
            else value(part, measure)
        )

        if mode != "Totals":
            field = (
                "population_2024"
                if mode == "Per 1,000 residents"
                else "land_area_km2"
            )

            denominator = geography[field]

            valid = (
                denominator.notna().all()
                and np.isfinite(denominator).all()
                and denominator.gt(0).all()
            )

            if field == "land_area_km2":
                valid = valid and area_ready

            amount = (
                amount
                / denominator.sum()
                * (
                    1000
                    if field == "population_2024"
                    else 1
                )
                if valid
                else np.nan
            )

        rows.append(
            {
                "Place": name,
                "value": amount,
            }
        )

    return (
        pd.DataFrame(
            rows,
            columns=["Place", "value"],
        ),
        len(frame) - len(assigned),
    )


def asset35(*names):
    directory = ROOT / "app" / "assets" / "images"

    for name in names:
        path = directory / name

        if path.is_file():
            return path

    return None


def section35(number, heading, description):
    st.markdown(
        '<div class="dl-number">'
        + number
        + " · DELIVERY EVIDENCE</div>"
        + "<h2>"
        + escape(heading)
        + "</h2>",
        unsafe_allow_html=True,
    )

    copy(description)


def highlight35(text):
    st.markdown(
        '<div class="dl-highlight">'
        '<div class="dl-copy">'
        + escape(text)
        + "</div></div>",
        unsafe_allow_html=True,
    )


def fingerprint35(frame, *parts):
    return hashlib.sha256(
        (
            "|".join(frame[ID])
            + "|"
            + str(parts)
        ).encode()
    ).hexdigest()[:14]


def checked35(row):
    return (
        bool(row.map_eligible)
        and bool(np.isfinite(row.Eastings))
        and bool(np.isfinite(row.Northings))
    )


def ranked_row35(row, rank, measure):
    field, scale, unit = MEASURES[measure]

    colour = RANK_COLOURS35[
        (rank - 1) % len(RANK_COLOURS35)
    ]

    status = (
        "Map label " + str(rank)
        if checked35(row)
        else "No checked coordinates — not plotted"
    )

    st.markdown(
        '<div class="dl-rank">'
        '<b style="background:'
        + colour
        + ';color:white">'
        + str(rank)
        + "</b><span>"
        + escape(str(row[ID]))
        + "<small>"
        + escape(
            str(
                row.get("Woodland Type")
                or "Not recorded"
            )
        )
        + "</small><small>"
        + status
        + "</small></span><span>"
        + fmt(row[field] * scale)
        + "</span></div>",
        unsafe_allow_html=True,
    )


def project_map(
    frame,
    measure,
    key,
    catchment=None,
):
    if catchment:
        return base_project_map(
            frame,
            measure,
            key,
            catchment=catchment,
        )

    import folium
    from pyproj import Transformer
    from branca.element import MacroElement, Template
    import streamlit.components.v1 as components

    work = frame.copy()
    work["_rank35"] = range(
        1,
        len(work) + 1,
    )

    valid = (
        work.apply(checked35, axis=1)
        if len(work)
        else pd.Series(
            False,
            index=work.index,
        )
    )

    missing = work.loc[~valid]

    if len(missing):
        highlight35(
            "No checked location: "
            + ", ".join(
                str(row[ID])
                + " (rank "
                + str(row["_rank35"])
                + ")"
                for _, row in missing.iterrows()
            )
            + ". These projects remain in the ranking "
            "but cannot be placed on the map."
        )

    work = work.loc[valid]

    if work.empty:
        copy(
            "No checked coordinates are available "
            "for this ranking."
        )
        return

    lon, lat = Transformer.from_crs(
        27700,
        4326,
        always_xy=True,
    ).transform(
        work.Eastings.to_numpy(),
        work.Northings.to_numpy(),
    )

    map_obj = folium.Map(
        location=[
            float(np.mean(lat)),
            float(np.mean(lon)),
        ],
        zoom_start=11,
        tiles="OpenStreetMap",
        scrollWheelZoom=False,
        zoom_control="topright",
    )

    field, scale, unit = MEASURES[measure]
    entries = []

    for (_, row), x, y in zip(
        work.iterrows(),
        lon,
        lat,
    ):
        rank = int(row["_rank35"])

        colour = RANK_COLOURS35[
            (rank - 1) % len(RANK_COLOURS35)
        ]

        position = [
            float(y),
            float(x),
        ]

        text = (
            "Rank "
            + str(rank)
            + " · "
            + str(row[ID])
            + " · "
            + fmt(row[field] * scale)
            + " "
            + unit
        )

        folium.CircleMarker(
            position,
            radius=4,
            color="white",
            weight=1,
            fill=True,
            fill_color=colour,
            fill_opacity=1,
            tooltip=escape(text),
        ).add_to(map_obj)

        connector = folium.PolyLine(
            [position, position],
            color=colour,
            weight=1.8,
            opacity=0.9,
            interactive=False,
        ).add_to(map_obj)

        icon_html = (
            '<div style="box-sizing:border-box;'
            "width:30px;height:30px;"
            "border-radius:50%;background:"
            + colour
            + ";color:white;"
            "border:2px solid white;"
            "box-shadow:0 1px 5px #153d3266;"
            "text-align:center;"
            'font:700 14px/26px Arial">'
            + str(rank)
            + "</div>"
        )

        marker = folium.Marker(
            position,
            icon=folium.DivIcon(
                html=icon_html,
                icon_size=(30, 30),
                icon_anchor=(15, 15),
            ),
            tooltip=escape(text),
            popup=folium.Popup(
                escape(text),
                max_width=280,
            ),
        ).add_to(map_obj)

        entries.append(
            "{marker:"
            + marker.get_name()
            + ",line:"
            + connector.get_name()
            + ",origin:L.latLng("
            + str(y)
            + ","
            + str(x)
            + ")}"
        )

    if len(work) > 1:
        map_obj.fit_bounds(
            [
                [
                    float(min(lat)),
                    float(min(lon)),
                ],
                [
                    float(max(lat)),
                    float(max(lon)),
                ],
            ],
            padding=(65, 65),
            max_zoom=12,
        )

    layout = MacroElement()

    layout._template = Template(
        """
        {% macro script(this, kwargs) %}
        (function() {
            const map = MAP_NAME;
            const items = [ENTRIES];

            function separateLabels() {
                const used = [];
                const size = map.getSize();

                items.forEach(item => {
                    const anchor =
                        map.latLngToContainerPoint(item.origin);

                    let chosen = null;

                    for (
                        let ring = 0;
                        ring <= 8 && chosen === null;
                        ring++
                    ) {
                        const count = ring === 0 ? 1 : 16;

                        for (let k = 0; k < count; k++) {
                            const angle =
                                2 * Math.PI * k / count;

                            const radius = ring * 42;

                            const point = L.point(
                                Math.max(
                                    22,
                                    Math.min(
                                        size.x - 22,
                                        anchor.x
                                        + radius * Math.cos(angle)
                                    )
                                ),
                                Math.max(
                                    22,
                                    Math.min(
                                        size.y - 22,
                                        anchor.y
                                        + radius * Math.sin(angle)
                                    )
                                )
                            );

                            if (
                                used.every(
                                    previous =>
                                        point.distanceTo(previous) >= 38
                                )
                            ) {
                                chosen = point;
                                break;
                            }
                        }
                    }

                    if (chosen === null) {
                        chosen = anchor;
                    }

                    used.push(chosen);

                    const labelLocation =
                        map.containerPointToLatLng(chosen);

                    item.marker.setLatLng(labelLocation);

                    item.line.setLatLngs([
                        item.origin,
                        labelLocation
                    ]);
                });
            }

            map.on(
                "zoomend moveend resize",
                separateLabels
            );

            map.whenReady(() => {
                requestAnimationFrame(separateLabels);
                setTimeout(separateLabels, 150);
            });
        })();
        {% endmacro %}
        """
        .replace(
            "MAP_NAME",
            map_obj.get_name(),
        )
        .replace(
            "ENTRIES",
            ",".join(entries),
        )
    )

    layout.add_to(map_obj)

    components.html(
        map_obj.get_root().render(),
        height=400,
        scrolling=False,
    )

    copy(
        f"{len(work)} of {len(frame)} ranked projects "
        "have checked coordinates. Numbered labels "
        "separate automatically as you zoom. "
        "Small dots show the recorded locations; "
        "connector lines link displaced labels "
        "to those dots. Label positions are display "
        "offsets, not different project locations."
    )


def totals35(frame):
    rows = []

    for measure in MEASURES:
        amount = value(frame, measure)

        if pd.isna(amount):
            text = "Not recorded"

        elif measure == "Area":
            text = f"{amount:,.1f} ha"

        elif measure == "Hedgerow":
            text = f"{amount:,.1f} km"

        else:
            text = f"{amount:,.0f}"

        label = (
            "Recorded projects"
            if measure == "Projects"
            else MEASURES[measure][2]
        )

        rows.append(
            '<div class="dl-total35"><strong>'
            + escape(text)
            + "</strong><span>"
            + escape(label)
            + "</span></div>"
        )

    st.markdown(
        '<div class="dl-totals35">'
        + "".join(rows)
        + "</div>",
        unsafe_allow_html=True,
    )


def leaders35(frame, field):
    choice = st.radio(
        "Ranking coverage",
        [
            "Largest five with checked locations",
            "Largest five overall",
        ],
        horizontal=True,
        key="dl_rank_coverage35",
    )

    if choice == "Largest five with checked locations":
        pool = frame.loc[
            frame.apply(checked35, axis=1)
        ]

        copy(
            "This view ranks projects with checked "
            "coordinates only. Headline totals and "
            "the other analyses still include the full "
            "selection. Switch to Largest five overall "
            "to include records without checked locations."
        )

    else:
        pool = frame

        copy(
            "This view ranks every selected project. "
            "Records without checked coordinates stay "
            "in the list and are identified beside "
            "the map."
        )

    result = (
        pool.dropna(subset=[field])
        .nlargest(5, field)
    )

    if len(result) < 5:
        copy(
            f"Only {len(result)} eligible records "
            "are available for this view."
        )

    return result


def methods35():
    section35(
        "07",
        "How the comparisons are calculated",
        "Read the calculations alongside their assumptions. "
        "These describe recorded delivery; they do not "
        "estimate tree survival, ecological improvement "
        "or funding effectiveness.",
    )

    with st.expander(
        "Totals, missing measurements and planting labels"
    ):
        st.latex(
            r"T=\sum_{i\in O}q_i,"
            r"\qquad N=|S|,"
            r"\qquad c=\frac{|O|}{N}\times100\%"
        )

        copy(
            "S is the selected set of projects. "
            "O contains projects with a non-missing "
            "measurement qᵢ. T is the observed total, "
            "N is the unique project count, and c "
            "is measurement coverage. A genuine zero "
            "belongs to O; a missing measurement does "
            "not. An entirely missing total remains "
            "unknown. Trees, hectares and hedgerow "
            "length are calculated separately."
        )

        st.latex(
            r"L_k=\sum_{i\in O}"
            r"\mathbf{1}(k\in K_i)q_i"
        )

        copy(
            "Kᵢ contains the planting labels recorded "
            "for project i. The indicator is one when "
            "label k is present. A multi-label project "
            "contributes its whole recorded quantity "
            "to every listed label. Lₖ therefore "
            "measures association with a label, not "
            "an allocation of trees or land between "
            "types; label totals can overlap."
        )

    with st.expander(
        "Annual stacks and running totals"
    ):
        st.latex(
            r"A_{tk}=\sum_{i\in S:\,y_i=t,\,e_i=k}q_i,"
            r"\qquad C_{tk}="
            r"\sum_{u\in Y:\,u\leq t}A_{uk}"
        )

        copy(
            "yᵢ is the recorded planting year and eᵢ "
            "is an exclusive display cohort: a single "
            "recorded type, Multiple planting types, "
            "or Not recorded. Smaller cohorts may "
            "combine as Other. Each project appears "
            "in one stack, so the stacks add to the "
            "selected dated total. Y contains the "
            "selected displayed years; cumulative "
            "values do not restore years removed "
            "by your filter."
        )

        copy(
            "A year with no selected records contributes "
            "zero recorded delivery, which does not "
            "establish that no planting occurred. "
            "A missing measurement in a cohort leaves "
            "the entire annual stack blank; its "
            "cumulative total remains unknown thereafter. "
            "Undated projects remain in the other "
            "analyses. The latest year is treated as "
            "partial and is never scaled to an annual "
            "estimate."
        )

    with st.expander(
        "Largest projects, catchments and funding connections"
    ):
        st.latex(
            r"s_5="
            r"\frac{\sum_{j=1}^{\min(5,n)}q_{(j)}}"
            r"{\sum_{i\in O}q_i}\times100\%"
        )

        copy(
            "Sort non-missing quantities from largest "
            "to smallest. s₅ is the share associated "
            "with the five leading records, or all "
            "available records when fewer than five "
            "exist. It is defined only when the "
            "observed total is positive. The overall "
            "ranking retains projects without checked "
            "coordinates; the map shows only checked "
            "locations. The checked-location ranking "
            "uses only projects that can be mapped."
        )

        st.latex(
            r"T_g=\sum_{i\in O:\,g_i=g}q_i"
        )

        copy(
            "gᵢ is the catchment assigned to a checked "
            "project point. Catchment totals sum "
            "associated project measurements; they "
            "do not locate the entire project footprint "
            "within the boundary. Unassigned projects "
            "are reported separately. These are delivery "
            "quantities, not evidence that water quality "
            "or flood risk changed."
        )

        st.latex(
            r"W_{fk}=\sum_{i\in S}"
            r"\mathbf{1}(f\in F_i)"
            r"\mathbf{1}(k\in K_i)"
        )

        copy(
            "Fᵢ and Kᵢ are the funding and planting "
            "labels for a project. W counts records "
            "listing both labels. Several labels can "
            "create several connections for one project. "
            "The ribbons do not represent money, "
            "the proportion of a grant allocated to "
            "a type, or causal effects. Combining small "
            "labels as Other preserves the connection "
            "count."
        )

    with st.expander(
        "Population and boundary-area rates"
    ):
        st.latex(
            r"\text{Rate per 1,000 residents}="
            r"\frac{\text{Recorded quantity}}"
            r"{\text{Population of the same area group}}"
            r"\times1{,}000"
        )

        copy(
            "Calculate the rate separately for rural "
            "and urban areas. Recorded quantity means "
            "the selected trees, hectares, hedgerow "
            "length, or number of unique projects "
            "assigned to that group. Divide by the "
            "fixed 2024 population across every "
            "classified Cornwall LSOA in the same group, "
            "including LSOAs with no selected projects, "
            "then multiply by 1,000."
        )

        st.latex(
            r"\text{Rate per km}^{2}="
            r"\frac{\text{Recorded quantity}}"
            r"{\text{Boundary area of the same group "
            r"in km}^{2}}"
        )

        copy(
            "For the area rate, use the same recorded "
            "quantity and divide by the combined "
            "original-boundary area of all LSOAs in "
            "that rural or urban group. This is boundary "
            "area, not the amount of land available "
            "for planting."
        )

        copy(
            "For example, when Trees is selected, "
            "the results are recorded trees per "
            "1,000 residents or recorded trees per km². "
            "When Projects is selected, they are unique "
            "projects per 1,000 residents or per km². "
            "Population and area denominators must be "
            "complete, finite and positive. Projects "
            "without a matching classified LSOA stay "
            "outside both numerator and denominator "
            "comparisons."
        )

        copy(
            "Rates cover the selected reporting period. "
            "They are not annual planting rates or "
            "measures of participation, public access, "
            "individual benefit or environmental quality. "
            "A higher rate alone does not establish "
            "a fairer or better outcome."
        )

    st.markdown(
        '<div class="dl-method-divider"></div>',
        unsafe_allow_html=True,
    )

    copy(
        "Gross project area is not net new woodland "
        "or canopy gain. A project point is not a "
        "verified planting boundary. The generated "
        "header and coastal photograph are illustrative "
        "and are kept separate from the analytical maps."
    )


def delivery(all_projects=None, mapped=None):
    # Insert CSS as HTML, preventing it appearing as Markdown text.
    st.html(HOME_STYLE + STYLE)

    apply_page_typography()

    links = "".join(
        '<a class="ffc-nav'
        + (
            " ffc-active"
            if page == "Delivery & Distribution"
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

    with st.container(key="delivery_design"):
        st.markdown(
            '<div class="dl-crumb">'
            "Forest for Cornwall &nbsp; › &nbsp; Delivery"
            "</div>",
            unsafe_allow_html=True,
        )

        art = image_tag(
            asset35(
                "delivery_coastal_hero_v3.png",
                "Cornish farmland with spatial layers-1.png",
                "delivery_planting_mosaic_hero.png",
            ),
            alt="AI-generated Cornish coastal planting landscape",
            css_class="dl-art",
            lazy=False,
        )

        st.markdown(
            '<section class="dl-hero">'
            '<div class="dl-intro">'
            '<div class="pg-kicker">'
            "TREES. PEOPLE. THRIVING PLACES"
            "</div>"
            "<h1>How delivery<br>takes shape</h1>"
            "<p>"
            "Explore the planting mix, the projects behind "
            "the totals and the places where delivery "
            "is recorded. Compare quantities first, then "
            "consider their population and landscape "
            "context."
            "</p></div>"
            + art
            + "</section>",
            unsafe_allow_html=True,
        )

        try:
            projects, types, funding, areas, report = load()

        except (OSError, ValueError, KeyError) as error:
            st.error(str(error))
            return

        latest = int(report["latest_year"])

        years = sorted(
            projects["Planting Year"]
            .dropna()
            .astype(int)
            .unique()
            .tolist()
        )

        # This placeholder keeps the headline totals above the filters.
        delivery_summary35 = st.container()

        with st.expander(
            "Choose the records to compare"
        ):
            chosen = st.multiselect(
                "Planting years",
                years,
                default=years,
                key="dl_years",
            )

            undated = st.checkbox(
                "Include undated projects",
                True,
                key="dl_undated",
            )

            left, right = st.columns(2)

            selected_types = left.multiselect(
                "Planting types",
                sorted(
                    types.planting_type.unique()
                ),
                key="dl_types",
            )

            selected_funding = right.multiselect(
                "Funding labels",
                sorted(
                    funding.funding_source.unique()
                ),
                key="dl_funding",
            )

            copy(
                "Empty label filters include all labels. "
                "Selections within each label filter use "
                "any-match. All sections below use the "
                "same selected records; each project is "
                "counted once in headline totals."
            )

        frame = projects.loc[
            projects["Planting Year"].isin(chosen)
            | (
                projects["Planting Year"].isna()
                & undated
            )
        ].copy()

        for selected, links_frame, label in (
            (
                selected_types,
                types,
                "planting_type",
            ),
            (
                selected_funding,
                funding,
                "funding_source",
            ),
        ):
            if selected:
                frame = frame.loc[
                    frame[ID].isin(
                        links_frame.loc[
                            links_frame[label].isin(selected),
                            ID,
                        ]
                    )
                ]

        if frame.empty:
            st.info(
                "No projects match these filters."
            )
            return

        with delivery_summary35:
            totals35(frame)

            copy(
                f"{len(frame):,} selected projects. "
                "Totals retain records without checked "
                "map locations. Detailed coverage and "
                "calculations are available below."
            )

        with st.container(key="dl_section_01"):
            section35(
                "01",
                "Understand the planting mix",
                "Start with the recorded planting labels. "
                "The ranking compares quantities associated "
                "with each label, while the notes explain "
                "where categories overlap.",
            )

            measure = st.radio(
                "Compare planting labels by",
                list(MEASURES),
                horizontal=True,
                key="dl_mix",
            )

            summary = grouped(
                frame.merge(
                    types,
                    on=ID,
                    validate="one_to_many",
                ),
                "planting_type",
                measure,
            )

            chart, notes = st.columns(
                [1.35, 1],
                gap="large",
            )

            with chart:
                bars(
                    summary,
                    "planting_type",
                    measure,
                    "dl_mix_chart",
                )

            with notes:
                st.markdown(
                    "<h3>Reading this comparison</h3>",
                    unsafe_allow_html=True,
                )

                links_selected = types.loc[
                    types[ID].isin(frame[ID])
                ]

                multiple = int(
                    links_selected.groupby(ID)
                    .size()
                    .gt(1)
                    .sum()
                )

                unknown = links_selected.loc[
                    links_selected.planting_type.eq(
                        "Not recorded"
                    ),
                    ID,
                ].nunique()

                highlight35(
                    f"{multiple:,} selected projects list "
                    "more than one planting type. "
                    f"{unknown:,} list Not recorded "
                    f"({100 * unknown / len(frame):.2f}% "
                    "of the selection)."
                )

                copy(
                    "Each listed type receives the whole "
                    "project quantity. For example, a "
                    "project labelled Woodland and Hedgerow "
                    "can appear in both bars; its tree "
                    "total has not been divided between them."
                )

                copy(
                    "Not recorded means the planting label "
                    "is missing, even when the project "
                    "quantity is known. The seven leading "
                    "labels are shown; the download retains "
                    "every label."
                )

                st.download_button(
                    "Download all planting labels",
                    summary.to_csv(index=False),
                    "delivery_planting_labels.csv",
                    "text/csv",
                )

        with st.container(key="dl_section_02"):
            section35(
                "02",
                "See the projects behind the totals",
                "Choose the five largest projects with "
                "checked locations, or inspect the overall "
                "top five including records without "
                "checked coordinates.",
            )

            measure = st.radio(
                "Rank projects by",
                list(MEASURES)[:3],
                horizontal=True,
                key="dl_largest",
            )

            field, scale, unit = MEASURES[measure]

            leaders = leaders35(
                frame,
                field,
            )

            ranking, mapping = st.columns(
                [1, 1.3],
                gap="large",
            )

            with ranking:
                for rank, (_, row) in enumerate(
                    leaders.iterrows(),
                    1,
                ):
                    ranked_row35(
                        row,
                        rank,
                        measure,
                    )

                total = value(frame, measure)

                if pd.notna(total) and total > 0:
                    share = (
                        100
                        * value(leaders, measure)
                        / total
                    )

                    highlight35(
                        f"These {len(leaders)} projects "
                        f"account for {share:.2f}% of the "
                        "selected observed "
                        f"{unit.lower()}."
                    )

                copy(
                    "A few large records can strongly "
                    "influence aggregate totals. This "
                    "concentration is descriptive; it "
                    "is not a judgement about project "
                    "quality or environmental benefit."
                )

            with mapping:
                project_map(
                    leaders,
                    measure,
                    "dl_leaders_"
                    + fingerprint35(
                        leaders,
                        measure,
                    ),
                )

        with st.container(key="dl_section_03"):
            section35(
                "03",
                "Place delivery in its catchment",
                "Compare the recorded quantities associated "
                "with catchments, then use the map to "
                "locate the pattern. Changing the catchment "
                "scale changes the grouping, not the "
                "underlying measurements.",
            )

            controls = st.columns(
                [1.4, 1]
            )

            level = controls[0].radio(
                "Catchment scale",
                [
                    "Management",
                    "Operational",
                    "River",
                ],
                horizontal=True,
                key="dl_level",
            )

            measure = controls[1].selectbox(
                "Catchment measure",
                list(MEASURES),
                key="dl_catch_measure",
            )

            prefix = {
                "Management": "management",
                "Operational": "operational",
                "River": "river_waterbody",
            }[level]

            assigned = frame.loc[
                frame[prefix + "_id"]
                .fillna("")
                .ne("")
            ].copy()

            if assigned.empty:
                copy(
                    "No selected projects have this "
                    "catchment assignment."
                )

            else:
                assigned["_catch"] = assigned[
                    prefix + "_id"
                ].map(normalise)

                summary = grouped(
                    assigned,
                    "_catch",
                    measure,
                )

                names = (
                    assigned.drop_duplicates("_catch")
                    .set_index("_catch")[
                        prefix + "_label"
                    ]
                    .to_dict()
                )

                summary["Catchment"] = summary[
                    "_catch"
                ].map(names)

                chart, mapping = st.columns(
                    2,
                    gap="large",
                )

                with chart:
                    bars(
                        summary,
                        "Catchment",
                        measure,
                        "dl_catch_rank",
                        top=5,
                    )

                with mapping:
                    project_map(
                        frame,
                        measure,
                        "dl_catch_"
                        + fingerprint35(
                            frame,
                            prefix,
                            measure,
                        ),
                        catchment=prefix,
                    )

                    copy(
                        "Pale to dark teal shows lower "
                        "to higher observed delivery for "
                        "this measure. Grey marks an "
                        "entirely unknown total; boundaries "
                        "may extend beyond Cornwall."
                    )

                highlight35(
                    f"{len(assigned):,} selected projects "
                    "have this catchment assignment; "
                    f"{len(frame) - len(assigned):,} "
                    "do not. Five leading catchments "
                    "are shown in the ranking."
                )

                copy(
                    "Projects are assigned using checked "
                    "points. Their full project quantities "
                    "are associated with that catchment, "
                    "even though a point does not establish "
                    "the entire planting footprint. These "
                    "totals do not demonstrate changes "
                    "in water quality or flood risk."
                )

        with st.container(key="dl_section_04"):
            section35(
                "04",
                "Follow the delivery record through time",
                "Compare annual quantities and the running "
                "total. Each project belongs to one "
                "display cohort so the stacked columns "
                "add up without counting multi-type "
                "records twice.",
            )

            controls = st.columns(3)

            measure = controls[0].selectbox(
                "Time-series measure",
                list(MEASURES),
                key="dl_time_measure",
            )

            mode = controls[1].radio(
                "Time view",
                [
                    "Annual",
                    "Cumulative",
                ],
                horizontal=True,
                key="dl_time_mode",
            )

            partial = controls[2].toggle(
                f"Include partial year ({latest})",
                True,
                key="dl_time_partial",
            )

            display_years = sorted(
                year
                for year in chosen
                if partial or year != latest
            )

            if display_years:
                fig = annual_chart(
                    frame,
                    types,
                    measure,
                    mode == "Cumulative",
                    partial,
                    latest,
                    display_years,
                )

                fig.update_layout(
                    height=470,
                    margin={
                        "l": 45,
                        "r": 35,
                        "t": 25,
                        "b": 120,
                    },
                    legend={"y": -0.27},
                )

                draw(
                    fig,
                    "dl_annual_chart",
                )

            else:
                copy(
                    "No dated years selected for this chart."
                )

            left, right = st.columns(
                2,
                gap="large",
            )

            with left:
                copy(
                    "A stack represents a sole recorded "
                    "planting type, Multiple planting "
                    "types, or Not recorded. Smaller "
                    "cohorts combine as Other. This "
                    "exclusive grouping differs from "
                    "the overlapping planting-label "
                    "ranking above."
                )

            with right:
                copy(
                    f'{int(frame["Planting Year"].isna().sum()):,} '
                    "undated projects are excluded here. "
                    "Hatching identifies the partial latest "
                    "year, which is never annualised. "
                    "Running totals cover selected displayed "
                    "years only; missing measurements leave "
                    "gaps rather than complete-looking stacks."
                )

        with st.container(key="dl_section_05"):
            section35(
                "05",
                "Connect funding labels with planting",
                "Follow the recorded connections between "
                "funding sources and planting labels. "
                "The ribbons describe which labels appear "
                "together, not how much money was invested.",
            )

            chart, notes = st.columns(
                [1.8, 1],
                gap="large",
            )

            with chart:
                fig = funding_chart(
                    frame,
                    types,
                    funding,
                )

                fig.update_layout(
                    height=460,
                    font={
                        "family": "Arial",
                        "size": 13,
                        "color": "#153d32",
                    },
                )

                draw(
                    fig,
                    "dl_funding_chart",
                )

            with notes:
                st.markdown(
                    "<h3>What a ribbon represents</h3>",
                    unsafe_allow_html=True,
                )

                copy(
                    "A wider ribbon means more selected "
                    "projects list both labels. A project "
                    "with two funding labels and two "
                    "planting labels can create four "
                    "connections, even though it remains "
                    "one project in the headline count."
                )

                copy(
                    "The five most frequent labels on "
                    "each side remain separate. Remaining "
                    "labels combine as Other; their "
                    "connections are retained. The same "
                    "project can contribute to more than "
                    "one ribbon."
                )

                highlight35(
                    "Funding-label connections cannot "
                    "establish grant amounts, cost per "
                    "tree or funding effectiveness. Those "
                    "comparisons would require financial "
                    "measurements that are not present here."
                )

        with st.container(key="dl_section_06"):
            section35(
                "06",
                "Compare rural and urban delivery",
                "Totals show the recorded quantities "
                "associated with each place class. "
                "Population and boundary-area rates provide "
                "alternative denominators for interpreting "
                "that distribution.",
            )

            controls = st.columns(
                [1, 1.6]
            )

            measure = controls[0].selectbox(
                "Rural and urban measure",
                list(MEASURES),
                index=3,
                key="dl_rural_measure",
            )

            mode = controls[1].radio(
                "Comparison basis",
                [
                    "Totals",
                    "Per 1,000 residents",
                    "Per km²",
                ],
                horizontal=True,
                key="dl_rates_mode",
            )

            rates, excluded = rural_rates(
                frame,
                areas,
                measure,
                mode,
                report.get(
                    "area_denominator",
                    {},
                ).get(
                    "ready",
                    False,
                ),
            )

            chart, notes = st.columns(
                [1.2, 1],
                gap="large",
            )

            with chart:
                if (
                    rates.empty
                    or rates["value"].isna().any()
                ):
                    copy(
                        "Complete, finite, positive "
                        "denominators are required. "
                        "No rate has been invented."
                    )

                else:
                    fig = go.Figure(
                        go.Bar(
                            x=rates.Place.tolist(),
                            y=rates["value"].tolist(),
                            marker_color=[
                                "#24664f",
                                "#527fa5",
                            ],
                            width=0.5,
                            text=[
                                fmt(amount)
                                for amount in rates["value"]
                            ],
                            textposition="outside",
                            cliponaxis=False,
                            hovertemplate=(
                                "%{x}<br>%{y:,.2f}"
                                "<extra></extra>"
                            ),
                        )
                    )

                    finish(
                        fig,
                        MEASURES[measure][2]
                        + (
                            ""
                            if mode == "Totals"
                            else " · " + mode.lower()
                        ),
                        360,
                    )

                    fig.update_yaxes(
                        range=[
                            0,
                            max(
                                float(rates["value"].max()),
                                1,
                            ) * 1.22,
                        ]
                    )

                    draw(
                        fig,
                        "dl_rural_chart",
                    )

            with notes:
                highlight35(
                    f"{len(frame) - excluded:,} selected "
                    "projects are included in the "
                    "classified-area comparison. "
                    f"{excluded:,} have no matching "
                    "classified LSOA and remain outside it."
                )

                copy(
                    "Denominators retain every classified "
                    "Cornwall LSOA, including places with "
                    "zero selected projects. Population "
                    "uses the fixed 2024 estimate. Boundary "
                    "area comes from original polygons; "
                    "it is not the area available for "
                    "planting."
                )

                copy(
                    "A population-normalised result is "
                    "a quantity per 1,000 residents, "
                    "not a count of residents benefiting. "
                    "These comparisons do not measure "
                    "public access, participation or "
                    "equity on their own."
                )

                st.download_button(
                    "Download this comparison",
                    rates.to_csv(index=False),
                    "delivery_rural_urban.csv",
                    "text/csv",
                )

        with st.container(key="dl_section_07"):
            methods35()

            with st.expander(
                "Measurement coverage and selected records"
            ):
                for field, _, label in list(
                    MEASURES.values()
                )[:3]:
                    known = int(
                        frame[field].notna().sum()
                    )

                    copy(
                        f"{label}: {known:,}/{len(frame):,} "
                        "non-missing measurements "
                        f"({100 * known / len(frame):.2f}% "
                        "coverage); "
                        f"{int(frame[field].eq(0).sum()):,} "
                        "recorded zeros; "
                        f"{len(frame) - known:,} missing."
                    )

                copy(
                    "Totals and label comparisons sum "
                    "available values. An observed total "
                    "can therefore be incomplete when "
                    "measurements are missing. Inspect "
                    "coverage alongside every interpretation; "
                    "zero is not a replacement for "
                    "missing data."
                )

                st.download_button(
                    "Download selected projects",
                    frame.to_csv(index=False),
                    "delivery_selected_projects.csv",
                    "text/csv",
                )

        photo = image_tag(
            asset35(
                "delivery_coastal_footer_v3.png",
                "delivery_coastal_footer_v2.png",
                "progress_coastal_footer.png",
                "cornwall_coast.png",
            ),
            alt=(
                "AI-generated Cornish woodland "
                "and estuary panorama"
            ),
        )

        st.markdown(
            '<section class="dl-footer">'
            + photo
            + '<div class="dl-footer-copy">'
            "<h2>A more wooded,<br>"
            "resilient Cornwall</h2>"
            '<div class="dl-copy">'
            "Continue into the landscape context "
            "around recorded planting."
            "</div>"
            '<a class="dl-button" href="'
            + page_link("Landscape")
            + '" target="_self">'
            "Explore the landscape &nbsp; →"
            "</a></div></section>",
            unsafe_allow_html=True,
        )