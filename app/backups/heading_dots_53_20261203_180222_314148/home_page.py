"""
Forest for Cornwall Explorer — Home page.

Introduce the planting record and help users explore delivery,
landscape context, communities and future delivery scenarios.

Headline figures use the supplied project records.
The artwork is illustrative and is not an analytical map.
"""

from pathlib import Path
from html import escape
from urllib.parse import quote
import base64
import mimetypes

import pandas as pd
import streamlit as st


APP_DIR = Path(__file__).resolve().parent
IMAGE_DIR = APP_DIR / "assets" / "images"

PAPER = "#f7f6f0"
FOREST = "#153d32"
SAGE = "#83965a"
TEAL = "#387f78"
GOLD = "#b18b4c"


NAVIGATION = [
    ("Home", "Home"),
    ("Explore", "Explore"),
    ("Progress", "Progress"),
    ("Delivery", "Delivery & Distribution"),
    ("Landscape", "Landscape"),
    ("Water", "Water"),
    ("Nature Recovery", "Nature Recovery"),
    ("People & Access", "People & Access"),
    ("Community", "Community"),
    ("Clustering", "Clustering"),
    ("Scenarios", "Projections"),
    ("Climate", "Climate"),
    ("Methods", "About & Methods"),
]


def page_link(page):
    return "?page=" + quote(page, safe="")


def total(data, column):
    """Keep this helper available to the existing Progress page."""
    if column not in data.columns:
        return float("nan")

    values = pd.to_numeric(data[column], errors="coerce")
    return values.sum(min_count=1)


def figure_card(label, value, kind):
    """Keep the existing Progress page's imported helper available."""
    safe_kind = escape(str(kind), quote=True)

    st.markdown(
        f'<div class="home-figure {safe_kind}">'
        '<div class="home-figure-top">'
        '<div class="home-figure-text">'
        f'<div class="home-figure-value">{escape(str(value))}</div>'
        f'<div class="home-figure-label">{escape(str(label))}</div>'
        "</div></div></div>",
        unsafe_allow_html=True,
    )


def format_value(value, unit=""):
    if pd.isna(value):
        return "Not recorded"

    if unit:
        return f"{value:,.1f}{unit}"

    return f"{value:,.0f}"


@st.cache_data(show_spinner=False, max_entries=24)
def read_image(path_string, modified_ns):
    path = Path(path_string)
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def find_image(*filenames, words=()):
    """
    Prefer exact filenames.

    The optional word search accommodates the existing river image's
    filename without requiring it to be renamed.
    """
    for filename in filenames:
        path = IMAGE_DIR / filename

        if path.is_file():
            return path

    if words and IMAGE_DIR.is_dir():
        matches = [
            path
            for path in IMAGE_DIR.iterdir()
            if path.is_file()
            and path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
            and all(word.lower() in path.stem.lower() for word in words)
        ]

        if len(matches) == 1:
            return matches[0]

    return None


def image_tag(path, alt="", css_class="", lazy=True):
    if path is None:
        return ""

    url = read_image(str(path), path.stat().st_mtime_ns)
    loading = ' loading="lazy"' if lazy else ""

    return (
        f'<img class="{escape(css_class, quote=True)}" '
        f'src="{url}" alt="{escape(alt, quote=True)}"'
        f"{loading}/>"
    )


