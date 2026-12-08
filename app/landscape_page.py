# This file builds the Landscape page. It looks at where planting
# sits in relation to existing woodland and other features such as
# hedgerows, so we can see the landscape around the projects.

from pathlib import Path
from html import escape
from math import cos, sin, pi
import ast
import base64
import hashlib
import json

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from home_page import HOME_STYLE, NAVIGATION, page_link, image_tag
from shared_typography import apply_page_typography


pd.options.mode.string_storage = "python"
pd.options.future.infer_string = False

APP = Path(__file__).resolve().parent
ROOT = APP.parent

IMAGES = {
    "hero": "Cornish woodland valley at dawn-3.png",
    "structural": "landscape_structural_explained.png",
    "functional": "landscape_functional_explained.png",
    "footer": "Golden River Valley from Granite Hillside-1.png",
}

COLOURS = [
    "#24664f",
    "#527fa5",
    "#8765a3",
    "#b48732",
    "#b26e52",
    "#3f9294",
    "#91b269",
]

WOOD = "nearest_nfi_woodland_m"
HAB = "nearest_priority_habitat_m"

GROUPS = [
    "Near both",
    "Woodland only",
    "Habitat only",
    "Neither within threshold",
]

GROUP_COLOURS = [
    COLOURS[0],
    COLOURS[1],
    COLOURS[2],
    COLOURS[4],
]


STYLE = """
<style>
body:has(.st-key-landscape_design)
[data-testid="stMainBlockContainer"] {
    max-width: 1600px !important;
    padding: 28px 32px 44px
        calc(var(--ffc-rail, 210px) + 32px) !important;
}

.st-key-landscape_design {
    color: #153d32;
    font-family: Arial, Helvetica, sans-serif;
}

.st-key-landscape_design .ls-copy,
.st-key-landscape_design [data-testid="stMarkdownContainer"] p {
    width: 100%;
    max-width: none !important;
    font-size: 14px;
    line-height: 1.7;
    color: #687363;
    overflow-wrap: anywhere;
}

.st-key-landscape_design .ls-copy {
    margin: 10px 0 18px;
}

.ls-crumb {
    padding-bottom: 16px;
    border-bottom: 1px solid #dce0d3;
    color: #687363;
    font-size: 13px;
}

.st-key-landscape_design .ls-hero {
    position: relative;
    isolation: isolate;
    display: flex;
    align-items: center;
    min-height: 360px;
    margin: 12px 0 22px;
    overflow: hidden;
}

.st-key-landscape_design .ls-hero > div {
    position: relative;
    z-index: 1;
    width: 62%;
    min-width: 0;
    padding: 24px 0;
}

html body [data-testid="stAppViewContainer"] [data-testid="stMain"]
[data-testid="stMainBlockContainer"]
.st-key-landscape_design .ls-hero h1 {
    font-size: var(
        --ffc-title-size,
        clamp(44px, 5.1vw, 78px)
    ) !important;
    line-height: 1.02 !important;
    letter-spacing: -.065em !important;
    margin: 0 0 24px !important;
}

.st-key-landscape_design .ls-hero .ls-copy {
    max-width: 390px !important;
    margin: 0 !important;
    font: 400 17px/1.65 Arial, Helvetica, sans-serif;
    color: #60695c;
}

.st-key-landscape_design .ls-hero-art {
    position: absolute;
    inset: 0 0 0 auto;
    width: 77%;
    height: 100%;
    object-fit: cover;
    object-position: 65% center;
    z-index: -2;
}

.st-key-landscape_design .ls-hero::after {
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
            rgba(247,246,240,.93) 38%,
            rgba(247,246,240,0) 72%
        ),
        linear-gradient(
            0deg,
            #f7f6f0,
            transparent 24%
        );
}

.ls-totals {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    padding: 22px 0 12px;
}

.ls-totals > div {
    padding: 4px 22px;
    border-left: 1px solid #dce0d3;
}

.ls-totals > div:first-child {
    border: 0;
    padding-left: 0;
}

.ls-totals strong {
    display: block;
    margin-bottom: 10px;
    font-size: clamp(23px, 2.5vw, 36px);
    letter-spacing: -.04em;
    color: #153d32;
}

.ls-totals span {
    display: block;
    font-size: 13px;
    line-height: 1.5;
    color: #687363;
}

.st-key-landscape_design [class*="st-key-ls_section_"] {
    padding: 28px;
    margin-top: 20px;
    background: #f0efe7;
    border: 1px solid #e1e4d7;
    border-radius: 24px;
}

.st-key-landscape_design h2 {
    margin: 10px 0 12px !important;
}

.st-key-landscape_design h3 {
    margin: 14px 0 16px !important;
}

.ls-gauge {
    width: 100%;
    max-width: 310px;
    margin: 12px auto 20px;
}

.ls-gauge img {
    display: block;
    width: 100%;
    height: auto;
}

.ls-scale {
    display: flex;
    justify-content: space-between;
    color: #687363;
    font-size: 12px;
}

.st-key-landscape_design [data-testid="stColumn"] {
    min-width: 0;
    box-sizing: border-box;
}

.st-key-landscape_design .ls-diagram {
    position: static;
    display: block;
    width: 100%;
    max-width: 100%;
    height: clamp(210px, 25vw, 340px);
    object-fit: contain;
    object-position: center;
    padding: 8px;
    margin: 8px auto 18px;
    box-sizing: border-box;
    background: transparent;
    border: 0;
    border-radius: 0;
    box-shadow: none;
}

.st-key-landscape_design [data-testid="stExpander"] {
    border: 1px solid #cdd4c9;
    border-radius: 14px;
    background: #f7f6f0;
}

.st-key-landscape_design
[data-testid="stExpanderDetails"] .ls-copy {
    max-width: none !important;
    width: 100%;
}

.st-key-landscape_design [data-testid="stLatex"] {
    overflow-x: auto;
    padding: 18px 0;
    text-align: center;
}

.st-key-landscape_design iframe {
    border-radius: 16px;
}

.ls-chart-legend {
    display: flex;
    flex-wrap: wrap;
    gap: 10px 20px;
    margin: 8px 0 20px;
    font: 14px/1.5 Arial, Helvetica, sans-serif;
    color: #354c42;
}

.ls-chart-legend span {
    display: inline-flex;
    align-items: center;
    gap: 8px;
}

.ls-chart-legend i {
    width: 12px;
    height: 12px;
    border-radius: 50%;
    display: inline-block;
    flex: none;
}

.ls-why {
    display: flex;
    align-items: center;
    gap: 24px;
    padding: 24px 28px;
    margin: 24px 0 8px;
    background: #e3ece5;
    border-radius: 16px;
}

.ls-why svg {
    width: 100px;
    min-width: 80px;
    color: #59837a;
}

.ls-why h3 {
    margin-top: 0 !important;
}

.ls-footer {
    position: relative;
    isolation: isolate;
    min-height: 300px;
    overflow: hidden;
    border-radius: 24px;
    margin-top: 30px;
    display: flex;
    align-items: center;
}

.ls-footer > img {
    position: absolute;
    z-index: -2;
    inset: 0;
    width: 100%;
    height: 100%;
    object-fit: cover;
}

.ls-footer::before {
    content: "";
    position: absolute;
    z-index: -1;
    inset: 0;
    background: linear-gradient(
        90deg,
        rgba(14,45,35,.91),
        rgba(14,45,35,.57) 54%,
        rgba(14,45,35,.12)
    );
}

.ls-footer-copy {
    position: relative;
    padding: 32px;
    max-width: 700px;
}

html body [data-testid="stAppViewContainer"] [data-testid="stMain"]
[data-testid="stMainBlockContainer"]
.st-key-landscape_design .ls-footer h2 {
    color: #fff !important;
    -webkit-text-fill-color: #fff !important;
}

.st-key-landscape_design .ls-footer .ls-copy {
    color: #f7f6f0 !important;
}

.ls-links {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    margin-top: 20px;
}

.ls-links a {
    background: #cddd79;
    color: #153d32 !important;
    padding: 10px 16px;
    border-radius: 40px;
    font-size: 13px;
    text-decoration: none;
    font-weight: 700;
}

.ls-links a:hover {
    background: #e0ed9c;
}

@media (max-width: 900px) {
    .st-key-landscape_design .ls-hero > div {
        width: 85%;
    }

    .st-key-landscape_design .ls-hero-art {
        width: 100%;
        opacity: .65;
    }

    .ls-totals {
        grid-template-columns: repeat(2, minmax(0, 1fr));
        row-gap: 24px;
    }

    .ls-totals > div:nth-child(3) {
        border-left: 0;
        padding-left: 0;
    }
}

@media (max-width: 850px) {
    .st-key-landscape_design [data-testid="stHorizontalBlock"] {
        flex-direction: column;
    }

    .st-key-landscape_design [data-testid="stColumn"] {
        width: 100% !important;
        flex: 1 1 100% !important;
    }

    .st-key-landscape_design .ls-diagram {
        height: 320px;
    }

    .ls-why {
        padding: 20px;
    }

    .ls-why svg {
        display: none;
    }
}

@media (max-width: 600px) {
    body:has(.st-key-landscape_design)
    [data-testid="stMainBlockContainer"] {
        padding: 20px 18px 32px !important;
    }

    .st-key-landscape_design .ls-hero {
        min-height: 340px;
    }

    .st-key-landscape_design .ls-hero > div {
        width: 100%;
    }

    .st-key-landscape_design .ls-hero .ls-copy {
        max-width: 90% !important;
        font-size: 16px;
    }

    .st-key-landscape_design [class*="st-key-ls_section_"] {
        padding: 18px;
        border-radius: 18px;
    }

    .st-key-landscape_design .ls-diagram {
        height: 240px;
        padding: 4px;
    }

    .ls-footer-copy {
        padding: 22px;
    }
}
</style>
"""


