"""
Forest for Cornwall Explorer — redesigned Home page.

Introduce the Explorer using a bold heading, illustrated Cornwall
landscape, recorded delivery totals and links to the main themes.

Headline figures come from the supplied project data.
The terrain artwork is decorative, not an analytical map.
"""

from pathlib import Path
from html import escape
from urllib.parse import quote
import base64

import pandas as pd
import streamlit as st


APP_DIR = Path(__file__).resolve().parent
IMAGE_DIR = APP_DIR / "assets" / "images"


# These helpers remain available because the Progress page imports them.
ICONS = {
    "trees": (
        '<path d="M30 12c-6-6-16-3-17 5-7 1-9 10-3 14-3 7 3 13 '
        '10 11 4 6 13 5 16-1 8 1 13-8 8-14 3-7-3-14-10-13Z" '
        'fill="currentColor" stroke="none"/>'
        '<path d="M27 46V24m0 13-7-7m7 2 7-7" stroke="#fff" '
        'fill="none" stroke-width="3" stroke-linecap="round"/>'
    ),
    "area": (
        '<path d="M27 45V28m0 8C16 36 11 29 11 19c10 0 16 6 16 17Z'
        'm0-8c0-11 6-17 17-17 0 11-6 17-17 17Z" '
        'fill="none" stroke="currentColor" stroke-width="3" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "hedge": (
        '<path d="M9 37c10-1 17-7 34-26M15 32l-7-8m14 3-5-11'
        'm13 6-2-12m6 9 8 1M27 25l9 5m-17 1 1 10" '
        'fill="none" stroke="currentColor" stroke-width="3" '
        'stroke-linecap="round" stroke-linejoin="round"/>'
    ),
    "projects": (
        '<path d="M27 47S12 33 12 21a15 15 0 0 1 30 0C42 33 27 47 27 47Z" '
        'fill="none" stroke="currentColor" stroke-width="3" '
        'stroke-linejoin="round"/>'
        '<circle cx="27" cy="21" r="5" fill="none" '
        'stroke="currentColor" stroke-width="3"/>'
    ),
}


NAV_ICONS = {
    "Home": "M3 11 12 3l9 8M5 10v11h5v-7h4v7h5V10",
    "Explore": (
        "m3 5 6-2 6 2 6-2v16l-6 2-6-2-6 2Z"
        "m6-2v16M15 5v16"
    ),
    "Progress": "M4 21V13h4v8m3 0V8h4v13m3 0V3h4v18",
    "Delivery": "M4 20C3 8 8 4 21 3c0 14-5 19-17 17Zm0 0L16 8",
    "Landscape": "m2 20 7-14 5 8 3-5 5 11ZM7 10l3 3 2-2",
    "Water": (
        "M12 2C9 7 4 12 4 16a8 8 0 0 0 16 0"
        "c0-4-5-9-8-14Z"
    ),
    "Nature Recovery": (
        "M12 22V10M12 15C4 15 2 9 3 3c7 0 10 4 9 12Z"
        "M12 11c0-6 4-9 10-9 0 6-3 10-10 9Z"
    ),
    "People & Access": (
        "M3 21v-4a4 4 0 0 1 4-4h3a4 4 0 0 1 4 4v4"
        "m2-8a4 4 0 0 1 5 4v4"
        "M5 6a3 3 0 1 0 6 0 3 3 0 0 0-6 0Z"
        "m10-2a3 3 0 0 1 0 6"
    ),
    "Climate": (
        "M12 2v3m0 14v3M2 12h3m14 0h3"
        "M5 5l2 2m10 10 2 2M5 19l2-2M17 7l2-2"
        "M7 12a5 5 0 1 0 10 0 5 5 0 0 0-10 0Z"
    ),
    "Community": (
        "M12 21S2 15 2 8c0-6 7-7 10-2"
        " 3-5 10-4 10 2 0 7-10 13-10 13Z"
    ),
    "Opportunities": (
        "M12 2v20M4 5h13l4 4-4 4H4l3-4Z"
        "m8 11h-7l-3 3 3 3h7"
    ),
    "About": (
        "M12 11v7m0-12v1"
        "M2 12a10 10 0 1 0 20 0 10 10 0 0 0-20 0Z"
    ),
}