HOME_STYLE = """
<style>
:root {
    --ffc-rail: 210px;
}

.stApp {
    background: #f7f6f0 !important;
}

.site-nav,
.st-key-page_guidance_intro,
header[data-testid="stHeader"] {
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
    max-width: 1480px;
    margin: 0 auto;
    padding: 0 clamp(22px, 3vw, 48px) 28px;
    color: #153d32;
}

#ffc-home a,
#ffc-sidebar a {
    text-decoration: none !important;
}

#ffc-home a:focus-visible,
#ffc-sidebar a:focus-visible {
    outline: 3px solid #b2c76b;
    outline-offset: 5px;
}

#ffc-sidebar {
    position: fixed;
    inset: 0 auto 0 0;
    width: var(--ffc-rail);
    padding: 30px 16px 22px;
    overflow-y: auto;
    background: #12372d;
    color: #f7f6f0;
    z-index: 1000;
}

#ffc-sidebar .ffc-brand {
    display: block;
    padding: 0 13px 28px;
    color: #f7f6f0 !important;
}

#ffc-sidebar .ffc-brand-mark {
    display: block;
    width: 38px;
    height: 5px;
    margin-bottom: 20px;
    border-radius: 4px;
    background: #cddd79;
}

#ffc-sidebar .ffc-brand strong {
    display: block;
    font-size: 16px;
    font-weight: 600;
    line-height: 1.4;
    letter-spacing: .09em;
}

#ffc-sidebar .ffc-brand small {
    display: block;
    margin-top: 8px;
    color: #cddd79;
    font-size: 9px;
    letter-spacing: .29em;
}

#ffc-sidebar nav {
    display: grid;
    gap: 4px;
}

#ffc-sidebar .ffc-nav {
    display: flex;
    align-items: center;
    min-height: 39px;
    padding: 10px 14px;
    border-radius: 22px;
    color: #e1e8de !important;
    font-size: 12px;
    line-height: 1.4;
}

#ffc-sidebar .ffc-nav:hover {
    background: #254c3e;
}

#ffc-sidebar .ffc-active {
    background: #cddd79 !important;
    color: #163a2e !important;
    font-weight: 600;
}

#ffc-sidebar .ffc-sidebar-foot {
    margin: 26px 13px 0;
    padding-top: 17px;
    border-top: 1px solid #3d5b4e;
    color: #b8c8ba;
    font-size: 10px;
    line-height: 1.7;
}

#ffc-home .ffc-topline {
    min-height: 54px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
    border-bottom: 1px solid #dce0d3;
    color: #70786a;
    font-size: 11px;
}

#ffc-home .ffc-topline b {
    padding: 0 10px;
    font-weight: 400;
}

#ffc-home .ffc-badge {
    padding: 5px 11px;
    border: 1px solid #d8ddcf;
    border-radius: 20px;
    white-space: nowrap;
    font-size: 10px;
}

#ffc-home .ffc-hero {
    display: grid;
    grid-template-columns: minmax(0, .9fr) minmax(0, 1.4fr);
    align-items: center;
    gap: 24px;
    padding: 38px 0 28px;
}

#ffc-home .ffc-copy {
    min-width: 0;
    position: relative;
    z-index: 1;
}

#ffc-home .ffc-kicker {
    margin: 0 0 13px !important;
    padding: 0 !important;
    color: #387f78 !important;
    font-size: 10px !important;
    font-weight: 600 !important;
    letter-spacing: .17em;
    line-height: 1.6 !important;
}

#ffc-home .ffc-title,
#ffc-home .ffc-title span {
    background: transparent !important;
    color: #153d32 !important;
    -webkit-text-fill-color: #153d32 !important;
    text-shadow: none !important;
}

#ffc-home .ffc-title {
    margin: 0 0 20px !important;
    padding: 0 !important;
    font-size: clamp(44px, 5.1vw, 78px) !important;
    font-weight: 700 !important;
    line-height: 1.02 !important;
    letter-spacing: -.065em !important;
    overflow-wrap: normal !important;
}

#ffc-home .ffc-title .ffc-dot {
    color: #aabd64 !important;
    -webkit-text-fill-color: #aabd64 !important;
}

#ffc-home .ffc-intro {
    max-width: 380px;
    margin: 0 0 24px !important;
    color: #626e60 !important;
    font-size: 14px !important;
    line-height: 1.75 !important;
    font-weight: 400 !important;
}

#ffc-home .ffc-cta {
    display: inline-flex;
    align-items: center;
    gap: 26px;
    padding: 12px 21px;
    border-radius: 28px;
    background: #cddd79;
    color: #173b2f !important;
    font-size: 12px;
    font-weight: 600;
}

#ffc-home .ffc-cta:hover {
    background: #bfd16d;
}

#ffc-home .ffc-cta span {
    font-size: 21px;
    line-height: 1;
}

#ffc-home .ffc-art {
    position: relative;
    min-width: 0;
    margin: 0;
    isolation: isolate;
}

#ffc-home .ffc-art img {
    display: block;
    width: 100%;
    height: auto;
    object-fit: contain;
    mix-blend-mode: multiply;
    border: 0;
    border-radius: 0;
}

#ffc-home .ffc-art::after {
    content: "";
    position: absolute;
    inset: 0;
    pointer-events: none;
    background:
        linear-gradient(to right, #f7f6f0, transparent 5%, transparent 95%, #f7f6f0),
        linear-gradient(to bottom, #f7f6f0, transparent 5%, transparent 95%, #f7f6f0);
}

#ffc-home .ffc-totals {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 18px;
    margin: 0 0 30px;
    padding: 21px 0;
    border-top: 1px solid #dce0d3;
    border-bottom: 1px solid #dce0d3;
}

#ffc-home .ffc-total {
    padding: 0 18px;
    border-left: 1px solid #dce0d3;
}

#ffc-home .ffc-total:first-child {
    padding-left: 0;
    border-left: 0;
}

#ffc-home .ffc-total strong {
    display: block;
    color: #153d32;
    font-size: clamp(24px, 2.5vw, 36px);
    font-weight: 600;
    line-height: 1.15;
    letter-spacing: -.05em;
}

#ffc-home .ffc-total small {
    display: block;
    margin-top: 7px;
    color: #697361;
    font-size: 11px;
    line-height: 1.5;
}

#ffc-home .ffc-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 20px;
}

#ffc-home .ffc-photo {
    position: relative;
    display: block;
    height: clamp(175px, 16vw, 240px);
    overflow: hidden;
    border-radius: 12px;
    background: #355e4b;
}

#ffc-home .ffc-photo img {
    display: block;
    width: 100%;
    height: 100%;
    object-fit: cover;
    transition: transform .25s ease;
}

#ffc-home .ffc-photo:hover img {
    transform: scale(1.025);
}

#ffc-home .ffc-photo::after {
    content: "";
    position: absolute;
    inset: 0;
    background: linear-gradient(
        to bottom,
        transparent 25%,
        rgba(12, 37, 27, .78)
    );
}

#ffc-home .ffc-photo-copy {
    position: absolute;
    left: 21px;
    right: 48px;
    bottom: 20px;
    z-index: 1;
}

#ffc-home .ffc-photo-copy small {
    color: #eef0e6;
    font-size: 10px;
    letter-spacing: .08em;
}

#ffc-home .ffc-photo-copy h2 {
    margin: 5px 0 0 !important;
    padding: 0 !important;
    color: #ffffff !important;
    font-size: 26px !important;
    font-weight: 500 !important;
    line-height: 1.15 !important;
    letter-spacing: -.04em;
}

#ffc-home .ffc-photo-arrow {
    position: absolute;
    right: 18px;
    bottom: 21px;
    z-index: 1;
    color: white;
    font-size: 24px;
}

#ffc-home .ffc-section {
    margin-top: 40px;
    padding-top: 30px;
    border-top: 1px solid #dce0d3;
}

#ffc-home .ffc-section h2 {
    margin: 0 0 10px !important;
    padding: 0 !important;
    color: #153d32 !important;
    font-size: clamp(25px, 2.5vw, 34px) !important;
    font-weight: 600 !important;
    line-height: 1.2 !important;
    letter-spacing: -.045em;
}

#ffc-home .ffc-subtitle {
    max-width: 690px;
    margin: 0 !important;
    color: #697361 !important;
    font-size: 13px !important;
    font-weight: 400 !important;
    line-height: 1.7 !important;
}

/* The connecting line belongs only to this row. */
#ffc-home .ffc-question-row {
    position: relative;
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 24px;
    isolation: isolate;
    margin-top: 26px;
    padding-top: 22px;
}

#ffc-home .ffc-question-row::before {
    content: "";
    position: absolute;
    top: 0;
    left: 15%;
    right: 15%;
    height: 1px;
    background: linear-gradient(
        to right,
        #9caa72,
        #75a49a,
        #c4a66e
    );
    z-index: -1;
}

#ffc-home .ffc-question {
    --accent: #83965a;
    --tint: #edf0e4;
    position: relative;
    display: flex;
    flex-direction: column;
    min-width: 0;
    min-height: 235px;
    padding: 25px 25px 22px;
    border: 1px solid #e0e3d6;
    border-radius: 19px;
    background: #fbfbf6;
    box-shadow: 0 7px 20px rgba(35, 55, 35, .035);
    transition: transform .2s ease, box-shadow .2s ease;
}

#ffc-home .ffc-question::before {
    content: "";
    position: absolute;
    top: -23px;
    left: calc(50% - 4px);
    width: 8px;
    height: 8px;
    border: 2px solid #f7f6f0;
    border-radius: 50%;
    background: var(--accent);
}

#ffc-home .ffc-question:hover {
    transform: translateY(-3px);
    box-shadow: 0 11px 26px rgba(35, 55, 35, .075);
}

#ffc-home .ffc-question.people {
    --accent: #387f78;
    --tint: #e6efeb;
}

#ffc-home .ffc-question.future {
    --accent: #b18b4c;
    --tint: #f3ecdf;
}

#ffc-home .ffc-question-top {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    margin-bottom: 23px;
}

#ffc-home .ffc-question-category {
    color: var(--accent);
    font-size: 9px;
    font-weight: 600;
    letter-spacing: .16em;
}

#ffc-home .ffc-question-number {
    display: grid;
    place-items: center;
    width: 35px;
    height: 35px;
    border-radius: 50%;
    color: var(--accent);
    background: var(--tint);
    font-size: 12px;
    font-weight: 500;
}

#ffc-home .ffc-question h3 {
    margin: 0 0 10px !important;
    padding: 0 !important;
    color: #153d32 !important;
    font-size: clamp(17px, 1.7vw, 22px) !important;
    font-weight: 600 !important;
    line-height: 1.25 !important;
    letter-spacing: -.035em;
}

#ffc-home .ffc-question p {
    margin: 0 0 23px !important;
    color: #6a7466 !important;
    font-size: 12px !important;
    font-weight: 400 !important;
    line-height: 1.7 !important;
}

#ffc-home .ffc-question-action {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 14px;
    margin-top: auto;
    padding-top: 15px;
    border-top: 1px solid #e5e7dc;
    color: var(--accent);
    font-size: 11px;
    font-weight: 600;
}

#ffc-home .ffc-question-action span {
    font-size: 20px;
    font-weight: 400;
    line-height: 1;
}

#ffc-home .ffc-section-heading {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 24px;
    margin-bottom: 23px;
}

#ffc-home .ffc-methods {
    display: inline-flex;
    align-items: center;
    gap: 16px;
    flex-shrink: 0;
    padding: 10px 16px;
    border: 1px solid #b8c9b8;
    border-radius: 24px;
    color: #397260 !important;
    font-size: 11px;
}

#ffc-home .ffc-evidence {
    display: flex;
    flex-direction: column;
    min-width: 0;
    color: #153d32 !important;
}

#ffc-home .ffc-evidence-picture {
    display: flex;
    align-items: center;
    justify-content: center;
    height: clamp(160px, 15vw, 215px);
    overflow: hidden;
    border-radius: 10px;
    background: #f1f1e8;
}

#ffc-home .ffc-evidence-picture img {
    display: block;
    width: 100%;
    height: 100%;
    object-fit: contain;
    mix-blend-mode: multiply;
}

#ffc-home .ffc-evidence.spatial .ffc-evidence-picture img {
    object-fit: cover;
    mix-blend-mode: normal;
}

#ffc-home .ffc-evidence-copy {
    position: relative;
    padding: 17px 30px 0 0;
}

#ffc-home .ffc-evidence h3 {
    margin: 0 0 7px !important;
    padding: 0 !important;
    color: #153d32 !important;
    font-size: 16px !important;
    font-weight: 600 !important;
    line-height: 1.4 !important;
    letter-spacing: -.025em;
}

#ffc-home .ffc-evidence p {
    margin: 0 !important;
    color: #6a7466 !important;
    font-size: 12px !important;
    font-weight: 400 !important;
    line-height: 1.7 !important;
}

#ffc-home .ffc-evidence-arrow {
    position: absolute;
    top: 15px;
    right: 3px;
    color: #507a60;
    font-size: 21px;
}

#ffc-home .ffc-image-placeholder {
    color: #737c6c;
    font-size: 12px;
    padding: 20px;
    text-align: center;
}

#ffc-home .ffc-footer {
    display: flex !important;
    visibility: visible !important;
    justify-content: space-between;
    align-items: flex-start;
    gap: 24px;
    margin-top: 35px;
    padding-top: 18px;
    border-top: 1px solid #dce0d3;
}

#ffc-home .ffc-footer p {
    max-width: 760px;
    margin: 0 !important;
    color: #78806f !important;
    font-size: 10px !important;
    font-weight: 400 !important;
    line-height: 1.7 !important;
}

#ffc-home .ffc-footer small {
    color: #78806f;
    font-size: 9px;
    letter-spacing: .1em;
    white-space: nowrap;
}

@media (max-width: 1150px) {
    :root {
        --ffc-rail: 185px;
    }

    #ffc-home .ffc-hero {
        gap: 18px;
    }

    #ffc-home .ffc-title {
        font-size: clamp(42px, 5vw, 63px) !important;
    }

    #ffc-home .ffc-intro {
        font-size: 13px !important;
    }

    #ffc-home .ffc-question-row {
        gap: 16px;
    }

    #ffc-home .ffc-question {
        padding: 20px 18px;
    }

    #ffc-home .ffc-total {
        padding-right: 0;
        padding-left: 12px;
    }

    #ffc-home .ffc-total strong {
        font-size: 25px;
    }
}

@media (max-width: 850px) {
    #ffc-home .ffc-hero {
        grid-template-columns: 1fr;
        gap: 18px;
    }

    #ffc-home .ffc-title {
        font-size: clamp(48px, 8vw, 72px) !important;
    }

    #ffc-home .ffc-intro {
        max-width: 530px;
        font-size: 14px !important;
    }

    #ffc-home .ffc-art {
        width: 100%;
        max-width: 700px;
        justify-self: center;
    }

    #ffc-home .ffc-totals {
        grid-template-columns: 1fr 1fr;
        gap: 23px;
    }

    #ffc-home .ffc-total {
        padding: 0;
        border: 0;
    }

    #ffc-home .ffc-grid,
    #ffc-home .ffc-question-row {
        grid-template-columns: 1fr;
    }

    #ffc-home .ffc-question-row {
        padding-top: 0;
        gap: 15px;
    }

    #ffc-home .ffc-question-row::before,
    #ffc-home .ffc-question::before {
        display: none;
    }

    #ffc-home .ffc-question {
        min-height: 0;
        border-left: 3px solid var(--accent);
    }

    #ffc-home .ffc-question-top {
        margin-bottom: 15px;
    }

    #ffc-home .ffc-question h3 {
        font-size: 21px !important;
    }

    #ffc-home .ffc-photo {
        height: 225px;
    }

    #ffc-home .ffc-evidence-picture {
        height: 225px;
    }

    #ffc-home .ffc-evidence {
        margin-bottom: 12px;
    }

    #ffc-home .ffc-section-heading,
    #ffc-home .ffc-footer {
        flex-direction: column;
        align-items: flex-start;
        gap: 16px;
    }
}

@media (max-width: 600px) {
    :root {
        --ffc-rail: 0px;
    }

    #ffc-sidebar {
        position: relative;
        width: 100%;
        padding: 17px;
        overflow: visible;
    }

    #ffc-sidebar .ffc-brand {
        padding: 0 0 16px;
    }

    #ffc-sidebar .ffc-brand-mark {
        display: none;
    }

    #ffc-sidebar .ffc-brand strong {
        font-size: 13px;
    }

    #ffc-sidebar .ffc-brand strong br {
        display: none;
    }

    #ffc-sidebar .ffc-brand small {
        margin-top: 4px;
    }

    #ffc-sidebar nav {
        display: flex;
        gap: 5px;
        overflow-x: auto;
        padding-bottom: 4px;
    }

    #ffc-sidebar .ffc-nav {
        flex-shrink: 0;
        min-height: 35px;
        padding: 8px 13px;
        font-size: 11px;
    }

    #ffc-sidebar .ffc-sidebar-foot {
        display: none;
    }

    #ffc-home {
        padding: 0 19px 24px;
    }

    #ffc-home .ffc-badge {
        display: none;
    }

    #ffc-home .ffc-hero {
        padding-top: 28px;
    }

    #ffc-home .ffc-total strong {
        font-size: 27px;
    }

    #ffc-home .ffc-section {
        margin-top: 30px;
        padding-top: 25px;
    }
}

@media (prefers-reduced-motion: reduce) {
    #ffc-home * {
        transition: none !important;
    }
}
</style>
"""


