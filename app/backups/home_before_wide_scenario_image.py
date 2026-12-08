"""
Forest for Cornwall Explorer — Home.

Introduce the programme, summarise recorded delivery and provide
clear routes into the maps, community context and future scenarios.

Headline figures come from the supplied project data.
Landscape artwork is illustrative rather than analytical.
"""

from pathlib import Path
from html import escape
from urllib.parse import quote
import base64

import pandas as pd
import streamlit as st


IMAGE_DIR = Path(__file__).resolve().parent / "assets" / "images"


ICON_PATHS = {
    "home": "M3 11 12 3l9 8M5 10v11h5v-7h4v7h5V10",
    "map": (
        "m3 5 6-2 6 2 6-2v16l-6 2-6-2-6 2Z"
        "m6-2v16M15 5v16"
    ),
    "chart": "M4 21V13h4v8m3 0V8h4v13m3 0V3h4v18",
    "leaf": "M4 20C3 8 8 4 21 3c0 14-5 19-17 17Zm0 0L16 8",
    "landscape": "m2 20 7-14 5 8 3-5 5 11ZM7 10l3 3 2-2",
    "water": (
        "M12 2C9 7 4 12 4 16"
        "a8 8 0 0 0 16 0c0-4-5-9-8-14Z"
    ),
    "sprout": (
        "M12 22V10"
        "M12 15C4 15 2 9 3 3c7 0 10 4 9 12Z"
        "M12 11c0-6 4-9 10-9 0 6-3 10-10 9Z"
    ),
    "people": (
        "M3 21v-4a4 4 0 0 1 4-4h3"
        "a4 4 0 0 1 4 4v4"
        "m2-8a4 4 0 0 1 5 4v4"
        "M5 6a3 3 0 1 0 6 0 3 3 0 0 0-6 0Z"
        "m10-2a3 3 0 0 1 0 6"
    ),
    "sun": (
        "M12 2v3m0 14v3M2 12h3m14 0h3"
        "M5 5l2 2m10 10 2 2M5 19l2-2M17 7l2-2"
        "M7 12a5 5 0 1 0 10 0 5 5 0 0 0-10 0Z"
    ),
    "heart": (
        "M12 21S2 15 2 8c0-6 7-7 10-2"
        " 3-5 10-4 10 2 0 7-10 13-10 13Z"
    ),
    "layers": (
        "m2 7 10-5 10 5-10 5Z"
        "M2 12l10 5 10-5M2 17l10 5 10-5"
    ),
    "info": (
        "M12 11v7m0-12v1"
        "M2 12a10 10 0 1 0 20 0 10 10 0 0 0-20 0Z"
    ),
    "tree": (
        "M12 2 7 8h2l-5 6h4l-5 5h8v3"
        "m2 0v-3h8l-5-5h4l-5-6h2Z"
    ),
    "hedge": (
        "M12 22V3"
        "M12 8C4 9 3 5 4 2c6 0 8 2 8 6Z"
        "M12 14C4 15 2 11 3 8c6 0 9 2 9 6Z"
        "M12 11c7 1 9-3 8-6-6 0-8 2-8 6Z"
        "m0 7c7 1 10-3 9-6-6 0-9 2-9 6Z"
    ),
    "document": (
        "M6 2h9l5 5v15H4V2Z"
        "m8 0v6h6M8 12h8M8 16h8"
    ),
}


NAVIGATION = [
    ("Home", "Home", "home"),
    ("Explore", "Explore", "map"),
    ("Progress", "Progress", "chart"),
    ("Delivery", "Delivery & Distribution", "leaf"),
    ("Landscape", "Landscape", "landscape"),
    ("Water", "Water", "water"),
    ("Nature Recovery", "Nature Recovery", "sprout"),
    ("People & Access", "People & Access", "people"),
    ("Community", "Community", "heart"),
    ("Clustering", "Clustering", "layers"),
    ("Scenarios", "Projections", "sprout"),
    ("Climate", "Climate", "sun"),
    ("Methods", "About & Methods", "document"),
]