def copy(text):
    st.markdown(
        '<div class="ls-copy">'
        + escape(str(text))
        + "</div>",
        unsafe_allow_html=True,
    )


def title(number, heading, text):
    st.markdown(
        '<div class="pg-kicker">'
        + number
        + " · LANDSCAPE EVIDENCE</div><h2>"
        + escape(heading)
        + "</h2>",
        unsafe_allow_html=True,
    )
    copy(text)


def picture(name, css=""):
    path = APP / "assets" / "images" / IMAGES[name]

    return image_tag(
        path if path.is_file() else None,
        alt="Illustrative landscape: " + name,
        css_class=css,
        lazy=name != "hero",
    )


def types_of(value):
    if isinstance(value, str):
        text = value.strip()

        if text.startswith("["):
            try:
                value = ast.literal_eval(text)
            except (ValueError, SyntaxError):
                value = [text]
        else:
            value = [text]

    if not isinstance(value, (list, tuple, set, np.ndarray)):
        return ["Not recorded"]

    return sorted({
        str(item).strip()
        for item in value
        if str(item).strip()
    }) or ["Not recorded"]


def is_agroforestry(types):
    return any(
        any(
            word in str(label).casefold()
            for word in ("agroforest", "wood pasture", "parkland")
        )
        for label in types_of(types)
    )


def valid_measure(data, column):
    if column not in data:
        return pd.Series(
            np.nan,
            index=data.index,
            dtype=float,
        )

    values = pd.to_numeric(
        data[column],
        errors="coerce",
    ).astype(float)

    return values.where(
        values.ge(0) & np.isfinite(values)
    )