DESTINATIONS = [
    ("Home", "Home"),
    ("Explore", "Explore"),
    ("Progress", "Progress"),
    ("Delivery", "Delivery & Distribution"),
    ("Landscape", "Landscape"),
    ("Water", "Water"),
    ("Nature Recovery", "Nature Recovery"),
    ("People & Access", "People & Access"),
    ("Climate", "Climate"),
    ("Community", "Community"),
    ("Opportunities", "Opportunities"),
    ("About", "About & Methods"),
]


HOME_CSS = """
<style>
:root {
    --fc-ink: #092e29;
    --fc-page: #f6f5ef;
    --fc-lime: #cddd79;
    --fc-rail: 224px;
}

/* This stylesheet is injected only when Home is rendered. */
.stApp {
    background: var(--fc-page) !important;
}

/* Home supplies its own navigation and introduction. */
.site-nav,
.st-key-page_guidance_intro,
header[data-testid="stHeader"],
[data-testid="stMain"] [data-testid="stExpander"] {
    display: none !important;
}

[data-testid="stMainBlockContainer"] {
    max-width: none !important;
    padding: 0 0 0 var(--fc-rail) !important;
}

.fc-home,
.fc-home *,
.fc-rail,
.fc-rail * {
    box-sizing: border-box;
    font-family: Arial, Helvetica, sans-serif !important;
}

.fc-home {
    padding: 0 32px 20px;
    color: var(--fc-ink);
    max-width: 1740px;
    margin: auto;
}

.fc-home a,
.fc-rail a {
    text-decoration: none !important;
}

/* Left navigation */
.fc-rail {
    width: var(--fc-rail);
    position: fixed;
    inset: 0 auto 0 0;
    background: #0a302a;
    color: #f5f5ee;
    padding: 24px 20px;
    overflow-y: auto;
    z-index: 1000;
}

.fc-brand {
    display: block;
    color: #f5f5ee !important;
    padding: 0 10px 24px;
}

.fc-brand > svg {
    height: 70px;
    width: 70px;
    fill: none;
    stroke: var(--fc-lime);
    stroke-width: 1;
    display: block;
    margin-bottom: 12px;
}

.fc-brand strong {
    font-size: 17px;
    letter-spacing: .13em;
    line-height: 1.25;
    display: block;
    font-weight: 600;
}

.fc-brand small {
    font-size: 10px;
    letter-spacing: .35em;
    color: var(--fc-lime);
    display: block;
    margin-top: 8px;
}

.fc-rail nav {
    display: grid;
    gap: 4px;
}

.fc-nav-link {
    display: flex;
    align-items: center;
    gap: 14px;
    padding: 11px 15px;
    border-radius: 28px;
    color: #edf2ee !important;
    font-size: 14px;
    transition: background .15s;
}

.fc-nav-link:hover {
    background: #21483e;
}

.fc-nav-link.is-active {
    background: var(--fc-lime);
    color: #102d22 !important;
    font-weight: 600;
}

.fc-nav-link svg {
    width: 21px;
    height: 21px;
    fill: none;
    stroke: currentColor;
    stroke-width: 1.3;
    stroke-linecap: round;
    stroke-linejoin: round;
    flex-shrink: 0;
}

.fc-rail-foot {
    border-top: 1px solid #416057;
    margin: 26px 10px 0;
    padding-top: 18px;
    font-size: 11px;
    line-height: 1.9;
    color: #c1cdc5;
}

.fc-rail-foot a {
    color: #cddd79 !important;
}

/* Main content */
.fc-breadcrumb {
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 1px solid #d8ddd5;
    min-height: 58px;
    font-size: 12px;
    color: #53635a;
    gap: 14px;
}

.fc-breadcrumb b {
    font-weight: 400;
    padding: 0 10px;
}

.fc-research-tag {
    border: 1px solid #d0d6cb;
    padding: 5px 12px;
    border-radius: 20px;
    font-size: 11px;
    white-space: nowrap;
}

.fc-hero {
    display: grid;
    grid-template-columns: .9fr 1.15fr;
    align-items: center;
    min-height: 530px;
    padding: 34px 0 22px;
}

.fc-eyebrow {
    font-size: 11px !important;
    letter-spacing: .25em;
    color: #24756c;
    margin: 0 0 16px !important;
}

.fc-home h1 {
    font-size: clamp(48px, 5.6vw, 90px) !important;
    line-height: 1.01 !important;
    font-weight: 750 !important;
    letter-spacing: -.06em !important;
    color: #092a25 !important;
    margin: 0 0 20px !important;
    padding: 0 !important;
}

.fc-home h1 span {
    color: var(--fc-lime);
}

.fc-home .fc-intro {
    font-size: clamp(15px, 1.25vw, 18px) !important;
    font-weight: 400;
    line-height: 1.65;
    max-width: 460px;
    margin: 0 0 22px !important;
    color: #536059;
}

.fc-primary {
    display: inline-flex;
    align-items: center;
    gap: 42px;
    border-radius: 30px;
    background: var(--fc-lime);
    padding: 13px 24px;
    color: #092e29 !important;
    font-size: 15px;
    font-weight: 600;
}

.fc-primary:hover {
    background: #bdcf65;
}

.fc-primary span {
    font-size: 23px;
    line-height: 1;
}

.fc-terrain {
    margin: 0 -15px 0 -30px;
    align-self: center;
}

.fc-terrain img {
    width: 100%;
    height: auto;
    display: block;
    mix-blend-mode: multiply;
}

.fc-terrain figcaption {
    font-size: 10px;
    text-align: right;
    color: #62766b;
    margin: 6px 10px 0;
}

/* Live delivery totals */
.fc-stat-row {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    margin: 8px 0 28px;
    padding: 10px 0;
}

.fc-stat {
    display: flex;
    gap: 13px;
    align-items: center;
    min-width: 0;
    padding: 0 20px;
    border-right: 1px solid #d2d8ce;
}

.fc-stat:first-child {
    padding-left: 0;
}

.fc-stat:last-child {
    border: 0;
}

.fc-stat > svg {
    width: 37px;
    height: 42px;
    color: #237d6b;
    flex-shrink: 0;
}

.fc-stat.hedge > svg,
.fc-stat.projects > svg {
    color: #af6b37;
}

.fc-stat strong {
    font-size: clamp(20px, 2.1vw, 31px);
    letter-spacing: -.04em;
    line-height: 1.2;
    display: block;
    white-space: nowrap;
    color: #12362e;
    font-weight: 650;
}

.fc-stat span {
    display: block;
    font-size: 12px;
    line-height: 1.6;
    color: #59685e;
    margin-top: 4px;
}

/* Three photographic theme links */
.fc-image-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 13px;
}

.fc-image-card {
    position: relative;
    height: 215px;
    border-radius: 12px;
    overflow: hidden;
    display: block;
    color: white !important;
    background: #204b3f;
}

.fc-image-card img {
    height: 100%;
    width: 100%;
    object-fit: cover;
    display: block;
    transition: transform .3s;
}

.fc-image-card:hover img {
    transform: scale(1.035);
}

.fc-image-card::after {
    content: "";
    position: absolute;
    inset: 0;
    background: linear-gradient(
        transparent 20%,
        rgba(0, 22, 17, .78)
    );
}

.fc-card-copy {
    position: absolute;
    bottom: 18px;
    left: 20px;
    right: 45px;
    z-index: 1;
}

.fc-card-copy > span {
    font-size: 12px;
    color: #e0e8de;
}

.fc-card-copy h2 {
    font-size: 28px !important;
    font-weight: 600 !important;
    letter-spacing: -.03em;
    color: white !important;
    padding: 0 !important;
    margin: 3px 0 4px !important;
    line-height: 1.15;
}

.fc-card-copy p {
    font-size: 11px !important;
    color: #e3e9df;
    margin: 0 !important;
    line-height: 1.4;
}

.fc-card-arrow {
    position: absolute;
    bottom: 24px;
    right: 16px;
    border: 1px solid #d7e4d3;
    border-radius: 50%;
    height: 32px;
    width: 32px;
    text-align: center;
    line-height: 28px;
    font-size: 22px;
    z-index: 2;
}

.fc-footer {
    display: flex;
    gap: 25px;
    justify-content: space-between;
    align-items: center;
    border-top: 1px solid #d8ddd5;
    margin-top: 24px;
    padding-top: 14px;
    color: #677469;
}

.fc-footer p {
    font-size: 10px !important;
    line-height: 1.65;
    margin: 0 !important;
    max-width: 650px;
}

.fc-footer > span {
    font-size: 9px;
    letter-spacing: .12em;
    white-space: nowrap;
}

.fc-home a:focus-visible,
.fc-rail a:focus-visible {
    outline: 3px solid #b0c54e;
    outline-offset: 4px;
}

/* Laptop sizes */
@media (max-width: 1150px) {
    :root {
        --fc-rail: 190px;
    }

    .fc-rail {
        padding: 20px 12px;
    }

    .fc-nav-link {
        font-size: 12px;
        padding: 9px 12px;
        gap: 10px;
    }

    .fc-home {
        padding: 0 23px 20px;
    }

    .fc-hero {
        min-height: 450px;
    }

    .fc-stat {
        padding: 0 10px;
        gap: 8px;
    }

    .fc-stat > svg {
        width: 27px;
    }

    .fc-image-card {
        height: 180px;
    }

    .fc-footer {
        flex-wrap: wrap;
    }
}

/* Small screens */
@media (max-width: 760px) {
    :root {
        --fc-rail: 0px;
    }

    .fc-rail {
        position: relative;
        width: 100%;
        padding: 16px;
        overflow: visible;
    }

    .fc-brand {
        padding: 0 0 14px;
        display: flex;
        align-items: center;
        gap: 14px;
    }

    .fc-brand > svg {
        width: 40px;
        height: 40px;
        margin: 0;
    }

    .fc-brand strong {
        font-size: 13px;
    }

    .fc-brand small {
        font-size: 9px;
    }

    .fc-rail nav {
        display: flex;
        overflow-x: auto;
        padding-bottom: 6px;
    }

    .fc-nav-link {
        flex-shrink: 0;
    }

    .fc-rail-foot {
        display: none;
    }

    .fc-home {
        padding: 0 18px 20px;
    }

    .fc-hero {
        grid-template-columns: 1fr;
        padding-top: 24px;
        min-height: 0;
    }

    .fc-home h1 {
        font-size: clamp(44px, 10vw, 66px) !important;
    }

    .fc-terrain {
        margin: 10px 0 0;
    }

    .fc-terrain img {
        max-height: 340px;
        object-fit: contain;
    }

    .fc-stat-row {
        grid-template-columns: 1fr 1fr;
        gap: 20px;
        margin-top: 15px;
    }

    .fc-stat {
        border: 0;
        padding: 0;
    }

    .fc-stat strong {
        font-size: 25px;
    }

    .fc-image-grid {
        grid-template-columns: 1fr;
    }

    .fc-image-card {
        height: 230px;
    }

    .fc-footer > span {
        white-space: normal;
    }
}
</style>
"""


