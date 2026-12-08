# This file contains parts of the interface that can be reused
# across the app. Keeping them here means I can use the same
# design on different pages without rewriting it each time.

from summary_card_icons import styled_markdown

from html import escape
from urllib.parse import quote

import pandas as pd
import plotly.express as px
import streamlit as st


GREEN = "#216b4d"
BLUE = "#338eaa"
GOLD = "#d29a39"


def navigation(current, pages):
    links = "".join(
        (
            f'<a class="{"active" if name == current else ""}" '
            f'href="?page={quote(name)}">{escape(name)}</a>'
        )
        for name in pages
    )

    styled_markdown(
        '<nav class="site-nav">'
        '<a class="site-brand" href="?page=Home">'
        '<span>FOREST FOR CORNWALL'
        '<small>EXPLORER</small></span></a>'
        '<div class="site-links">'
        + links
        + "</div></nav>",
        unsafe_allow_html=True,
    )


def heading(kicker, title, description):
    styled_markdown(
        f'<div class="section-kicker">{escape(kicker)}</div>'
        f'<h1 class="section-title">{escape(title)}</h1>'
        f'<p class="section-description">'
        f'{escape(description)}</p>',
        unsafe_allow_html=True,
    )


def card(label, value, note="", colour="green"):
    styled_markdown(
        f'<div class="stat-card {escape(colour)}">'
        f'<div class="stat-label">{escape(label)}</div>'
        f'<div class="stat-value">{escape(str(value))}</div>'
        f'<div class="stat-note">{escape(note)}</div>'
        "</div>",
        unsafe_allow_html=True,
    )


def metrics(projects, mapped=False):
    if mapped:
        trees = "number_of_trees"
        area = "project_area_ha"
        hedge = "hedgerow_planted_m"
    else:
        trees = "Number of Trees"
        area = "Gross Area (Ha)"
        hedge = "Hedgerow Planted (m)"

    values = [
        (
            "Trees planted",
            f"{pd.to_numeric(projects[trees], errors='coerce').sum():,.0f}",
            "Recorded values",
            "green",
        ),
        (
            "Project area",
            f"{pd.to_numeric(projects[area], errors='coerce').sum():,.1f} ha",
            "Recorded values",
            "sage",
        ),
        (
            "Hedgerow planted",
            f"{pd.to_numeric(projects[hedge], errors='coerce').sum()/1000:,.1f} km",
            "Recorded values",
            "gold",
        ),
        (
            "Projects",
            f"{len(projects):,}",
            "Recorded projects",
            "blue",
        ),
    ]

    for column, item in zip(st.columns(4), values):
        with column:
            card(*item)


def note(text, pending=False):
    css_class = "note pending" if pending else "note"
    styled_markdown(
        f'<div class="{css_class}">{escape(text)}</div>',
        unsafe_allow_html=True,
    )


def display(value):
    if value is None or (
        not isinstance(value, (list, dict))
        and pd.isna(value)
    ):
        return "Not recorded"

    if isinstance(value, list):
        return ", ".join(map(str, value)) if value else "Not recorded"

    return str(value).strip() or "Not recorded"


def detail(label, value):
    styled_markdown(
        '<div class="detail-line">'
        f"<b>{escape(label)}</b>"
        f"<span>{escape(display(value))}</span>"
        "</div>",
        unsafe_allow_html=True,
    )


def chart_style(fig, height=300, legend=False):
    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="Arial, sans-serif",
            color="#173a31",
            size=12,
        ),
        margin=dict(l=15, r=15, t=44, b=42),
        showlegend=legend,
        title_font=dict(size=16, color="#123b30"),
    )
    fig.update_xaxes(showgrid=False, title=None)
    fig.update_yaxes(
        gridcolor="#e6e9e2",
        title=None,
        zeroline=False,
    )
    return fig


def bar(data, x, y, title, colour=GREEN):
    horizontal = bool(
        len(data)
        and data[x].astype(str).str.len().max() > 18
    )

    fig = px.bar(
        data,
        x=y if horizontal else x,
        y=x if horizontal else y,
        title=title,
        orientation="h" if horizontal else "v",
        color_discrete_sequence=[colour],
    )
    if horizontal:
        fig.update_yaxes(categoryorder="total ascending")

    st.plotly_chart(
        chart_style(fig),
        use_container_width=True,
    )