def prepare(mapped):
    data = mapped.copy().reset_index(drop=True)

    if "planting_number" not in data:
        raise ValueError(
            "Landscape needs planting_number "
            "from load_map_projects()."
        )

    data["planting_number"] = data["planting_number"].map(
        lambda value: str(value).strip()
        if pd.notna(value)
        else ""
    )

    if (
        data.planting_number.eq("").any()
        or data.planting_number.duplicated().any()
    ):
        raise ValueError(
            "Mapped projects must have unique, "
            "non-empty planting_number values."
        )

    data["_wood"] = valid_measure(data, WOOD)
    data["_hab"] = valid_measure(data, HAB)
    data["_hedge"] = valid_measure(
        data,
        "hedgerow_planted_m",
    )

    if "planting_types" in data:
        data["_types"] = data["planting_types"].map(types_of)
    else:
        data["_types"] = [
            ["Not recorded"] for _ in range(len(data))
        ]

    year = next(
        (
            field
            for field in ("planting_year", "Planting Year")
            if field in data
        ),
        None,
    )

    data["_year"] = (
        pd.to_numeric(data[year], errors="coerce")
        if year
        else np.nan
    )

    data["_year"] = data["_year"].where(
        np.isfinite(data["_year"])
        & data["_year"].mod(1).eq(0)
    )

    return data


def context(data, radius=500):
    known = (
        data["_wood"].notna()
        & data["_hab"].notna()
    )

    near_wood = data["_wood"].le(radius)
    near_hab = data["_hab"].le(radius)

    eligible = data.loc[known].copy()

    eligible["_group"] = np.select(
        [
            near_wood[known] & near_hab[known],
            near_wood[known],
            near_hab[known],
        ],
        GROUPS[:3],
        default=GROUPS[3],
    )

    numerator = int(
        (near_wood & near_hab & known).sum()
    )

    return eligible, numerator, int(known.sum())


def proximity_gauge(share, radius=500):
    angle = pi * (1 - float(share) / 100)

    x = 108 + 72 * cos(angle)
    y = 112 - 72 * sin(angle)

    svg = f"""
    <svg xmlns="http://www.w3.org/2000/svg"
         viewBox="0 0 216 166">
        <defs>
            <linearGradient id="g"
                gradientUnits="userSpaceOnUse"
                x1="18" y1="0" x2="198" y2="0">
                <stop offset="0%" stop-color="#b65754"/>
                <stop offset="28%" stop-color="#d5a15b"/>
                <stop offset="52%" stop-color="#d6c47b"/>
                <stop offset="75%" stop-color="#92b577"/>
                <stop offset="100%" stop-color="#397c54"/>
            </linearGradient>
        </defs>

        <path d="M18 112 A90 90 0 0 1 198 112"
              fill="none"
              stroke="url(#g)"
              stroke-width="19"/>

        <line x1="108" y1="112"
              x2="{x:.2f}" y2="{y:.2f}"
              stroke="#153d32"
              stroke-width="4"
              stroke-linecap="round"/>

        <circle cx="108" cy="112"
                r="7" fill="#153d32"/>

        <text x="108" y="153"
              text-anchor="middle"
              font-family="Arial,Helvetica,sans-serif"
              font-size="27"
              font-weight="700"
              fill="#153d32">{share:.2f}%</text>
    </svg>
    """

    encoded = base64.b64encode(
        svg.encode()
    ).decode()

    st.markdown(
        '<div class="ls-gauge">'
        '<img src="data:image/svg+xml;base64,'
        + encoded
        + '" alt="'
        + f"{share:.2f}% within {radius:,} m of both mapped features"
        + '">'
        '<div class="ls-scale">'
        "<span>Lower share</span>"
        "<span>Higher share</span>"
        "</div></div>",
        unsafe_allow_html=True,
    )


def finish(fig, y=None, height=440):
    fig.update_layout(
        template="none",
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="Arial,Helvetica,sans-serif",
            size=15,
            color="#354c42",
        ),
        colorway=COLOURS,
        showlegend=False,
        margin=dict(l=30, r=40, t=25, b=65),
        hoverlabel=dict(
            bgcolor="#f7f6f0",
            font=dict(
                size=15,
                color="#153d32",
            ),
        ),
    )

    fig.update_xaxes(
        automargin=True,
        zeroline=False,
        title_standoff=20,
        tickfont=dict(
            size=14,
            color="#354c42",
        ),
        title_font=dict(
            size=16,
            color="#153d32",
        ),
        gridcolor="#dce0d3",
    )

    fig.update_yaxes(
        automargin=True,
        zeroline=False,
        title_text=y,
        title_standoff=20,
        tickfont=dict(
            size=14,
            color="#354c42",
        ),
        title_font=dict(
            size=16,
            color="#153d32",
        ),
        gridcolor="#dce0d3",
    )

    return fig


def chart_legend(items):
    st.markdown(
        '<div class="ls-chart-legend">'
        + "".join(
            '<span><i style="background:'
            + colour
            + '"></i>'
            + escape(label)
            + "</span>"
            for label, colour in items
        )
        + "</div>",
        unsafe_allow_html=True,
    )


def draw(fig, key):
    st.plotly_chart(
        fig,
        width="stretch",
        key=key,
        theme=None,
        config={"displayModeBar": False},
    )


def distance_bands(data):
    edges = [
        0, 50, 100, 250, 500,
        1000, 2500, 5000, np.inf,
    ]

    labels = [
        "Below 50",
        "50–100",
        "100–250",
        "250–500",
        "500–1,000",
        "1,000–2,500",
        "2,500–5,000",
        "5,000+",
    ]

    fig = go.Figure()

    for field, name, colour in [
        ("_wood", "Woodland", COLOURS[0]),
        ("_hab", "Priority habitat", COLOURS[2]),
    ]:
        counts, _ = np.histogram(
            data[field].dropna(),
            bins=edges,
        )

        fig.add_bar(
            x=counts.tolist(),
            y=labels,
            orientation="h",
            name=name,
            marker_color=colour,
            hovertemplate=(
                name
                + "<br>%{y} m: %{x:,} projects"
                "<extra></extra>"
            ),
        )

    finish(fig, "Distance band (m)", 470)

    fig.update_layout(
        barmode="group",
        bargap=.25,
    )

    fig.update_xaxes(title="Projects")

    fig.update_yaxes(
        autorange="reversed",
        showgrid=False,
    )

    return fig