def total(data, column):
    """Sum recorded values without replacing missing measurements."""
    return pd.to_numeric(
        data[column],
        errors="coerce",
    ).sum(min_count=1)


def figure_card(label, value, kind):
    """Keep the summary-card helper used by the existing Progress page."""
    icon = (
        '<svg viewBox="0 0 54 54" aria-hidden="true">'
        + ICONS.get(kind, "")
        + "</svg>"
    )

    st.markdown(
        f'<div class="home-figure {escape(kind)}">'
        '<div class="home-figure-top">'
        f'<span class="home-figure-icon">{icon}</span>'
        '<div class="home-figure-text">'
        f'<div class="home-figure-value">{escape(str(value))}</div>'
        f'<div class="home-figure-label">{escape(label)}</div>'
        "</div></div></div>",
        unsafe_allow_html=True,
    )


def nav_icon(label):
    path = NAV_ICONS[label]

    return (
        '<svg viewBox="0 0 24 24" aria-hidden="true">'
        f'<path d="{path}"/>'
        "</svg>"
    )


@st.cache_data(show_spinner=False)
def encoded_image(path_string, modified_ns):
    """Read a local image once; refresh the cache if the file changes."""
    path = Path(path_string)
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return "data:image/png;base64," + encoded


def image_url(original_name, alternative_name):
    """
    Accept either the original uploaded filenames or the names used
    in the earlier downloadable package.
    """
    for filename in (original_name, alternative_name):
        path = IMAGE_DIR / filename

        if path.is_file():
            return encoded_image(
                str(path),
                path.stat().st_mtime_ns,
            )

    return None


