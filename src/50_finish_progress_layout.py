# I used this script to finish arranging the Progress page.
# It puts the summaries, charts and supporting text into an
# order that people can follow as they scroll.

import ast
from datetime import datetime
from pathlib import Path
import shutil
import textwrap


ROOT = Path(__file__).resolve().parents[1]
path = ROOT / "app" / "progress_page.py"

text = path.read_text(encoding="utf-8")
marker = "# PROGRESS_LAYOUT_50"

if marker in text:
    raise SystemExit(
        "Stage 50 is already applied. Restart Streamlit."
    )

if "PROGRESS_REFINEMENT_49" not in text:
    raise SystemExit(
        "Run Stage 49 first. No files changed."
    )


def change_once(old, new):
    global text

    if text.count(old) != 1:
        raise ValueError(
            f"Expected one matching code block: {old[:70]}"
        )

    text = text.replace(old, new, 1)


try:
    change_once(
        "Delivery,<br>season by season",
        "Delivery,<br>season by<br>season",
    )

    change_once(
        "        series2 = annual_series(data, measure2, include)",
        '''
        include_cumulative = st.toggle(
            "Include partial year (2026)",
            value=True,
            key="pg_cumulative_include_partial",
        )

        series2 = annual_series(
            data,
            measure2,
            include_cumulative,
        )''',
    )

    change_once(
        "The charts follow the partial-year switch;",
        "This annual chart follows its partial-year switch;",
    )

    # Shorten the visible label without changing its underlying count.
    change_once(
        "+ f'<strong>{escape(label)}</strong>'",
        "+ f'<strong>{escape(\"Other\" if css == \"other\" else label)}</strong>'",
    )

    change_once(
        "    st.markdown(\n"
        "        '<section class=\"pg-footer\">'",
        '''
    render_project_scale(data)

    st.markdown(
        '<section class="pg-footer">' ''',
    )

    text += (
        "\n"
        + marker
        + "\n"
        + textwrap.dedent(
            '''
            def size_distribution(values):
                positive = values.dropna().loc[
                    lambda series: series.gt(0)
                ]

                if positive.empty:
                    return [], [], [], []

                low = float(positive.min())
                high = float(positive.max())

                if low == high:
                    edges = np.array([
                        low * .8,
                        high * 1.2,
                    ])

                else:
                    edges = np.geomspace(low, high, 11)

                    # Include the minimum and maximum despite rounding.
                    edges[0] = np.nextafter(low, 0)
                    edges[-1] = np.nextafter(high, np.inf)

                counts, edges = np.histogram(
                    positive.to_numpy(dtype=float),
                    bins=edges,
                )

                centres = np.sqrt(
                    edges[:-1] * edges[1:]
                )

                intervals = [
                    [float(a), float(b)]
                    for a, b in zip(
                        edges[:-1],
                        edges[1:],
                    )
                ]

                return (
                    centres.tolist(),
                    counts.tolist(),
                    np.diff(edges).tolist(),
                    intervals,
                )


            def yearly_project_size(data, column, divisor):
                rows = []

                dated = data.loc[
                    data["Planting Year"].notna()
                ]

                for year, group in dated.groupby(
                    "Planting Year",
                    sort=True,
                ):
                    values = group[column].dropna() / divisor

                    if values.empty:
                        low = median = high = float("nan")

                    else:
                        low, median, high = [
                            float(values.quantile(q))
                            for q in (.25, .5, .75)
                        ]

                    rows.append({
                        "year": int(year),
                        "low": low,
                        "median": median,
                        "high": high,
                    })

                return rows


            def scale_style(fig, y_title):
                fig.update_layout(
                    template="none",
                    height=290,
                    margin={
                        "l": 65,
                        "r": 20,
                        "t": 20,
                        "b": 65,
                    },
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    font={
                        "family": "Arial, Helvetica, sans-serif",
                        "size": 12,
                        "color": "#687363",
                    },
                    showlegend=False,
                    xaxis={
                        "fixedrange": True,
                        "automargin": True,
                        "showgrid": False,
                    },
                    yaxis={
                        "title": y_title,
                        "fixedrange": True,
                        "automargin": True,
                        "rangemode": "tozero",
                        "gridcolor": "#dcded5",
                        "zeroline": False,
                    },
                )

                return fig


            def render_project_scale(data):
                with st.container(key="pg_project_scale"):
                    st.markdown(
                        '<div class="pg-kicker">'
                        'Behind the totals'
                        '</div>'
                        '<div class="pg-heading">'
                        'What does a typical project look like?'
                        '</div>'
                        '<div class="pg-sub">'
                        'Large projects can strongly influence delivery '
                        'totals. Compare the spread of recorded quantities '
                        'with the median project each year.'
                        '</div>',
                        unsafe_allow_html=True,
                    )

                    measure = st.radio(
                        "Project-size measure",
                        ["Trees", "Project area", "Hedgerow"],
                        horizontal=True,
                        label_visibility="collapsed",
                        key="pg_scale_measure",
                    )

                    include = st.toggle(
                        "Include partial year (2026)",
                        value=True,
                        key="pg_scale_include_partial",
                    )

                    selected = (
                        data
                        if include
                        else data.loc[
                            ~data["Planting Year"].isin(
                                PARTIAL_YEARS
                            )
                        ]
                    )

                    column, label, divisor = MEASURES[measure]
                    values = selected[column] / divisor

                    left, right = st.columns(
                        2,
                        gap="large",
                    )

                    with left:
                        st.markdown(
                            '<div class="pg-heading pg-small-heading">'
                            'The spread of project sizes'
                            '</div>',
                            unsafe_allow_html=True,
                        )

                        centres, counts, widths, intervals = (
                            size_distribution(values)
                        )

                        if not centres:
                            st.info(
                                "No positive recorded quantities are "
                                "available for this measure."
                            )

                        else:
                            fig = go.Figure(
                                go.Bar(
                                    x=centres,
                                    y=counts,
                                    width=widths,
                                    customdata=intervals,
                                    marker={
                                        "color": "#879b54",
                                        "line": {
                                            "color": "#f7f6f0",
                                            "width": 1,
                                        },
                                    },
                                    hovertemplate=(
                                        "Range: "
                                        "%{customdata[0]:,.2f}–"
                                        "%{customdata[1]:,.2f}"
                                        "<br>%{y:,} projects"
                                        "<extra></extra>"
                                    ),
                                )
                            )

                            scale_style(fig, "Projects")

                            fig.update_xaxes(
                                type="log",
                                title=label,
                            )

                            fig.update_yaxes(
                                dtick=(
                                    1
                                    if max(counts) < 6
                                    else None
                                )
                            )

                            st.plotly_chart(
                                fig,
                                width="stretch",
                                theme=None,
                                config={
                                    "displayModeBar": False
                                },
                                key="pg_size_histogram",
                            )

                        st.caption(
                            "Positive quantities are grouped on a "
                            "logarithmic scale: equal steps represent "
                            "equal ratios. "
                            f"{int(values.eq(0).sum()):,} recorded zeros "
                            "and "
                            f"{int(values.isna().sum()):,} missing "
                            "measurements are excluded from these bars. "
                            "Undated projects remain in this distribution."
                        )

                    with right:
                        st.markdown(
                            '<div class="pg-heading pg-small-heading">'
                            'Typical size by planting year'
                            '</div>',
                            unsafe_allow_html=True,
                        )

                        rows = yearly_project_size(
                            selected,
                            column,
                            divisor,
                        )

                        has_measurements = any(
                            pd.notna(row["median"])
                            for row in rows
                        )

                        if not rows or not has_measurements:
                            st.info(
                                "No dated measurements are available "
                                "for this selection."
                            )

                        else:
                            first = rows[0]["year"]
                            last = rows[-1]["year"]

                            lookup = {
                                row["year"]: row
                                for row in rows
                            }

                            years = [
                                year
                                for year in range(
                                    first,
                                    last + 1,
                                )
                                if include
                                or year not in PARTIAL_YEARS
                            ]

                            labels = [
                                str(year)
                                + (
                                    " · partial"
                                    if year in PARTIAL_YEARS
                                    else ""
                                )
                                for year in years
                            ]

                            def sequence(field):
                                return [
                                    lookup.get(
                                        year, {}
                                    ).get(field, None)
                                    for year in years
                                ]

                            fig = go.Figure()

                            fig.add_trace(
                                go.Scatter(
                                    x=labels,
                                    y=sequence("high"),
                                    mode="lines",
                                    line={"width": 0},
                                    hoverinfo="skip",
                                    connectgaps=False,
                                )
                            )

                            fig.add_trace(
                                go.Scatter(
                                    x=labels,
                                    y=sequence("low"),
                                    mode="lines",
                                    line={"width": 0},
                                    fill="tonexty",
                                    fillcolor=(
                                        "rgba(56,127,120,.17)"
                                    ),
                                    hoverinfo="skip",
                                    connectgaps=False,
                                )
                            )

                            fig.add_trace(
                                go.Scatter(
                                    x=labels,
                                    y=sequence("median"),
                                    mode="lines+markers",
                                    line={
                                        "color": "#387f78",
                                        "width": 2.5,
                                    },
                                    marker={"size": 7},
                                    connectgaps=False,
                                    hovertemplate=(
                                        "%{x}<br>"
                                        "Median: %{y:,.2f}"
                                        "<extra></extra>"
                                    ),
                                )
                            )

                            scale_style(fig, label)

                            fig.update_xaxes(
                                type="category"
                            )

                            st.plotly_chart(
                                fig,
                                width="stretch",
                                theme=None,
                                config={
                                    "displayModeBar": False
                                },
                                key="pg_yearly_median",
                            )

                        st.caption(
                            "The line shows the median recorded quantity "
                            "per project, including genuine zeros. "
                            "The shaded band covers the middle 50% of "
                            "measurements. Missing measurements and "
                            "undated projects are excluded; years without "
                            "records have no median. A zero hedgerow "
                            "value can belong to a project focused on "
                            "other planting."
                        )
            '''
        )
    )

    text += '''
PROGRESS_STYLE += """
<style>
.pg-photo-other .pg-photo-copy {
    inset: 0;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    text-align: center;
    padding: 12px;
}

.pg-photo-other .pg-photo-copy strong {
    white-space: nowrap;
}

.st-key-pg_project_scale {
    margin: 24px 0 0;
    padding: 24px;
    background: #efeee7;
    border: 1px solid #e1e3d7;
    border-radius: 20px;
}

.pg-heading.pg-small-heading {
    font-size: 17px;
    margin-top: 18px;
}

@media (max-width: 600px) {
    .st-key-pg_project_scale {
        padding: 18px 12px;
    }
}
</style>
"""
'''

    ast.parse(text)

except (ValueError, SyntaxError) as exc:
    raise SystemExit(
        f"Stopped: {exc}\nNo files changed."
    )


timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S_%f"
)

backup = (
    ROOT
    / "app"
    / "backups"
    / f"progress_before_50_{timestamp}.py"
)

backup.parent.mkdir(
    parents=True,
    exist_ok=True,
)

shutil.copy2(path, backup)

path.write_text(
    text,
    encoding="utf-8",
)

print("Updated:", path)
print("Backup:", backup)

print(
    "Title, independent partial-year switches, Other card "
    "and project-size charts updated."
)

print(
    "Your data, images and earlier crash fix were retained."
)