def group_summary(data, field, radius):
    rows = []

    for name, part in data.groupby(field, sort=False):
        _, near, known = context(part, radius)

        rows.append({
            "Group": str(name),
            "Projects": len(part),
            "Eligible": known,
            "Near both": near,
            "Share (%)": (
                100 * near / known
                if known
                else np.nan
            ),
        })

    return pd.DataFrame(
        rows,
        columns=[
            "Group",
            "Projects",
            "Eligible",
            "Near both",
            "Share (%)",
        ],
    )


@st.cache_data(show_spinner=False)
def woodland_display_layer(path, stamp):
    return json.loads(
        Path(path).read_text(encoding="utf-8")
    )


def map_points(data):
    if not {"latitude", "longitude"}.issubset(data.columns):
        return data.iloc[0:0].copy()

    lat = pd.to_numeric(
        data.latitude,
        errors="coerce",
    )

    lon = pd.to_numeric(
        data.longitude,
        errors="coerce",
    )

    good = (
        np.isfinite(lat)
        & np.isfinite(lon)
        & lat.between(-90, 90)
        & lon.between(-180, 180)
    )

    points = data.loc[good].copy()
    points["latitude"] = lat[good]
    points["longitude"] = lon[good]

    return points


def map_groups(data, radius):
    eligible, _, _ = context(data, radius)

    groups = pd.Series(
        "Distance incomplete",
        index=data.index,
    )

    groups.loc[eligible.index] = eligible["_group"]

    return groups


def build_map(
    points,
    radius,
    show_woodland=False,
    focus="All selected projects",
):
    import folium
    from folium.plugins import MarkerCluster

    # Use OpenStreetMap instead of the CARTO basemap.
    m = folium.Map(
        location=[50.35, -4.85],
        zoom_start=8,
        tiles="OpenStreetMap",
        zoom_control="topright",
        prefer_canvas=True,
    )

    layer = (
        ROOT
        / "data/processed/app/layers"
        / "existing_nfi_woodland.geojson"
    )

    if show_woodland and layer.is_file():
        document = woodland_display_layer(
            str(layer),
            layer.stat().st_mtime_ns,
        )

        folium.GeoJson(
            document,
            name="Existing NFI woodland",
            style_function=lambda feature: dict(
                color="#567a5d",
                weight=.4,
                fillColor="#91b269",
                fillOpacity=.12,
            ),
        ).add_to(m)

    palette = dict(zip(GROUPS, GROUP_COLOURS))
    palette["Distance incomplete"] = COLOURS[5]

    groups = map_groups(points, radius)

    cluster = MarkerCluster(
        name="Project locations",
        options={
            "spiderfyOnMaxZoom": True,
            "showCoverageOnHover": False,
            "maxClusterRadius": 28,
        },
    ).add_to(m)

    def distance(value):
        if pd.isna(value):
            return "Not recorded"
        return f"{value:,.0f} m"

    for index, row in points.iterrows():
        group = groups.loc[index]

        popup = (
            '<div style="font:14px/1.7 Arial;min-width:210px">'
            "<b>"
            + escape(row.planting_number)
            + "</b><br>"
            + escape(", ".join(row["_types"]))
            + "<hr>Woodland: "
            + distance(row["_wood"])
            + "<br>Priority habitat: "
            + distance(row["_hab"])
            + "<br><b>"
            + group
            + "</b><br>Threshold: "
            + f"{radius:,} m"
            + "</div>"
        )

        folium.CircleMarker(
            [row.latitude, row.longitude],
            radius=7,
            color="#fff",
            weight=1.6,
            fill=True,
            fill_color=palette[group],
            fill_opacity=.95,
            tooltip=(
                escape(row.planting_number)
                + " · "
                + group
            ),
            popup=folium.Popup(
                popup,
                max_width=300,
            ),
        ).add_to(cluster)

    selected = points.loc[
        points.planting_number.eq(focus)
    ]

    if len(selected):
        row = selected.iloc[0]

        m.location = [
            row.latitude,
            row.longitude,
        ]

        m.options["zoom"] = 14

        folium.CircleMarker(
            [row.latitude, row.longitude],
            radius=13,
            color="#153d32",
            weight=3,
            fill=False,
            tooltip="Selected project",
        ).add_to(m)

    else:
        m.fit_bounds(
            [
                [
                    points.latitude.min(),
                    points.longitude.min(),
                ],
                [
                    points.latitude.max(),
                    points.longitude.max(),
                ],
            ],
            padding=(35, 35),
            max_zoom=10,
        )

    folium.LayerControl(
        collapsed=True
    ).add_to(m)

    return m


def landscape_map(
    data,
    radius,
    show_woodland,
    focus,
):
    from streamlit_folium import st_folium

    points = map_points(data)

    if points.empty:
        st.info(
            "No valid map locations match this selection. "
            "Distance charts still use available recorded measurements."
        )
        return

    m = build_map(
        points,
        radius,
        show_woodland,
        focus,
    )

    signature = (
        points[
            [
                "planting_number",
                "latitude",
                "longitude",
                "_wood",
                "_hab",
            ]
        ].to_csv(index=False)
        + str((radius, show_woodland, focus))
    )

    key = hashlib.sha256(
        signature.encode()
    ).hexdigest()[:14]

    st_folium(
        m,
        height=530,
        use_container_width=True,
        returned_objects=[],
        key="ls_map_" + key,
    )

    counts = map_groups(
        points,
        radius,
    ).value_counts()

    items = [
        (
            f"{group} ({int(counts.get(group, 0)):,})",
            colour,
        )
        for group, colour in zip(
            GROUPS,
            GROUP_COLOURS,
        )
    ]

    if counts.get("Distance incomplete", 0):
        items.append((
            "Distance incomplete "
            f"({int(counts['Distance incomplete']):,})",
            COLOURS[5],
        ))

    chart_legend(items)

    copy(
        f"{len(points):,} locations shown; "
        f"{len(data) - len(points):,} selected records "
        "have no usable coordinates. "
        "Numbered clusters count nearby points: "
        "zoom or click to separate them. "
        "Click a point for its recorded distances. "
        f"Colours use the {radius:,} m threshold. "
        "Woodland outlines are display context, "
        "not planting footprints; priority habitat "
        "polygons and hedge lines are not shown."
    )