def formatted_total(value, unit=""):
    if pd.isna(value):
        return "Not recorded"

    decimals = 1 if unit else 0
    return f"{value:,.{decimals}f}{unit}"


def sidebar_html():
    links = []

    for label, destination in DESTINATIONS:
        active = label == "Home"
        class_name = "fc-nav-link is-active" if active else "fc-nav-link"
        current = ' aria-current="page"' if active else ""

        links.append(
            f'<a class="{class_name}" '
            f'href="?page={quote(destination)}" '
            f'target="_self"{current}>'
            f"{nav_icon(label)}"
            f"<span>{escape(label)}</span>"
            "</a>"
        )

    brand = (
        '<a class="fc-brand" href="?page=Home" target="_self">'
        '<svg viewBox="0 0 90 90" aria-hidden="true">'
        '<path d="M20 78C0 52 23 8 48 7c28-1 38 36 27 56'
        '-9 17-27 7-31 22'
        'M27 72C11 52 29 18 48 17c21 0 29 27 21 43'
        '-7 13-22 6-26 17'
        'M33 65C23 49 34 27 49 27c14 0 21 20 14 30'
        '-5 9-17 4-21 13'
        'M40 58c-8-11-1-21 9-21 10 0 14 11 9 17'
        '-4 6-12 1-16 9"/>'
        "</svg>"
        "<strong>FOREST FOR<br>CORNWALL</strong>"
        "<small>EXPLORER</small>"
        "</a>"
    )

    return (
        '<aside class="fc-rail">'
        + brand
        + '<nav aria-label="Main navigation">'
        + "".join(links)
        + "</nav>"
        + '<div class="fc-rail-foot">'
        "Research dashboard<br>"
        '<a href="?page=Clustering" target="_self">Clustering</a>'
        " · "
        '<a href="?page=Projections" target="_self">Scenarios</a>'
        "</div></aside>"
    )