HOME_STYLE = """
<style>

/* Home has its own styles, separate from the earlier Home design. */

:root {
    --ffc-rail: 210px;
    --ffc-paper: #f7f6f0;
    --ffc-ink: #062a23;
    --ffc-lime: #cddd79;
}

.stApp {
    background: var(--ffc-paper) !important;
}

.site-nav,
.st-key-page_guidance_intro,
header[data-testid="stHeader"],
[data-testid="stMain"] [data-testid="stExpander"] {
    display: none !important;
}

[data-testid="stMainBlockContainer"] {
    max-width: none !important;
    padding: 0 0 0 var(--ffc-rail) !important;
}

#ffc-home,
#ffc-home *,
#ffc-sidebar,
#ffc-sidebar * {
    box-sizing: border-box;
    font-family: Arial, Helvetica, sans-serif !important;
}

#ffc-home {
    color: var(--ffc-ink);
    max-width: 1400px;
    margin: 0 auto;
    padding: 0 30px 22px;
}

#ffc-home a,
#ffc-sidebar a {
    text-decoration: none !important;
}

#ffc-home svg,
#ffc-sidebar svg {
    display: block;
    fill: none;
    stroke: currentColor;
    stroke-width: 1.25;
    stroke-linecap: round;
    stroke-linejoin: round;
}

/* SIDEBAR */

#ffc-sidebar {
    position: fixed;
    inset: 0 auto 0 0;
    width: var(--ffc-rail);
    overflow-y: auto;
    background: linear-gradient(160deg, #0e342d, #082920);
    color: #edf2e9;
    z-index: 1000;
    padding: 22px 14px;
}

#ffc-sidebar .ffc-brand {
    display: block;
    color: #f4f5ed !important;
    padding: 0 12px 22px;
}

#ffc-sidebar .ffc-brand svg {
    width: 57px;
    height: 57px;
    stroke: var(--ffc-lime);
    stroke-width: 1;
    margin-bottom: 11px;
}

#ffc-sidebar .ffc-brand strong {
    display: block;
    font-size: 15px;
    font-weight: 600;
    letter-spacing: .12em;
    line-height: 1.3;
}

#ffc-sidebar .ffc-brand small {
    display: block;
    font-size: 9px;
    letter-spacing: .32em;
    color: var(--ffc-lime);
    margin-top: 7px;
}

#ffc-sidebar nav {
    display: grid;
    gap: 3px;
}

#ffc-sidebar .ffc-nav {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 10px 13px;
    border-radius: 25px;
    font-size: 12px;
    font-weight: 400;
    color: #edf2e9 !important;
    line-height: 1.35;
}

#ffc-sidebar .ffc-nav svg {
    width: 19px;
    height: 19px;
    flex-shrink: 0;
}

#ffc-sidebar .ffc-nav:hover {
    background: #254a3b;
}

#ffc-sidebar .ffc-active {
    background: var(--ffc-lime) !important;
    color: #123025 !important;
    font-weight: 600;
}

#ffc-sidebar .ffc-sidebar-foot {
    border-top: 1px solid #456052;
    margin: 24px 10px 0;
    padding-top: 17px;
    font-size: 10px;
    color: #becbc0;
}

/* BREADCRUMB */

#ffc-home .ffc-topline {
    position: relative;
    z-index: 2;
    min-height: 49px;
    border-bottom: 1px solid #d9ddd2;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 15px;
    color: #657064;
    font-size: 11px;
}

#ffc-home .ffc-topline b {
    padding: 0 10px;
    font-weight: 400;
}

#ffc-home .ffc-badge {
    font-size: 10px;
    border: 1px solid #d5dacd;
    border-radius: 20px;
    padding: 4px 11px;
    white-space: nowrap;
}

/* CONTINUOUS HERO BACKGROUND */

#ffc-home .ffc-hero {
    position: relative;
    isolation: isolate;
    display: block;
    min-height: clamp(510px, 43vw, 640px);
    padding: 40px 0 28px;
}

/*
The terrain is a background layer.
Cream gradients blend it into the surrounding page.
There is no separate rectangular image element.
*/
#ffc-home .ffc-hero::before {
    content: "";
    position: absolute;
    left: 33%;
    right: -30px;
    top: -35px;
    bottom: 0;
    z-index: -1;

    background-image:
        linear-gradient(
            90deg,
            #f7f6f0 0%,
            rgba(247, 246, 240, .86) 10%,
            rgba(247, 246, 240, 0) 28%
        ),
        linear-gradient(
            0deg,
            #f7f6f0 0%,
            rgba(247, 246, 240, 0) 17%,
            rgba(247, 246, 240, 0) 85%,
            #f7f6f0 100%
        ),
        var(--ffc-art);

    background-size:
        100% 100%,
        100% 100%,
        auto 100%;

    background-position:
        center,
        center,
        right center;

    background-repeat: no-repeat;
}

#ffc-home .ffc-copy {
    position: relative;
    min-width: 0;
    width: 43%;
    z-index: 1;
}

#ffc-home .ffc-kicker {
    font-size: 10px !important;
    letter-spacing: .19em;
    font-weight: 500 !important;
    color: #28786c !important;
    margin: 0 0 12px !important;
    line-height: 1.6;
}

#ffc-home .ffc-title,
#ffc-home .ffc-title * {
    color: var(--ffc-ink) !important;
    -webkit-text-fill-color: var(--ffc-ink) !important;
    text-shadow: none !important;
    background: transparent !important;
}

#ffc-home .ffc-title {
    font-size: clamp(43px, 5.5vw, 84px) !important;
    font-weight: 750 !important;
    line-height: .99 !important;
    letter-spacing: -.065em !important;
    padding: 0 !important;
    margin: 0 0 17px !important;
    overflow-wrap: normal !important;
}

#ffc-home .ffc-title .ffc-dot {
    color: var(--ffc-lime) !important;
    -webkit-text-fill-color: var(--ffc-lime) !important;
}

#ffc-home .ffc-title a {
    display: none !important;
}

#ffc-home .ffc-intro {
    font-size: 15px !important;
    font-weight: 400 !important;
    line-height: 1.55 !important;
    color: #5b675d !important;
    width: 100%;
    max-width: 100%;
    margin: 0 0 20px !important;
}

#ffc-home .ffc-cta {
    display: inline-flex;
    align-items: center;
    gap: 28px;
    color: #133225 !important;
    background: var(--ffc-lime);
    padding: 11px 21px;
    border-radius: 28px;
    font-size: 13px;
    font-weight: 600;
}

#ffc-home .ffc-cta:hover {
    background: #bed066;
}

#ffc-home .ffc-cta span {
    font-size: 21px;
    line-height: 1;
}

/* HEADLINE TOTALS */

#ffc-home .ffc-totals {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    margin: 4px 0 24px;
    padding: 8px 0;
}

#ffc-home .ffc-total {
    display: flex;
    align-items: center;
    gap: 10px;
    border-right: 1px solid #d7dccc;
    padding: 0 15px;
    min-width: 0;
}

#ffc-home .ffc-total:first-child {
    padding-left: 0;
}

#ffc-home .ffc-total:last-child {
    border: 0;
}

#ffc-home .ffc-total svg {
    width: 30px;
    height: 36px;
    flex-shrink: 0;
    color: #287d70;
}

#ffc-home .ffc-total:nth-child(n+3) svg {
    color: #b97643;
}

#ffc-home .ffc-total strong {
    display: block;
    font-size: clamp(19px, 2.1vw, 29px);
    font-weight: 650;
    letter-spacing: -.045em;
    white-space: nowrap;
    color: #11392e;
    line-height: 1.2;
}

#ffc-home .ffc-total small {
    display: block;
    font-size: 11px;
    font-weight: 400;
    line-height: 1.6;
    color: #657164;
    margin-top: 3px;
}

/* SHARED THREE-COLUMN LAYOUT */

#ffc-home .ffc-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 13px;
}

/* PHOTOGRAPHIC LINKS */

#ffc-home .ffc-photo {
    position: relative;
    height: 188px;
    overflow: hidden;
    border-radius: 8px;
    display: block;
    background: #1a4337;
}

#ffc-home .ffc-photo img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
    transition: transform .25s;
}

#ffc-home .ffc-photo:hover img {
    transform: scale(1.035);
}

#ffc-home .ffc-photo::after {
    content: "";
    position: absolute;
    inset: 0;
    background: linear-gradient(
        transparent 30%,
        rgba(3, 24, 17, .77)
    );
}

#ffc-home .ffc-photo-copy {
    position: absolute;
    left: 15px;
    bottom: 14px;
    z-index: 1;
}

#ffc-home .ffc-photo-copy small {
    color: #eef2e5 !important;
    font-size: 11px;
}

#ffc-home .ffc-photo-copy h2 {
    color: white !important;
    font-size: 25px !important;
    font-weight: 600 !important;
    letter-spacing: -.04em;
    margin: 2px 0 0 !important;
    padding: 0 !important;
    line-height: 1.1 !important;
}

#ffc-home .ffc-photo-arrow {
    position: absolute;
    bottom: 17px;
    right: 13px;
    border: 1px solid #e1e9d9;
    color: white;
    width: 28px;
    height: 28px;
    display: grid;
    place-items: center;
    border-radius: 50%;
    font-size: 20px;
    z-index: 1;
}

/* LOWER SECTIONS */

#ffc-home .ffc-section {
    border-top: 1px solid #dbdfd3;
    margin-top: 24px;
    padding-top: 20px;
}

#ffc-home .ffc-section h2 {
    color: #0c3329 !important;
    font-size: clamp(22px, 2.2vw, 31px) !important;
    letter-spacing: -.045em;
    line-height: 1.16 !important;
    font-weight: 700 !important;
    margin: 0 0 8px !important;
    padding: 0 !important;
}

#ffc-home .ffc-subtitle {
    font-size: 12px !important;
    font-weight: 400 !important;
    color: #657164 !important;
    line-height: 1.6 !important;
    margin: 0 0 15px !important;
}

#ffc-home .ffc-question {
    position: relative;
    display: grid;
    grid-template-columns: 35px minmax(0, 1fr);
    gap: 12px;
    border: 1px solid #dce0d4;
    border-radius: 6px;
    padding: 16px 14px 30px;
    min-height: 116px;
    background: rgba(255, 255, 255, .2);
}

#ffc-home .ffc-question:hover {
    background: #eff2e4;
}

#ffc-home .ffc-question > svg {
    width: 34px;
    height: 39px;
    color: #287d70;
}

#ffc-home .ffc-question:last-child > svg {
    color: #b97643;
}

#ffc-home h3 {
    font-size: 13px !important;
    font-weight: 600 !important;
    color: #193d2e !important;
    line-height: 1.35 !important;
    margin: 0 0 6px !important;
    padding: 0 !important;
}

#ffc-home .ffc-question p,
#ffc-home .ffc-evidence p {
    font-size: 11px !important;
    font-weight: 400 !important;
    line-height: 1.5 !important;
    color: #687165 !important;
    margin: 0 !important;
}

#ffc-home .ffc-arrow {
    position: absolute;
    right: 11px;
    bottom: 11px;
    border-radius: 50%;
    width: 25px;
    height: 25px;
    background: #e1e9c4;
    color: #31523a;
    display: grid;
    place-items: center;
    font-size: 18px;
}

#ffc-home .ffc-question:last-child .ffc-arrow {
    background: #eee3da;
    color: #9a6a4e;
}

/* EVIDENCE CARDS */

#ffc-home .ffc-section-heading {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 22px;
}

#ffc-home .ffc-methods {
    display: inline-flex;
    align-items: center;
    gap: 9px;
    border: 1px solid #97bfb2;
    border-radius: 25px;
    padding: 7px 13px;
    color: #32776a !important;
    font-size: 10px;
    white-space: nowrap;
}

#ffc-home .ffc-methods svg {
    height: 14px;
    width: 14px;
}

#ffc-home .ffc-evidence {
    display: block;
    border-radius: 7px;
    overflow: hidden;
    background: transparent;
}

#ffc-home .ffc-evidence > img {
    display: block;
    width: 100%;
    height: 135px;
    object-fit: cover;
    border-radius: 7px;
}

#ffc-home .ffc-evidence-copy {
    position: relative;
    min-height: 88px;
    padding: 12px 39px 14px 12px;
}

#ffc-home .ffc-evidence .ffc-arrow {
    background: #dce5d7;
}

/* FOOTNOTE */

#ffc-home .ffc-footer {
    visibility: visible !important;
    display: flex;
    justify-content: space-between;
    gap: 25px;
    border-top: 1px solid #d9ddd2;
    margin-top: 22px;
    padding-top: 12px;
}

#ffc-home .ffc-footer p {
    font-size: 9px !important;
    line-height: 1.6 !important;
    font-weight: 400 !important;
    color: #788073 !important;
    margin: 0 !important;
    max-width: 700px;
}

#ffc-home .ffc-footer > small {
    font-size: 8px;
    letter-spacing: .13em;
    color: #758071;
    white-space: nowrap;
}

#ffc-home a:focus-visible,
#ffc-sidebar a:focus-visible {
    outline: 3px solid #9fb84f;
    outline-offset: 4px;
}

/* LARGE SCREENS */

@media (min-width: 1500px) {
    #ffc-home .ffc-hero {
        padding-top: 46px;
        padding-bottom: 36px;
    }

    #ffc-home .ffc-photo {
        height: 225px;
    }

    #ffc-home .ffc-evidence > img {
        height: 170px;
    }
}

/* SMALLER LAPTOPS */

@media (max-width: 1150px) {
    :root {
        --ffc-rail: 185px;
    }

    #ffc-home {
        padding: 0 22px 20px;
    }

    #ffc-sidebar .ffc-nav {
        font-size: 11px;
        gap: 9px;
        padding: 9px 10px;
    }

    #ffc-home .ffc-title {
        font-size: clamp(40px, 5vw, 64px) !important;
    }

    #ffc-home .ffc-intro {
        font-size: 13px !important;
    }

    #ffc-home .ffc-total {
        padding: 0 9px;
        gap: 7px;
    }

    #ffc-home .ffc-total svg {
        width: 23px;
    }

    #ffc-home .ffc-total small {
        font-size: 10px;
    }

    #ffc-home .ffc-photo {
        height: 165px;
    }

    #ffc-home .ffc-question {
        grid-template-columns: 1fr;
        gap: 8px;
    }

    #ffc-home .ffc-footer {
        flex-wrap: wrap;
        gap: 10px;
    }
}

/* TABLETS AND NARROW WINDOWS */

@media (max-width: 850px) {
    #ffc-home .ffc-hero {
        min-height: 0;
        padding-bottom: 285px;
    }

    #ffc-home .ffc-copy {
        width: 100%;
        max-width: 510px;
    }

    #ffc-home .ffc-title {
        font-size: clamp(44px, 8vw, 70px) !important;
    }

    #ffc-home .ffc-intro {
        max-width: 480px;
        font-size: 14px !important;
    }

    #ffc-home .ffc-hero::before {
        left: 0;
        right: 0;
        top: auto;
        bottom: 0;
        height: 285px;
        background-size:
            100% 100%,
            100% 100%,
            contain;
        background-position: center;
    }

    #ffc-home .ffc-totals {
        grid-template-columns: 1fr 1fr;
        gap: 18px;
    }

    #ffc-home .ffc-total {
        border: 0;
        padding: 0;
    }

    #ffc-home .ffc-total strong {
        font-size: 24px;
    }

    #ffc-home .ffc-grid {
        grid-template-columns: 1fr;
    }

    #ffc-home .ffc-photo {
        height: 220px;
    }

    #ffc-home .ffc-question {
        grid-template-columns: 35px minmax(0, 1fr);
        min-height: 110px;
    }

    #ffc-home .ffc-evidence > img {
        height: 190px;
    }

    #ffc-home .ffc-section-heading {
        align-items: flex-start;
        flex-direction: column;
        gap: 0;
        margin-bottom: 15px;
    }
}

/* MOBILE NAVIGATION */

@media (max-width: 600px) {
    :root {
        --ffc-rail: 0px;
    }

    #ffc-sidebar {
        position: relative;
        width: 100%;
        padding: 15px;
        overflow: visible;
    }

    #ffc-sidebar .ffc-brand {
        display: flex;
        align-items: center;
        gap: 12px;
        padding: 0 0 14px;
    }

    #ffc-sidebar .ffc-brand svg {
        width: 40px;
        height: 40px;
        margin: 0;
    }

    #ffc-sidebar .ffc-brand strong {
        font-size: 12px;
    }

    #ffc-sidebar .ffc-brand small {
        font-size: 8px;
    }

    #ffc-sidebar nav {
        display: flex;
        overflow-x: auto;
        padding-bottom: 5px;
    }

    #ffc-sidebar .ffc-nav {
        flex-shrink: 0;
    }

    #ffc-sidebar .ffc-sidebar-foot {
        display: none;
    }

    #ffc-home {
        padding: 0 17px 20px;
    }
}

</style>
"""