def build_sidebar():
    links = []

    for label, page in NAVIGATION:
        active = label == "Home"
        css_class = "ffc-nav ffc-active" if active else "ffc-nav"
        current = ' aria-current="page"' if active else ""

        links.append(
            f'<a class="{css_class}" '
            f'href="{page_link(page)}" target="_self"{current}>'
            f"{escape(label)}</a>"
        )

    return (
        '<aside id="ffc-sidebar">'
        '<a class="ffc-brand" href="?page=Home" target="_self">'
        '<span class="ffc-brand-mark" aria-hidden="true"></span>'
        "<strong>FOREST FOR<br>CORNWALL</strong>"
        "<small>EXPLORER</small>"
        "</a>"
        '<nav aria-label="Main navigation">'
        + "".join(links)
        + "</nav>"
        '<div class="ffc-sidebar-foot">'
        "Explore the planting record.<br>"
        "Understand the wider context."
        "</div></aside>"
    )


def build_hero():
    terrain = find_image(
        "Sculpted 3D Cornwall Terrain Map-1.png",
        "Sculpted 3D Cornwall Terrain Map-1(1).png",
        "home_cornwall_terrain.png",
    )

    artwork = ""

    if terrain is not None:
        artwork = (
            '<figure class="ffc-art">'
            + image_tag(
                terrain,
                alt="Illustrative terrain artwork of Cornwall.",
                lazy=False,
            )
            + "</figure>"
        )

    return (
        '<section class="ffc-hero">'
        '<div class="ffc-copy">'
        '<p class="ffc-kicker">TREES. PEOPLE. THRIVING PLACES.</p>'
        '<h1 class="ffc-title">'
        "A growing<br>future for<br>"
        'Cornwall<span class="ffc-dot">.</span>'
        "</h1>"
        '<p class="ffc-intro">'
        "Forest for Cornwall is a long-term programme creating more "
        "trees, wilder places and healthier communities across Cornwall. "
        "Explore our interactive map, discover the stories behind the "
        "projects and see the difference a growing Cornwall can make."
        "</p>"
        '<a class="ffc-cta" href="?page=Explore" target="_self">'
        'Explore the map <span aria-hidden="true">→</span>'
        "</a>"
        "</div>"
        + artwork
        + "</section>"
    )