def statistics_html(projects):
    values = [
        (
            "Recorded trees",
            total(projects, "Number of Trees"),
            "",
            "trees",
        ),
        (
            "Gross project area",
            total(projects, "Gross Area (Ha)"),
            " ha",
            "area",
        ),
        (
            "Recorded hedgerow",
            total(projects, "Hedgerow Planted (m)") / 1000,
            " km",
            "hedge",
        ),
        (
            "Projects",
            len(projects),
            "",
            "projects",
        ),
    ]

    cards = []

    for label, value, unit, kind in values:
        svg = (
            '<svg viewBox="0 0 54 54" aria-hidden="true">'
            + ICONS[kind]
            + "</svg>"
        )

        cards.append(
            f'<div class="fc-stat {kind}">'
            + svg
            + "<div>"
            + "<strong>"
            + escape(formatted_total(value, unit))
            + "</strong>"
            + "<span>"
            + escape(label)
            + "</span>"
            + "</div></div>"
        )

    return (
        '<section class="fc-stat-row" aria-label="Recorded delivery">'
        + "".join(cards)
        + "</section>"
    )


def image_cards_html(images):
    definitions = [
        (
            "Landscape",
            "Landscape",
            "landscape",
            "Woodland, habitats and the wider landscape",
        ),
        (
            "Water",
            "Water",
            "water",
            "Projects within Cornwall’s catchments",
        ),
        (
            "People",
            "People & Access",
            "people",
            "Population, deprivation and local context",
        ),
    ]

    cards = []

    for title, destination, image_key, description in definitions:
        url = images[image_key]

        photograph = (
            f'<img src="{url}" alt="" loading="lazy"/>'
            if url
            else ""
        )

        cards.append(
            '<a class="fc-image-card" '
            f'href="?page={quote(destination)}" target="_self">'
            + photograph
            + '<div class="fc-card-copy">'
            + "<span>Explore</span>"
            + f"<h2>{escape(title)}</h2>"
            + f"<p>{escape(description)}</p>"
            + "</div>"
            + '<span class="fc-card-arrow" aria-hidden="true">↗</span>'
            + "</a>"
        )

    return (
        '<section class="fc-image-grid" aria-label="Explore the themes">'
        + "".join(cards)
        + "</section>"
    )