def icon(kind):
    return (
        '<svg viewBox="0 0 24 24" aria-hidden="true">'
        f'<path d="{ICON_PATHS[kind]}"/>'
        "</svg>"
    )


def total(data, column):
    """Keep unknown measurements unknown."""
    return pd.to_numeric(
        data[column],
        errors="coerce",
    ).sum(min_count=1)


def figure_card(label, value, kind):
    """Keep the helper imported by the existing Progress page."""
    symbol = icon(
        {
            "trees": "tree",
            "area": "leaf",
            "hedge": "hedge",
            "projects": "people",
        }.get(kind, "info")
    )

    st.markdown(
        f'<div class="home-figure {escape(kind)}">'
        '<div class="home-figure-top">'
        f'<span class="home-figure-icon">{symbol}</span>'
        '<div class="home-figure-text">'
        f'<div class="home-figure-value">{escape(str(value))}</div>'
        f'<div class="home-figure-label">{escape(label)}</div>'
        "</div></div></div>",
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner=False, max_entries=24)
def read_image(path_string, modified_ns):
    """Cache image encoding and refresh when the file changes."""
    encoded = base64.b64encode(
        Path(path_string).read_bytes()
    ).decode("ascii")

    return "data:image/png;base64," + encoded


def image_url(filename):
    path = IMAGE_DIR / filename

    if not path.is_file():
        return ""

    return read_image(
        str(path),
        path.stat().st_mtime_ns,
    )