def build_totals(all_projects):
    figures = [
        (
            "Recorded trees",
            total(all_projects, "Number of Trees"),
            "",
        ),
        (
            "Gross project area",
            total(all_projects, "Gross Area (Ha)"),
            " ha",
        ),
        (
            "Recorded hedgerow",
            total(all_projects, "Hedgerow Planted (m)") / 1000,
            " km",
        ),
        (
            "Projects",
            len(all_projects),
            "",
        ),
    ]

    cards = []

    for label, value, unit in figures:
        cards.append(
            '<div class="ffc-total">'
            f"<strong>{format_value(value, unit)}</strong>"
            f"<small>{escape(label)}</small>"
            "</div>"
        )

    return (
        '<section class="ffc-totals" aria-label="Recorded delivery">'
        + "".join(cards)
        + "</section>"
    )


def build_photo_links():
    themes = [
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

    for title, page, filename in themes:
        photo = image_tag(find_image(filename))

        cards.append(
            f'<a class="ffc-photo" href="{page_link(page)}" target="_self">'
            + photo
            + '<div class="ffc-photo-copy">'
            "<small>EXPLORE</small>"
            f"<h2>{escape(title)}</h2>"
            "</div>"
            '<span class="ffc-photo-arrow" aria-hidden="true">↗</span>'
            "</a>"
        )

    return (
        '<section class="ffc-grid" aria-label="Explore the themes">'
        + "".join(cards)
        + "</section>"
    )


def build_questions():
    questions = [
        {
            "class": "place",
            "number": "01",
            "category": "PLACE",
            "title": "Where have we planted?",
            "description": (
                "Explore recorded project locations and see how "
                "planting sits within Cornwall’s wider landscape."
            ),
            "action": "Open the map",
            "page": "Explore",
        },
        {
            "class": "people",
            "number": "02",
            "category": "PEOPLE",
            "title": "Who lives nearby?",
            "description": (
                "Compare planting with population, deprivation "
                "and the characteristics of surrounding communities."
            ),
            "action": "Explore communities",
            "page": "People & Access",
        },
        {
            "class": "future",
            "number": "03",
            "category": "POSSIBILITIES",
            "title": "What could change?",
            "description": (
                "Choose your assumptions and explore how future "
                "recorded delivery could develop."
            ),
            "action": "Try a scenario",
            "page": "Projections",
        },
    ]

    cards = []

    for item in questions:
        cards.append(
            f'<a class="ffc-question {item["class"]}" '
            f'href="{page_link(item["page"])}" target="_self">'
            '<div class="ffc-question-top">'
            f'<span class="ffc-question-category">{item["category"]}</span>'
            f'<span class="ffc-question-number">{item["number"]}</span>'
            "</div>"
            f'<h3>{escape(item["title"])}</h3>'
            f'<p>{escape(item["description"])}</p>'
            '<div class="ffc-question-action">'
            f'{escape(item["action"])}'
            '<span aria-hidden="true">→</span>'
            "</div></a>"
        )

    return (
        '<section class="ffc-section">'
        '<p class="ffc-kicker">START WITH A QUESTION</p>'
        "<h2>Three ways to explore.</h2>"
        '<p class="ffc-subtitle">'
        "Start with a place, a community or a future possibility. "
        "Each route offers a different view of Cornwall’s planting record."
        "</p>"
        '<div class="ffc-question-row">'
        + "".join(cards)
        + "</div></section>"
    )


def build_evidence():
    delivery_image = find_image(
        "home_recorded_delivery_layers.png",
        "home_recorded_delivery.png",
        "Annotated woodland and estuary map-11.png",
    )

    spatial_image = find_image(
        "River-linked Cornish landscape and village.png",
        words=("river", "cornish", "landscape", "village"),
    )

    if spatial_image is None:
        spatial_image = find_image(
            "home_spatial_context_terrain.png",
            "Aerial woodland, farmland, and estuary-10.png",
        )

    scenario_image = find_image(
        "home_scenarios_wide.png",
        "home_conditional_planting_scenarios.png",
        "home_conditional_scenarios.png",
    )

    items = [
        (
            "delivery",
            "Recorded delivery",
            "Progress",
            delivery_image,
            "Explore recorded projects, trees, project area and hedgerows.",
        ),
        (
            "spatial",
            "Spatial context",
            "Landscape",
            spatial_image,
            "Understand the landscape and community context around planting.",
        ),
        (
            "scenarios",
            "Conditional scenarios",
            "Projections",
            scenario_image,
            "Explore possible future delivery under your chosen assumptions.",
        ),
    ]

    cards = []

    for css_class, title, page, path, description in items:
        picture = image_tag(path)

        if not picture:
            picture = (
                '<span class="ffc-image-placeholder">'
                "Illustration unavailable"
                "</span>"
            )

        cards.append(
            f'<a class="ffc-evidence {css_class}" '
            f'href="{page_link(page)}" target="_self">'
            '<div class="ffc-evidence-picture">'
            + picture
            + "</div>"
            '<div class="ffc-evidence-copy">'
            f"<h3>{escape(title)}</h3>"
            f"<p>{escape(description)}</p>"
            '<span class="ffc-evidence-arrow" aria-hidden="true">↗</span>'
            "</div></a>"
        )

    return (
        '<section class="ffc-section">'
        '<p class="ffc-kicker">UNDERSTANDING THE EVIDENCE</p>'
        '<div class="ffc-section-heading">'
        "<div>"
        "<h2>From data to insight.</h2>"
        '<p class="ffc-subtitle">'
        "Explore what has been recorded, the places around it "
        "and the assumptions behind future scenarios."
        "</p></div>"
        f'<a class="ffc-methods" href="{page_link("About & Methods")}" '
        'target="_self">View methods <span aria-hidden="true">→</span></a>'
        "</div>"
        '<div class="ffc-grid">'
        + "".join(cards)
        + "</div></section>"
    )


def home(all_projects, mapped):
    """Render the Home page without changing any project data."""
    breadcrumb = (
        '<div class="ffc-topline">'
        "<span>Forest for Cornwall <b>›</b> Home</span>"
        '<span class="ffc-badge">Research explorer</span>'
        "</div>"
    )

    coverage = (
        f"{len(mapped):,} of {len(all_projects):,} projects have usable "
        "map coordinates. Headline totals include all supplied project "
        "records. Gross project area is not canopy gain. "
        "Artwork is illustrative. Spatial context does not establish "
        "public access or measured environmental benefit."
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

    st.markdown(HOME_STYLE + body, unsafe_allow_html=True)

    required = [
        "Sculpted 3D Cornwall Terrain Map-1.png",
        "Cornish Moorland and Granite Tors-3.png",
        "Tranquil wooded river landscape-2.png",
        "Adult and child on a coastal path-4.png",
    ]

    missing = [
        filename
        for filename in required
        if find_image(filename) is None
    ]

    if missing:
        st.warning(
            "Home page images missing from app/assets/images/: "
            + "; ".join(missing)
        )
# HOME_EVIDENCE_IMAGE_BLEND
HOME_STYLE += """
<style>
#ffc-home .ffc-evidence,
#ffc-home .ffc-evidence-picture {
    background: transparent !important;
    border: none !important;
    border-radius: 0 !important;
    box-shadow: none !important;
}

#ffc-home .ffc-evidence-picture {
    position: relative;
    isolation: isolate;
    overflow: hidden;
}

#ffc-home .ffc-evidence-picture img,
#ffc-home .ffc-evidence.spatial .ffc-evidence-picture img {
    display: block;
    width: 100%;
    height: 100%;
    padding: 0;
    object-fit: contain !important;
    object-position: center;
    mix-blend-mode: multiply !important;
    border: none !important;
    border-radius: 0 !important;
}

/* Fade the image edges into the Home page background. */
#ffc-home .ffc-evidence-picture::after {
    content: "";
    position: absolute;
    inset: 0;
    z-index: 1;
    pointer-events: none;
    background:
        linear-gradient(
            to right,
            #f7f6f0 0%,
            rgba(247,246,240,0) 9%,
            rgba(247,246,240,0) 91%,
            #f7f6f0 100%
        ),
        linear-gradient(
            to bottom,
            #f7f6f0 0%,
            rgba(247,246,240,0) 12%,
            rgba(247,246,240,0) 85%,
            #f7f6f0 100%
        );
}
</style>
"""