def home(all_projects, mapped):
    """Render the redesigned Home page using the supplied project data."""
    st.markdown(HOME_CSS, unsafe_allow_html=True)
    st.markdown(HOME_TITLE_FIX_CSS, unsafe_allow_html=True)

    image_definitions = {
        "terrain": (
            "Sculpted 3D Cornwall Terrain Map-1.png",
            "home_cornwall_terrain.png",
        ),
        "landscape": (
            "Cornish Moorland and Granite Tors-3.png",
            "home_landscape.png",
        ),
        "water": (
            "Tranquil wooded river landscape-2.png",
            "home_water.png",
        ),
        "people": (
            "Adult and child on a coastal path-4.png",
            "home_people.png",
        ),
    }

    images = {
        key: image_url(*filenames)
        for key, filenames in image_definitions.items()
    }

    missing = [
        filenames[0]
        for key, filenames in image_definitions.items()
        if images[key] is None
    ]

    terrain = ""

    if images["terrain"]:
        terrain = (
            '<figure class="fc-terrain">'
            f'<img src="{images["terrain"]}" '
            'alt="Illustrative Cornwall landscape artwork; '
            'not a geographic data map."/>'
            "<figcaption>"
            "Illustrative artwork "
            "Open the explore page for the data map"
            "</figcaption></figure>"
        )

    breadcrumb = (
        '<header class="fc-breadcrumb">'
        "<span>Forest for Cornwall <b>›</b> Home</span>"
        '<span class="fc-research-tag">Research explorer</span>'
        "</header>"
    )

    hero = (
        '<section class="fc-hero">'
        '<div class="fc-hero-copy">'
        '<p class="fc-eyebrow">'
        "TREES. PEOPLE. THRIVING PLACES."
        "</p>"
        "<h1>A growing<br>future for<br>Cornwall<span class=fc-title-dot>.</span></h1>"
        '<p class="fc-intro">'
        "Forest for Cornwall is a long-term programme "
        "creating more trees, wilder places and healthier "
        "communities across Cornwall. Explore our interactive"
        "map, discover the stories behind the projects and "
        "see the difference a growing Cornwall can make."

        
        "</p>"
        '<a class="fc-primary" href="?page=Explore" target="_self">'
        "Explore the map"
        '<span aria-hidden="true">→</span>'
        "</a>"
        "</div>"
        + terrain
        + "</section>"
    )

    coverage = (
        f"{len(mapped):,} of {len(all_projects):,} projects have usable "
        "map coordinates. Totals include all supplied project records. "
        "Gross project area is not measured canopy gain."
    )

    footer = (
        '<footer class="fc-footer">'
        f"<p>{escape(coverage)}</p>"
        "<span>FOREST FOR CORNWALL / EXPLORER</span>"
        "</footer>"
    )

    page = (
        sidebar_html()
        + '<main class="fc-home">'
        + breadcrumb
        + hero
        + statistics_html(all_projects)
        + image_cards_html(images)
        + footer
        + "</main>"
    )

    st.markdown(HOME_COMPOSITION_CSS, unsafe_allow_html=True)
    st.markdown(page, unsafe_allow_html=True)

    if missing:
        st.warning(
            "The Home page is missing these images from "
            "app/assets/images/: "
            + "; ".join(missing)
        )