def page_link(page):
    return "?page=" + quote(page, safe="")


def format_value(value, unit=""):
    if pd.isna(value):
        return "Not recorded"

    if unit:
        return f"{value:,.1f}{unit}"

    return f"{value:,.0f}"


def build_sidebar():
    links = []

    for label, page, symbol in NAVIGATION:
        active = label == "Home"
        classes = "ffc-nav ffc-active" if active else "ffc-nav"
        current = ' aria-current="page"' if active else ""

        links.append(
            f'<a class="{classes}" '
            f'href="{page_link(page)}" target="_self"{current}>'
            + icon(symbol)
            + f"<span>{escape(label)}</span>"
            + "</a>"
        )

    brand_icon = (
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
    )

    return (
        '<aside id="ffc-sidebar">'
        '<a class="ffc-brand" href="?page=Home" target="_self">'
        + brand_icon
        + "<div>"
        + "<strong>FOREST FOR<br>CORNWALL</strong>"
        + "<small>EXPLORER</small>"
        + "</div></a>"
        + '<nav aria-label="Main navigation">'
        + "".join(links)
        + "</nav>"
        + '<div class="ffc-sidebar-foot">Research dashboard</div>'
        + "</aside>"
    )



def build_hero():
    terrain = image_url("Sculpted 3D Cornwall Terrain Map-1.png")

    # Also accept the duplicate filename created by some downloads.
    if not terrain:
        terrain = image_url("Sculpted 3D Cornwall Terrain Map-1(1).png")

    artwork = ""

    if terrain:
        artwork = (
            '<div class="ffc-visual" aria-hidden="true">'
            f'<img src="{terrain}" alt=""/>'
            "</div>"
        )

    return (
        '<section class="ffc-hero">'
        + artwork
        + '<div class="ffc-copy">'
        + '<p class="ffc-kicker">'
        + "TREES. PEOPLE. THRIVING PLACES."
        + "</p>"
        + '<h1 class="ffc-title">'
        + "A growing<br>future for<br>"
        + 'Cornwall<span class="ffc-dot">.</span>'
        + "</h1>"
        + '<p class="ffc-intro">'
        + "Forest for Cornwall is a long-term programme creating more "
        + "trees, wilder places and healthier communities across Cornwall. "
        + "Explore our interactive map, discover the stories behind the "
        + "projects and see the difference a growing Cornwall can make."
        + "</p>"
        + '<a class="ffc-cta" href="?page=Explore" target="_self">'
        + "Explore the map "
        + '<span aria-hidden="true">→</span>'
        + "</a>"
        + "</div></section>"
    )