def methods():
    with st.expander(
        "How the indicator and graphs are calculated"
    ):
        st.latex(
            r"\text{Proximity share}="
            r"\frac{\text{Projects within the threshold of both features}}"
            r"{\text{Projects with both distances recorded}}"
            r"\times100\%"
        )

        copy(
            "The denominator excludes projects missing either distance. "
            "The numerator requires both recorded distances to be no "
            "greater than the chosen threshold. The default 500 m "
            "reproduces the previous indicator. Zero distance is valid "
            "and can indicate a point within or on a mapped polygon. "
            "No eligible projects means an unavailable percentage, "
            "not zero percent."
        )

        st.latex(
            r"d(\mathbf{x},H)="
            r"\min_{\mathbf{h}\in H}"
            r"\lVert\mathbf{x}-\mathbf{h}\rVert_2"
        )

        copy(
            "Straight-line distance is the shortest Euclidean separation "
            "between a project point and a mapped feature. This page "
            "reuses your prepared distance fields; it does not "
            "recalculate distances from simplified display polygons. "
            "The measures describe location, not travel routes, "
            "access or the size of the planting footprint."
        )

        st.latex(
            r"F(r)="
            r"\frac{\text{Recorded distances no greater than }r}"
            r"{\text{Non-missing distances}}\times100\%"
        )

        copy(
            "The cumulative distance curves show the share at or below "
            "each displayed distance. Woodland and habitat curves each "
            "use their own non-missing measurements; the combined-threshold "
            "curve uses only projects with both distances recorded. "
            "Distance bands include the lower boundary and stop before "
            "the upper boundary. Thresholds and bands are display "
            "choices, not ecological standards."
        )

        copy(
            "Group shares use the same complete-distance rule within "
            "each group. Planting labels can overlap: a project with "
            "several labels appears in several type groups. Catchment "
            "and community names are used only when present in the "
            "prepared project records. These comparisons do not "
            "establish causation or a project effect."
        )

    with st.expander(
        "Data coverage and interpretation"
    ):
        copy(
            "This page measures proximity to woodland and priority "
            "habitat. It does not calculate habitat networks, "
            "hedgerow corridors or movement by species."
        )

        copy(
            "The Landscape analysis uses mapped projects, preserving "
            "the scope of the old page. Projects without usable "
            "coordinates remain part of delivery reporting elsewhere. "
            "Missing, negative or non-finite distances are excluded "
            "from distance-based denominators; genuine zeros remain. "
            "No distance or category is filled with an invented value."
        )

        copy(
            "Near woodland and near priority habitat are proximity "
            "indicators. They do not show that habitats are connected, "
            "that species move between them, or that planting improved "
            "habitat quality. Hedgerow lengths and agroforestry labels "
            "describe recorded project attributes; they are not mapped "
            "corridors or verified land-cover boundaries. The "
            "illustrations and hypothetical arrows are explanatory artwork."
        )