HOME_TITLE_FIX_CSS = '\n<style>\n.fc-home .fc-hero-copy h1,\n.fc-home .fc-hero-copy h1 * {\n    color: #092a25 !important;\n    -webkit-text-fill-color: #092a25 !important;\n    background: transparent !important;\n    background-image: none !important;\n    text-shadow: none !important;\n    opacity: 1 !important;\n}\n\n.fc-home .fc-hero-copy h1 .fc-title-dot {\n    color: #cddd79 !important;\n    -webkit-text-fill-color: #cddd79 !important;\n}\n</style>\n'


# HOME_COMPOSITION_V2
HOME_COMPOSITION_CSS = '\n<style>\n/* Home composition: artwork and text share one continuous background. */\n.fc-home {\n    padding-left: 28px !important;\n    padding-right: 28px !important;\n}\n\n.fc-home .fc-hero {\n    display: block !important;\n    position: relative !important;\n    isolation: isolate;\n    min-height: 560px !important;\n    padding: 34px 0 28px !important;\n    overflow: visible !important;\n}\n\n.fc-home .fc-hero-copy {\n    position: relative !important;\n    z-index: 2 !important;\n    width: 44% !important;\n    padding-top: 8px;\n}\n\n.fc-home .fc-eyebrow {\n    font-size: 11px !important;\n    font-weight: 400 !important;\n    letter-spacing: .22em !important;\n    margin-bottom: 16px !important;\n}\n\n.fc-home .fc-hero-copy h1,\n.fc-home .fc-hero-copy h1 * {\n    color: #092a25 !important;\n    -webkit-text-fill-color: #092a25 !important;\n    background: transparent !important;\n    text-shadow: none !important;\n}\n\n.fc-home .fc-hero-copy h1 {\n    font-family: Arial, Helvetica, sans-serif !important;\n    font-size: clamp(56px, 6.2vw, 96px) !important;\n    font-weight: 750 !important;\n    line-height: .99 !important;\n    letter-spacing: -.065em !important;\n    margin: 0 0 18px !important;\n    padding: 0 !important;\n}\n\n.fc-home .fc-hero-copy h1 .fc-title-dot {\n    color: #cddd79 !important;\n    -webkit-text-fill-color: #cddd79 !important;\n}\n\n/* Hide the automatic heading-link icon. */\n.fc-home .fc-hero-copy h1 a {\n    display: none !important;\n}\n\n.fc-home .fc-hero-copy .fc-intro {\n    max-width: 405px !important;\n    font-size: 16px !important;\n    font-weight: 400 !important;\n    line-height: 1.55 !important;\n    letter-spacing: 0 !important;\n    margin: 0 0 20px !important;\n    color: #526058 !important;\n}\n\n.fc-home .fc-primary {\n    padding: 12px 22px !important;\n    font-size: 14px !important;\n    gap: 38px !important;\n}\n\n/* Enlarge the terrain and bring it behind the text-column edge. */\n.fc-home .fc-terrain {\n    position: absolute !important;\n    top: -48px !important;\n    right: -28px !important;\n    bottom: 0 !important;\n    width: 70% !important;\n    margin: 0 !important;\n    z-index: 0 !important;\n    pointer-events: none;\n}\n\n.fc-home .fc-terrain img {\n    display: block !important;\n    width: 100% !important;\n    height: 100% !important;\n    max-height: none !important;\n    object-fit: contain !important;\n    object-position: right center !important;\n    mix-blend-mode: multiply !important;\n\n    /* Fade every outer edge instead of showing an image rectangle. */\n    -webkit-mask-image:\n        linear-gradient(\n            to right,\n            transparent 0%,\n            #000 13%,\n            #000 94%,\n            transparent 100%\n        ),\n        linear-gradient(\n            to bottom,\n            transparent 0%,\n            #000 10%,\n            #000 88%,\n            transparent 100%\n        );\n    -webkit-mask-composite: source-in;\n\n    mask-image:\n        linear-gradient(\n            to right,\n            transparent 0%,\n            #000 13%,\n            #000 94%,\n            transparent 100%\n        ),\n        linear-gradient(\n            to bottom,\n            transparent 0%,\n            #000 10%,\n            #000 88%,\n            transparent 100%\n        );\n    mask-composite: intersect;\n}\n\n/* Keep the artwork explanation, but remove it from the hero layout. */\n.fc-home .fc-terrain figcaption {\n    position: absolute !important;\n    bottom: 2px;\n    right: 12px;\n    max-width: 270px;\n    font-size: 9px !important;\n    font-weight: 400 !important;\n    line-height: 1.4;\n    color: #718075 !important;\n    margin: 0 !important;\n    text-align: right;\n}\n\n/* Bring the totals and photographs closer to the hero. */\n.fc-home .fc-stat-row {\n    position: relative;\n    z-index: 3;\n    margin: 0 0 22px !important;\n    padding: 12px 0 !important;\n}\n\n.fc-home .fc-stat strong {\n    font-size: clamp(21px, 2.1vw, 31px) !important;\n}\n\n.fc-home .fc-stat span {\n    font-size: 12px !important;\n    font-weight: 400 !important;\n}\n\n.fc-home .fc-image-card {\n    height: 205px !important;\n}\n\n/* Compact desktop and laptop layouts. */\n@media (min-width: 761px) and (max-width: 1100px) {\n    .fc-home .fc-hero {\n        min-height: 485px !important;\n        padding-top: 26px !important;\n    }\n\n    .fc-home .fc-hero-copy {\n        width: 46% !important;\n    }\n\n    .fc-home .fc-hero-copy h1 {\n        font-size: clamp(49px, 6vw, 68px) !important;\n    }\n\n    .fc-home .fc-hero-copy .fc-intro {\n        font-size: 14px !important;\n        max-width: 320px !important;\n    }\n\n    .fc-home .fc-terrain {\n        width: 70% !important;\n        top: -24px !important;\n    }\n\n    .fc-home .fc-image-card {\n        height: 175px !important;\n    }\n}\n\n/* Stack the artwork below the text on small screens. */\n@media (max-width: 760px) {\n    .fc-home {\n        padding-left: 18px !important;\n        padding-right: 18px !important;\n    }\n\n    .fc-home .fc-hero {\n        min-height: 0 !important;\n        padding: 28px 0 12px !important;\n    }\n\n    .fc-home .fc-hero-copy {\n        width: 100% !important;\n        padding-top: 0;\n    }\n\n    .fc-home .fc-hero-copy h1 {\n        font-size: clamp(48px, 11vw, 72px) !important;\n    }\n\n    .fc-home .fc-hero-copy .fc-intro {\n        max-width: 480px !important;\n        font-size: 15px !important;\n    }\n\n    .fc-home .fc-terrain {\n        position: relative !important;\n        inset: auto !important;\n        width: calc(100% + 20px) !important;\n        height: 300px !important;\n        margin: 0 -10px !important;\n    }\n\n    .fc-home .fc-terrain img {\n        object-position: center !important;\n    }\n\n    .fc-home .fc-terrain figcaption {\n        bottom: 0;\n        font-size: 8px !important;\n    }\n\n    .fc-home .fc-stat-row {\n        margin-top: 8px !important;\n    }\n\n    .fc-home .fc-image-card {\n        height: 225px !important;\n    }\n}\n</style>\n'