def build_totals(projects):
    figures = [
        (
            "Recorded trees",
            total(projects, "Number of Trees"),
            "",
            "tree",
        ),
        (
            "Gross project area",
            total(projects, "Gross Area (Ha)"),
            " ha",
            "leaf",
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
            "people",
        ),
    ]

    cards = []

    for label, value, unit, symbol in figures:
        cards.append(
            '<div class="ffc-total">'
            + icon(symbol)
            + "<div><strong>"
            + escape(format_value(value, unit))
            + "</strong><small>"
            + escape(label)
            + "</small></div></div>"
        )

    return (
        '<section class="ffc-totals" aria-label="Recorded delivery">'
        + "".join(cards)
        + "</section>"
    )


def build_photo_links():
    definitions = [
        (
            "Landscape",
            "Landscape",
            "Cornish Moorland and Granite Tors-3.png",
        ),
        (
            "Water",
            "Water",
            "Tranquil wooded river landscape-2.png",
        ),
        (
            "People",
            "People & Access",
            "Adult and child on a coastal path-4.png",
        ),
    ]

    cards = []

    for title, page, filename in definitions:
        url = image_url(filename)

        picture = (
            f'<img src="{url}" alt="" loading="lazy"/>'
            if url
            else ""
        )

        cards.append(
            '<a class="ffc-photo" '
            f'href="{page_link(page)}" target="_self">'
            + picture
            + '<div class="ffc-photo-copy">'
            + "<small>Explore</small>"
            + f"<h2>{escape(title)}</h2>"
            + "</div>"
            + '<span class="ffc-photo-arrow" aria-hidden="true">→</span>'
            + "</a>"
        )

    return (
        '<section class="ffc-grid" aria-label="Explore the themes">'
        + "".join(cards)
        + "</section>"
    )