def landscape(all_projects, mapped):
    st.html(HOME_STYLE + STYLE)
    apply_page_typography()

    links = "".join(
        '<a class="ffc-nav'
        + (
            " ffc-active"
            if page == "Landscape"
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

    with st.container(key="landscape_design"):
        st.markdown(
            '<div class="ls-crumb">'
            "Forest for Cornwall &nbsp; › &nbsp; Landscape"
            "</div>"
            '<section class="ls-hero"><div>'
            '<div class="pg-kicker">'
            "TREES. PEOPLE. THRIVING PLACES"
            "</div>"
            "<h1>Understand<br>the landscape<br>"
            "around planting</h1>"
            '<div class="ls-copy">'
            "Explore how project locations relate to existing woodland "
            "and mapped priority habitat. Distances describe proximity; "
            "they do not show how wildlife moves."
            "</div></div>"
            + picture("hero", "ls-hero-art")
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
                "No mapped projects are available "
                "for Landscape analysis."
            )
            return

        overview = st.container()

        with st.expander(
            "Choose the records and distance threshold"
        ):
            view = st.radio(
                "Project view",
                [
                    "All mapped projects",
                    "Hedgerow records",
                    "Agroforestry records",
                ],
                horizontal=True,
                key="ls_view",
            )

            labels = sorted({
                label
                for row in data["_types"]
                for label in row
            })

            selected_types = st.multiselect(
                "Recorded planting labels",
                labels,
                key="ls_types",
            )

            years = sorted(
                data["_year"]
                .dropna()
                .astype(int)
                .unique()
                .tolist()
            )

            if years:
                selected_years = st.multiselect(
                    "Planting years",
                    years,
                    default=years,
                    key="ls_years",
                )

                undated = st.checkbox(
                    "Include undated projects",
                    True,
                    key="ls_undated",
                )

            radius = st.select_slider(
                "Proximity threshold (m)",
                options=[
                    100, 250, 500, 1000, 2500
                ],
                value=500,
                key="ls_radius",
            )

            copy(
                "Empty planting-label selection includes every label. "
                "Multiple selected labels use any-match. The threshold "
                "changes proximity comparisons; it is not a validated "
                "ecological connectivity standard."
            )

        shown = data.copy()

        if view == "Hedgerow records":
            shown = shown.loc[
                shown["_hedge"].gt(0)
            ]

        elif view == "Agroforestry records":
            shown = shown.loc[
                shown["_types"].map(is_agroforestry)
            ]

        if selected_types:
            shown = shown.loc[
                shown["_types"].map(
                    lambda values: bool(
                        set(values) & set(selected_types)
                    )
                )
            ]

        if years:
            shown = shown.loc[
                shown["_year"].isin(selected_years)
                | (
                    shown["_year"].isna()
                    & undated
                )
            ]

        if shown.empty:
            with overview:
                st.info(
                    "No projects match this selection."
                )
            return

        eligible, numerator, denominator = context(
            shown,
            radius,
        )

        with overview:
            stats = [
                (
                    "Mapped projects in this view",
                    f"{len(shown):,}",
                ),
                (
                    "Median distance to woodland",
                    (
                        f"{shown['_wood'].median():,.0f} m"
                        if shown["_wood"].notna().any()
                        else "Not available"
                    ),
                ),
                (
                    "Median distance to priority habitat",
                    (
                        f"{shown['_hab'].median():,.0f} m"
                        if shown["_hab"].notna().any()
                        else "Not available"
                    ),
                ),
                (
                    "Both distances recorded",
                    f"{denominator:,}",
                ),
            ]

            st.markdown(
                '<div class="ls-totals">'
                + "".join(
                    "<div><strong>"
                    + value
                    + "</strong><span>"
                    + label
                    + "</span></div>"
                    for label, value in stats
                )
                + "</div>",
                unsafe_allow_html=True,
            )

            copy(
                f"{len(shown):,} selected mapped projects "
                f"from {len(data):,} available. "
                "Headline delivery reporting contains "
                f"{len(all_projects):,} records. "
                "Landscape percentages use the eligible "
                "records stated beside each graph."
            )

        with st.container(key="ls_section_map"):
            title(
                "01",
                "Explore the mapped context",
                "Project colours describe proximity to woodland "
                "and priority habitat. The filters above apply "
                "to the map and every comparison below.",
            )

            points = map_points(shown)
            controls = st.columns([2, 1])

            focus = controls[0].selectbox(
                "Find a selected project",
                ["All selected projects"]
                + sorted(
                    points.planting_number.tolist()
                ),
                key="ls_map_focus",
            )

            layer = (
                ROOT
                / "data/processed/app/layers"
                / "existing_nfi_woodland.geojson"
            )

            show_woodland = controls[1].checkbox(
                "Show NFI woodland outlines",
                False,
                disabled=not layer.is_file(),
                key="ls_woodland_layer",
            )

            landscape_map(
                shown,
                radius,
                show_woodland,
                focus,
            )

        st.markdown(
            '<div class="ls-why"><div>'
            "<h3>Why this matters</h3>"
            '<div class="ls-copy">'
            "Nearby woodland, hedgerows and other habitats provide "
            "useful context when considering where trees may add "
            "to existing habitat. Distance is a starting point: "
            "habitat quality, barriers and the needs of particular "
            "species also matter."
            "</div></div>"
            '<svg viewBox="0 0 100 100" fill="none" '
            'stroke="currentColor" stroke-width="2" '
            'aria-hidden="true">'
            '<path d="M5 80Q45 55 95 75'
            "M10 88Q55 72 94 86"
            "M28 72V44"
            "M18 57L28 45L38 57"
            "M18 45L28 29L38 45"
            "M62 65V25"
            "M50 49L62 34L74 49"
            "M52 34L62 17L72 34"
            "M75 89L87 80"
            "M50 86L65 76"
            'M30 84L45 75"/>'
            "</svg></div>",
            unsafe_allow_html=True,
        )

        with st.container(key="ls_section_01"):
            title(
                "02",
                "Connectivity indicator",
                "The familiar gauge, with its original proximity "
                "definition and an explicit denominator. "
                "The default threshold remains 500 m.",
            )

            a, b = st.columns(
                [1, 1.45],
                gap="large",
            )

            with a:
                if denominator:
                    proximity_gauge(
                        100 * numerator / denominator,
                        radius,
                    )

                    copy(
                        f"{numerator:,} of {denominator:,} projects "
                        "with both distances recorded are within "
                        f"{radius:,} m of both mapped features."
                    )

                else:
                    st.info(
                        "No selected projects have "
                        "both distances recorded."
                    )

                copy(
                    f"{len(shown) - denominator:,} selected projects "
                    "lack at least one valid distance and are outside "
                    "this percentage. Lower and higher share are "
                    "descriptive, not ecological quality scores."
                )

            with b:
                st.markdown(
                    "<h3>How the share changes with distance</h3>",
                    unsafe_allow_html=True,
                )

                if denominator:
                    thresholds = [
                        0, 50, 100, 250, 500,
                        750, 1000, 1500, 2500, 5000,
                    ]

                    shares = [
                        100
                        * int(
                            (
                                eligible["_wood"].le(distance)
                                & eligible["_hab"].le(distance)
                            ).sum()
                        )
                        / denominator
                        for distance in thresholds
                    ]

                    fig = go.Figure(
                        go.Scatter(
                            x=thresholds,
                            y=shares,
                            mode="lines+markers",
                            line=dict(
                                color=COLOURS[5],
                                width=3,
                            ),
                            marker=dict(size=6),
                            hovertemplate=(
                                "%{x:,} m<br>"
                                "%{y:.2f}% near both"
                                "<extra></extra>"
                            ),
                        )
                    )

                    finish(
                        fig,
                        "Eligible projects (%)",
                        300,
                    )

                    fig.update_yaxes(
                        range=[0, 100],
                        ticksuffix="%",
                    )

                    fig.update_xaxes(
                        title="Threshold (m)"
                    )

                    fig.add_vline(
                        x=radius,
                        line_dash="dot",
                        line_color=COLOURS[3],
                    )

                    draw(fig, "ls_sensitivity")

                copy(
                    "This curve uses the same complete-distance "
                    "denominator throughout. A larger threshold "
                    "can include more projects; that does not "
                    "demonstrate better ecological connectivity."
                )

        with st.container(key="ls_section_02"):
            title(
                "03",
                "How near are projects to mapped features",
                "Compare the distribution of prepared distances "
                "and the share within each displayed distance.",
            )

            a, b = st.columns(
                2,
                gap="large",
            )

            with a:
                st.markdown(
                    "<h3>Distance distribution</h3>",
                    unsafe_allow_html=True,
                )

                draw(
                    distance_bands(shown),
                    "ls_bands",
                )

                chart_legend([
                    ("Woodland", COLOURS[0]),
                    ("Priority habitat", COLOURS[2]),
                ])

                copy(
                    "Each series uses its available distances. "
                    "The upper boundary belongs to the next band; "
                    "the last band includes 5,000 m and above."
                )

            with b:
                st.markdown(
                    "<h3>Share within each distance</h3>",
                    unsafe_allow_html=True,
                )

                fig = go.Figure()

                thresholds = [
                    0, 50, 100, 250,
                    500, 1000, 2500, 5000,
                ]

                for field, name, colour in [
                    ("_wood", "Woodland", COLOURS[0]),
                    ("_hab", "Priority habitat", COLOURS[2]),
                ]:
                    values = shown[field].dropna()

                    if len(values):
                        fig.add_scatter(
                            x=thresholds,
                            y=[
                                100 * values.le(distance).mean()
                                for distance in thresholds
                            ],
                            name=name,
                            mode="lines+markers",
                            line=dict(
                                color=colour,
                                width=2.5,
                            ),
                            hovertemplate=(
                                name
                                + "<br>%{x:,} m: %{y:.2f}%"
                                "<extra></extra>"
                            ),
                        )

                finish(
                    fig,
                    "Recorded distances (%)",
                    470,
                )

                fig.update_xaxes(
                    title="Distance (m)"
                )

                fig.update_yaxes(
                    range=[0, 100],
                    ticksuffix="%",
                )

                draw(fig, "ls_cdf")

                chart_legend([
                    ("Woodland", COLOURS[0]),
                    ("Priority habitat", COLOURS[2]),
                ])

                copy(
                    "Woodland: "
                    f"{shown['_wood'].notna().sum():,} valid distances. "
                    "Priority habitat: "
                    f"{shown['_hab'].notna().sum():,}. "
                    "Different coverage can affect comparisons."
                )

        with st.container(key="ls_section_03"):
            title(
                "04",
                "Read woodland and habitat together",
                "The four groups below are mutually exclusive "
                "among projects with both distances recorded, "
                f"using the {radius:,} m threshold.",
            )

            if denominator:
                a, b = st.columns(
                    2,
                    gap="large",
                )

                with a:
                    counts = (
                        eligible["_group"]
                        .value_counts()
                        .reindex(
                            GROUPS,
                            fill_value=0,
                        )
                    )

                    fig = go.Figure(
                        go.Bar(
                            x=counts.tolist(),
                            y=GROUPS,
                            orientation="h",
                            marker_color=GROUP_COLOURS,
                            text=[
                                f"{count:,} · "
                                f"{100 * count / denominator:.2f}%"
                                for count in counts
                            ],
                            textposition="outside",
                            cliponaxis=False,
                            hovertemplate=(
                                "%{y}<br>%{x:,} projects"
                                "<extra></extra>"
                            ),
                        )
                    )

                    finish(fig, height=350)

                    fig.update_yaxes(
                        autorange="reversed",
                        showgrid=False,
                    )

                    fig.update_xaxes(
                        title="Eligible projects",
                        range=[
                            0,
                            max(counts.max(), 1) * 1.45,
                        ],
                        showgrid=True,
                        gridcolor="#dce0d3",
                    )

                    draw(
                        fig,
                        "ls_joint_groups",
                    )

                with b:
                    fig = go.Figure()

                    for group, colour in zip(
                        GROUPS,
                        GROUP_COLOURS,
                    ):
                        part = eligible.loc[
                            eligible["_group"].eq(group)
                        ]

                        if len(part):
                            fig.add_scatter(
                                x=part["_wood"].tolist(),
                                y=part["_hab"].tolist(),
                                name=group,
                                mode="markers",
                                marker=dict(
                                    color=colour,
                                    size=7,
                                    opacity=.7,
                                ),
                                customdata=(
                                    part.planting_number.tolist()
                                ),
                                hovertemplate=(
                                    "%{customdata}<br>"
                                    "Woodland: %{x:,.0f} m<br>"
                                    "Habitat: %{y:,.0f} m"
                                    "<extra></extra>"
                                ),
                            )

                    finish(
                        fig,
                        "Priority habitat (m)",
                        430,
                    )

                    fig.update_xaxes(
                        title="Nearest woodland (m)"
                    )

                    fig.add_vline(
                        x=radius,
                        line_dash="dot",
                        line_color=COLOURS[3],
                    )

                    fig.add_hline(
                        y=radius,
                        line_dash="dot",
                        line_color=COLOURS[3],
                    )

                    draw(
                        fig,
                        "ls_scatter",
                    )

                    chart_legend(
                        list(zip(
                            GROUPS,
                            GROUP_COLOURS,
                        ))
                    )

                copy(
                    "A point near one feature can still be distant "
                    "from the other. Missing distances are excluded "
                    "from both graphs; distant points remain visible "
                    "rather than being removed as outliers."
                )

            else:
                copy(
                    "Both distances are required "
                    "for these comparisons."
                )

        with st.container(key="ls_section_04"):
            title(
                "05",
                "Compare landscape context between groups",
                "Compare eligible-project counts or within-group "
                "shares. These describe the selected records "
                "and available assignments.",
            )

            columns = {
                "Planting labels": "_type_group"
            }

            candidates_by_label = [
                (
                    "Management catchments",
                    (
                        "management_label",
                        "management_name",
                        "management_catchment_name",
                    ),
                ),
                (
                    "Operational catchments",
                    (
                        "operational_label",
                        "operational_name",
                        "operational_catchment_name",
                    ),
                ),
                (
                    "River waterbodies",
                    (
                        "river_waterbody_label",
                        "river_waterbody_name",
                    ),
                ),
                (
                    "Community areas",
                    (
                        "LSOA21NM",
                        "lsoa_name",
                    ),
                ),
            ]

            for label, candidates in candidates_by_label:
                field = next(
                    (
                        candidate
                        for candidate in candidates
                        if candidate in shown
                    ),
                    None,
                )

                if field:
                    columns[label] = field

            controls = st.columns(2)

            group = controls[0].selectbox(
                "Group projects by",
                list(columns),
                key="ls_group",
            )

            metric = controls[1].radio(
                "Compare",
                ["Near both", "Share (%)"],
                horizontal=True,
                key="ls_group_metric",
            )

            work = shown.copy()
            field = columns[group]

            if field == "_type_group":
                work = work.explode(
                    "_types"
                ).rename(
                    columns={"_types": field}
                )

            else:
                work[field] = (
                    work[field]
                    .fillna("")
                    .map(
                        lambda value:
                        str(value).strip()
                        or "Not recorded"
                    )
                )

            summary = group_summary(
                work,
                field,
                radius,
            )

            ranked = (
                summary.loc[
                    summary.Eligible.gt(0)
                ]
                .nlargest(10, "Eligible")
                .sort_values(metric)
            )

            if len(ranked):
                fig = go.Figure(
                    go.Bar(
                        x=ranked[metric].tolist(),
                        y=ranked.Group.tolist(),
                        orientation="h",
                        marker_color=[
                            COLOURS[index % len(COLOURS)]
                            for index in range(len(ranked))
                        ],
                        text=[
                            (
                                f"{value:.2f}%"
                                if metric == "Share (%)"
                                else f"{value:,.0f}"
                            )
                            for value in ranked[metric]
                        ],
                        textposition="outside",
                        cliponaxis=False,
                        customdata=ranked[
                            ["Near both", "Eligible"]
                        ].to_numpy(),
                        hovertemplate=(
                            "%{y}<br>"
                            "%{customdata[0]:,} near both / "
                            "%{customdata[1]:,} eligible"
                            "<extra></extra>"
                        ),
                    )
                )

                finish(
                    fig,
                    height=max(
                        300,
                        38 * len(ranked) + 90,
                    ),
                )

                fig.update_yaxes(
                    showgrid=False
                )

                fig.update_xaxes(
                    title=metric,
                    range=(
                        [0, 130]
                        if metric == "Share (%)"
                        else [
                            0,
                            max(
                                ranked[metric].max(),
                                1,
                            ) * 1.25,
                        ]
                    ),
                )

                draw(
                    fig,
                    "ls_group_chart",
                )

            else:
                copy(
                    "No group has both distance "
                    "measurements available."
                )

            copy(
                "The ten groups with the largest eligible denominators "
                "are shown. Planting-label groups overlap; their counts "
                "must not be added together. Not recorded means the group "
                "label is unavailable, not a named geographic area."
            )

            st.download_button(
                "Download all group comparisons",
                summary.to_csv(index=False),
                "landscape_group_comparison.csv",
                "text/csv",
            )

        with st.container(key="ls_section_05"):
            title(
                "06",
                "Structural and functional connectivity",
                "Habitat arrangement and movement are related questions, "
                "but they need different evidence. These illustrations "
                "explain the distinction; neither is a measured map "
                "or a project result.",
            )

            a, b = st.columns(
                2,
                gap="large",
            )

            with a:
                st.markdown(
                    "<h3>Structural: physical arrangement</h3>",
                    unsafe_allow_html=True,
                )

                st.markdown(
                    picture(
                        "structural",
                        "ls-diagram",
                    ),
                    unsafe_allow_html=True,
                )

                copy(
                    "Structural connectivity describes the physical "
                    "arrangement of habitat: the size and spacing "
                    "of woodland patches, the continuity of hedgerows, "
                    "and the gaps between them. Look for connected "
                    "features and breaks in the illustration. "
                    "The proximity indicator above adds distance "
                    "context, but does not calculate a complete "
                    "habitat network."
                )

            with b:
                st.markdown(
                    "<h3>Functional: movement by species</h3>",
                    unsafe_allow_html=True,
                )

                st.markdown(
                    picture(
                        "functional",
                        "ls-diagram",
                    ),
                    unsafe_allow_html=True,
                )

                copy(
                    "Functional connectivity concerns whether organisms "
                    "can move between habitats. A landscape that is "
                    "passable for one species may be difficult for "
                    "another. The arrows and butterfly illustrate "
                    "possible movement; they are not observed routes. "
                    "Species-specific evidence, habitat quality and "
                    "barriers would be needed to assess movement."
                )

        with st.container(key="ls_section_07"):
            title(
                "07",
                "Methods and data coverage",
                "Read the denominator, distance definitions "
                "and limits alongside the charts.",
            )

            methods()

            st.download_button(
                "Download selected landscape records",
                shown.drop(
                    columns=["_types"],
                    errors="ignore",
                ).to_csv(index=False),
                "landscape_selected_records.csv",
                "text/csv",
            )

        missing = [
            name
            for name in IMAGES.values()
            if not (
                APP / "assets" / "images" / name
            ).is_file()
        ]

        if missing:
            st.caption(
                "Images not found in app/assets/images: "
                + ", ".join(missing)
            )

        buttons = "".join(
            '<a href="'
            + page_link(page)
            + '" target="_self">'
            + label
            + " &nbsp; →</a>"
            for label, page in [
                ("Water", "Water"),
                ("Nature Recovery", "Nature Recovery"),
                ("People & Access", "People & Access"),
            ]
        )

        st.markdown(
            '<section class="ls-footer">'
            + picture("footer")
            + '<div class="ls-footer-copy">'
            "<h2>Explore the landscape connections</h2>"
            '<div class="ls-copy">'
            "Continue into water, nature recovery and the "
            "communities around planting."
            "</div>"
            '<div class="ls-links">'
            + buttons
            + "</div></div></section>",
            unsafe_allow_html=True,
        )