def build_questions():
    definitions = [
        (
            "Where have we planted?",
            "Explore",
            "Explore the location and context of planting across Cornwall.",
            "tree",
        ),
        (
            "Who lives nearby?",
            "People & Access",
            "Explore communities, access indicators and local context.",
            "people",
        ),
        (
            "What could change?",
            "Projections",
            "Explore possible future delivery and different scenarios.",
            "sprout",
        ),
    ]

    cards = []

    for title, page, description, symbol in definitions:
        cards.append(
            '<a class="ffc-question" '
            f'href="{page_link(page)}" target="_self">'
            + icon(symbol)
            + "<div>"
            + f"<h3>{escape(title)}</h3>"
            + f"<p>{escape(description)}</p>"
            + "</div>"
            + '<span class="ffc-arrow" aria-hidden="true">→</span>'
            + "</a>"
        )

    return (
        '<section class="ffc-section">'
        '<p class="ffc-kicker">START WITH A QUESTION</p>'
        "<h2>Explore key questions about Cornwall’s forests</h2>"
        '<p class="ffc-subtitle">'
        "Use these entry points to explore the data and stories "
        "across the programme."
        "</p>"
        '<div class="ffc-grid">'
        + "".join(cards)
        + "</div></section>"
    )


def build_evidence():
    definitions = [
        (
            "Recorded delivery",
            "Progress",
            "home_recorded_delivery_layers.png",
            "Projects, trees and hedgerows recorded across Cornwall.",
        ),
        (
            "Spatial context",
            "Landscape",
            'River-linked Cornish landscape and village.png',
            "Explore landscape, environmental and community context.",
        ),
        (
            "Conditional scenarios",
            "Projections",
            'home_conditional_planting_scenarios.png',
            "Explore how future delivery could look under different scenarios.",
        ),
    ]

    cards = []

    for title, page, filename, description in definitions:
        url = image_url(filename)

        picture = (
            f'<img src="{url}" alt="" loading="lazy"/>'
            if url
            else ""
        )

        cards.append(
            '<a class="ffc-evidence" '
            f'href="{page_link(page)}" target="_self">'
            + picture
            + '<div class="ffc-evidence-copy">'
            + f"<h3>{escape(title)}</h3>"
            + f"<p>{escape(description)}</p>"
            + '<span class="ffc-arrow" aria-hidden="true">→</span>'
            + "</div></a>"
        )

    methods_link = (
        '<a class="ffc-methods" '
        f'href="{page_link("About & Methods")}" target="_self">'
        + icon("document")
        + "View methods "
        + '<span aria-hidden="true">→</span>'
        + "</a>"
    )

    return (
        '<section class="ffc-section">'
        '<p class="ffc-kicker">UNDERSTANDING THE EVIDENCE</p>'
        '<div class="ffc-section-heading">'
        "<div>"
        "<h2>From data to insight</h2>"
        '<p class="ffc-subtitle">'
        "Explore the different layers of evidence used in "
        "Forest for Cornwall, and how they inform the maps and analysis."
        "</p></div>"
        + methods_link
        + "</div>"
        + '<div class="ffc-grid">'
        + "".join(cards)
        + "</div></section>"
    )


def home(all_projects, mapped):
    """Render the full Home page."""
    breadcrumb = (
        '<div class="ffc-topline">'
        "<span>Forest for Cornwall <b>›</b> Home</span>"
        '<span class="ffc-badge">Research explorer</span>'
        "</div>"
    )

    coverage = (
        f"{len(mapped):,} of {len(all_projects):,} projects have usable "
        "map coordinates. Totals include all supplied records. "
        "Gross project area is not canopy gain. "
        "Artwork is illustrative, not measured geography or a prediction."
    )

    footer = (
        '<div class="ffc-footer">'
        f"<p>{escape(coverage)}</p>"
        "<small>FOREST FOR CORNWALL / EXPLORER</small>"
        "</div>"
    )

    body = (
        build_sidebar()
        + '<main id="ffc-home">'
        + breadcrumb
        + build_hero()
        + build_totals(all_projects)
        + build_photo_links()
        + build_questions()
        + build_evidence()
        + footer
        + "</main>"
    )

    st.markdown(
        HOME_STYLE + body,
        unsafe_allow_html=True,
    )

    required_images = [
        "Sculpted 3D Cornwall Terrain Map-1.png",
        "Cornish Moorland and Granite Tors-3.png",
        "Tranquil wooded river landscape-2.png",
        "Adult and child on a coastal path-4.png",
        "home_recorded_delivery_layers.png",
        'River-linked Cornish landscape and village.png',
        'home_conditional_planting_scenarios.png',
    ]

    missing = [
        filename
        for filename in required_images
        if not (IMAGE_DIR / filename).is_file()
    ]

    if missing:
        st.warning(
            "Missing from app/assets/images/: "
            + "; ".join(missing)
        )

HERO_IMAGE_VISIBLE_CSS = '\n<style>\n#ffc-home .ffc-hero::before {\n    content: none !important;\n    display: none !important;\n}\n\n#ffc-home .ffc-hero {\n    display: grid !important;\n    grid-template-columns: minmax(0, 35fr) minmax(0, 65fr) !important;\n    column-gap: 18px !important;\n    align-items: center !important;\n    min-height: 0 !important;\n    padding: 25px 0 20px !important;\n    overflow: visible !important;\n}\n\n#ffc-home .ffc-copy {\n    grid-column: 1;\n    grid-row: 1;\n    position: relative !important;\n    width: 100% !important;\n    max-width: 100% !important;\n    min-width: 0 !important;\n    z-index: 2 !important;\n}\n\n#ffc-home .ffc-title {\n    font-size: clamp(42px, 4.8vw, 74px) !important;\n    line-height: 1.01 !important;\n    letter-spacing: -.06em !important;\n}\n\n#ffc-home .ffc-intro {\n    max-width: 350px !important;\n    width: 100% !important;\n    font-size: 14px !important;\n    line-height: 1.6 !important;\n}\n\n/* Larger artwork, without cropping the picture. */\n#ffc-home .ffc-visual {\n    grid-column: 2;\n    grid-row: 1;\n    position: relative !important;\n    inset: auto !important;\n    display: block !important;\n    width: calc(100% + 24px) !important;\n    max-width: none !important;\n    height: auto !important;\n    min-width: 0 !important;\n    margin: 0 -24px 0 0 !important;\n    overflow: visible !important;\n    z-index: 0 !important;\n    pointer-events: none;\n    transform: translateY(-12px);\n}\n\n#ffc-home .ffc-visual > img {\n    display: block !important;\n    width: 100% !important;\n    max-width: 100% !important;\n    height: auto !important;\n    max-height: none !important;\n    object-fit: contain !important;\n    opacity: 1 !important;\n    visibility: visible !important;\n    border: 0 !important;\n    border-radius: 0 !important;\n    mix-blend-mode: multiply;\n}\n\n#ffc-home .ffc-visual::after {\n    content: "";\n    position: absolute;\n    inset: 0;\n    pointer-events: none;\n    background:\n        linear-gradient(\n            90deg,\n            #f7f6f0 0%,\n            rgba(247,246,240,0) 6%\n        ),\n        linear-gradient(\n            270deg,\n            #f7f6f0 0%,\n            rgba(247,246,240,0) 5%\n        ),\n        linear-gradient(\n            180deg,\n            #f7f6f0 0%,\n            rgba(247,246,240,0) 5%\n        ),\n        linear-gradient(\n            0deg,\n            #f7f6f0 0%,\n            rgba(247,246,240,0) 5%\n        );\n}\n\n/* Show complete evidence illustrations in equal-height frames. */\n#ffc-home .ffc-evidence > img {\n    width: 100% !important;\n    height: clamp(145px, 12.8vw, 190px) !important;\n    object-fit: contain !important;\n    object-position: center !important;\n    background: #f7f6f0 !important;\n    display: block !important;\n}\n\n@media (max-width: 1100px) and (min-width: 851px) {\n    #ffc-home .ffc-title {\n        font-size: clamp(38px, 4.5vw, 52px) !important;\n    }\n\n    #ffc-home .ffc-intro {\n        font-size: 13px !important;\n    }\n}\n\n@media (max-width: 850px) {\n    #ffc-home .ffc-hero {\n        grid-template-columns: 1fr !important;\n        row-gap: 15px !important;\n        padding: 25px 0 18px !important;\n    }\n\n    #ffc-home .ffc-copy {\n        grid-column: 1;\n        grid-row: 1;\n    }\n\n    #ffc-home .ffc-title {\n        font-size: clamp(44px, 8vw, 70px) !important;\n    }\n\n    #ffc-home .ffc-intro {\n        max-width: 510px !important;\n        font-size: 15px !important;\n    }\n\n    #ffc-home .ffc-visual {\n        grid-column: 1;\n        grid-row: 2;\n        width: 100% !important;\n        max-width: 700px !important;\n        height: auto !important;\n        margin: 0 !important;\n        justify-self: center;\n        transform: none;\n    }\n\n    #ffc-home .ffc-evidence > img {\n        height: 210px !important;\n    }\n}\n</style>\n'
HOME_STYLE += HERO_IMAGE_VISIBLE_CSS


SCENARIO_CARD_FIT_CSS = '\n<style>\n/* Equal image frames keep all three card headings aligned. */\n#ffc-home .ffc-evidence > img {\n    display: block !important;\n    width: 100% !important;\n    height: clamp(145px, 12.8vw, 190px) !important;\n    margin: 0 !important;\n    padding: 0 !important;\n    border-radius: 7px !important;\n}\n\n/* Fill the scenario frame without distorting the artwork. */\n#ffc-home .ffc-evidence:last-child > img {\n    object-fit: cover !important;\n    object-position: center 48% !important;\n}\n\n#ffc-home .ffc-evidence-copy {\n    padding-top: 12px !important;\n}\n\n@media (max-width: 850px) {\n    #ffc-home .ffc-evidence > img {\n        height: 210px !important;\n    }\n}\n</style>\n'
HOME_STYLE += SCENARIO_CARD_FIT_CSS
