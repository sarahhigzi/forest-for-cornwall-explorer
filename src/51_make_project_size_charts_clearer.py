# I used this script to make the project size charts easier
# to understand. It helps people compare the groups of projects
# and see how recorded planting varies by project size.

import ast
from datetime import datetime
from pathlib import Path
import shutil
import textwrap


ROOT = Path(__file__).resolve().parents[1]
path = ROOT / "app" / "progress_page.py"

text = path.read_text(encoding="utf-8")
marker = "# PROJECT_SIZE_CLARITY_51"

if marker in text:
    raise SystemExit(
        "Stage 51 is already applied. Restart Streamlit."
    )

if (
    "PROGRESS_LAYOUT_50" not in text
    or "PROGRESS_TEXT_STORAGE_48" not in text
):
    raise SystemExit(
        "This update needs Stages 48 and 50. No files changed."
    )


replacement = '''
def render_project_scale(data):
    render_project_scale51(data)
'''


try:
    tree = ast.parse(text)

    nodes = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "render_project_scale"
    ]

    if len(nodes) != 1:
        raise ValueError(
            "Expected one project-size section."
        )

    node = nodes[0]
    lines = text.splitlines(keepends=True)

    updated = (
        "".join(lines[:node.lineno - 1])
        + textwrap.dedent(replacement).strip()
        + "\n\n"
        + "".join(lines[node.end_lineno:])
    )

    updated += (
        "\n"
        + marker
        + "\n"
        + textwrap.dedent(
            '''
            SIZE_MEASURES51 = {
                "Trees": (
                    "Number of Trees",
                    "Trees per project",
                    1,
                    [0, 10, 50, 100, 500, 1000, 5000, float("inf")],
                ),
                "Project area": (
                    "Gross Area (Ha)",
                    "Gross project area per project (ha)",
                    1,
                    [0, .1, .5, 1, 5, 10, 50, float("inf")],
                ),
                "Hedgerow": (
                    "Hedgerow Planted (m)",
                    "Hedgerow length per project (m)",
                    1,
                    [0, 50, 100, 250, 500, 1000, 2500, float("inf")],
                ),
            }


            def size_band_counts51(values, edges):
                positive = values.dropna().loc[
                    lambda series: series.gt(0)
                ]

                labels = []
                counts = []

                for low, high in zip(edges[:-1], edges[1:]):
                    if low == 0:
                        label = f"Under {high:g}"

                    elif np.isinf(high):
                        label = (
                            f"{low:,.0f}+"
                            if low >= 1
                            else f"{low:g}+"
                        )

                    else:
                        label = f"{low:g} – under {high:g}"

                    labels.append(label)

                    counts.append(
                        int(
                            (
                                positive.ge(low)
                                & positive.lt(high)
                            ).sum()
                        )
                    )

                if sum(counts) != len(positive):
                    raise ValueError(
                        "Size-band counts do not match positive quantities."
                    )

                return labels, counts


            def yearly_sizes51(data, column, include_zeros):
                rows = []

                dated = data.loc[
                    data["Planting Year"].notna()
                ]

                for year, group in dated.groupby(
                    "Planting Year",
                    sort=True,
                ):
                    values = group[column].dropna()

                    if not include_zeros:
                        values = values.loc[values.gt(0)]

                    if values.empty:
                        continue

                    rows.append({
                        "year": int(year),
                        "n": len(values),
                        "median": float(values.median()),
                        "low": float(values.quantile(.25)),
                        "high": float(values.quantile(.75)),
                    })

                return rows


            def render_project_scale51(data):
                with st.container(key="pg_project_scale"):
                    st.markdown(
                        '<div class="pg-kicker">'
                        'Behind the totals'
                        '</div>'
                        '<div class="pg-heading">'
                        'How large are the recorded projects?'
                        '</div>'
                        '<div class="pg-sub">'
                        'Compare clearly labelled size bands and the '
                        'typical recorded quantity each year. '
                        'Hedgerow lengths are shown in metres.'
                        '</div>',
                        unsafe_allow_html=True,
                    )

                    measure = st.radio(
                        "Project-size measure",
                        list(SIZE_MEASURES51),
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

                    column, axis_label, divisor, edges = (
                        SIZE_MEASURES51[measure]
                    )

                    values = selected[column] / divisor

                    positive = int(values.gt(0).sum())
                    zeros = int(values.eq(0).sum())
                    missing = int(values.isna().sum())

                    st.markdown(
                        '<div class="pg-size-counts51">'
                        + f'<span><b>{positive:,}</b> positive quantities</span>'
                        + f'<span><b>{zeros:,}</b> recorded zeros</span>'
                        + f'<span><b>{missing:,}</b> missing measurements</span>'
                        + '</div>',
                        unsafe_allow_html=True,
                    )

                    left, right = st.columns(
                        2,
                        gap="large",
                    )

                    with left:
                        st.markdown(
                            '<div class="pg-heading pg-small-heading">'
                            'Projects by size band'
                            '</div>',
                            unsafe_allow_html=True,
                        )

                        if not positive:
                            st.info(
                                "No positive recorded quantities are "
                                "available for this selection."
                            )

                        else:
                            labels, counts = size_band_counts51(
                                values,
                                edges,
                            )

                            st.caption(axis_label)

                            shares = [
                                100 * count / positive
                                for count in counts
                            ]

                            fig = go.Figure(
                                go.Bar(
                                    x=counts,
                                    y=labels,
                                    orientation="h",
                                    text=counts,
                                    textposition="outside",
                                    cliponaxis=False,
                                    customdata=shares,
                                    marker={
                                        "color": "#879b54"
                                    },
                                    hovertemplate=(
                                        "%{y}<br>"
                                        "%{x:,} projects"
                                        "<br>%{customdata:.1f}% "
                                        "of positive quantities"
                                        "<extra></extra>"
                                    ),
                                )
                            )

                            scale_style(fig, None)

                            fig.update_layout(
                                height=335,
                                margin={
                                    "l": 130,
                                    "r": 45,
                                    "t": 15,
                                    "b": 50,
                                },
                                bargap=.30,
                            )

                            fig.update_yaxes(
                                autorange="reversed",
                                type="category",
                                showgrid=False,
                            )

                            fig.update_xaxes(
                                title="Projects",
                                type="linear",
                                showgrid=True,
                                gridcolor="#dcded5",
                                rangemode="tozero",
                                range=[
                                    0,
                                    max(counts) * 1.18,
                                ],
                            )

                            st.plotly_chart(
                                fig,
                                width="stretch",
                                theme=None,
                                config={
                                    "displayModeBar": False
                                },
                                key="pg_size_bands51",
                            )

                        st.caption(
                            f"Size bands use {positive:,} positive "
                            "recorded quantities. Zeros and missing "
                            "measurements are counted above, outside "
                            "the bars. Undated projects remain included "
                            "here. Bands are display choices, not "
                            "policy thresholds."
                        )

                    with right:
                        st.markdown(
                            '<div class="pg-heading pg-small-heading">'
                            'Typical quantity by planting year'
                            '</div>',
                            unsafe_allow_html=True,
                        )

                        include_zeros = st.toggle(
                            "Include recorded zeros in yearly comparison",
                            value=False,
                            key="pg_size_include_zeros51",
                        )

                        rows = yearly_sizes51(
                            selected,
                            column,
                            include_zeros,
                        )

                        if not rows:
                            st.info(
                                "No dated quantities match this comparison."
                            )

                        else:
                            years = [
                                row["year"]
                                for row in rows
                            ]

                            medians = [
                                row["median"]
                                for row in rows
                            ]

                            context = [
                                [
                                    row["n"],
                                    row["low"],
                                    row["high"],
                                    (
                                        "Partial year"
                                        if row["year"] in PARTIAL_YEARS
                                        else ""
                                    ),
                                ]
                                for row in rows
                            ]

                            fig = go.Figure(
                                go.Scatter(
                                    x=years,
                                    y=medians,
                                    mode="markers",
                                    customdata=context,
                                    marker={
                                        "size": 10,
                                        "color": "#387f78",
                                        "line": {
                                            "color": "#f7f6f0",
                                            "width": 1.5,
                                        },
                                    },
                                    error_y={
                                        "type": "data",
                                        "symmetric": False,
                                        "array": [
                                            max(
                                                0,
                                                row["high"] - row["median"],
                                            )
                                            for row in rows
                                        ],
                                        "arrayminus": [
                                            max(
                                                0,
                                                row["median"] - row["low"],
                                            )
                                            for row in rows
                                        ],
                                        "color": "#8eafa1",
                                        "thickness": 2,
                                        "width": 5,
                                    },
                                    hovertemplate=(
                                        "%{x:.0f} %{customdata[3]}"
                                        "<br>Median: %{y:,.2f}"
                                        "<br>Middle 50%: "
                                        "%{customdata[1]:,.2f}–"
                                        "%{customdata[2]:,.2f}"
                                        "<br>Projects measured: "
                                        "%{customdata[0]:,}"
                                        "<extra></extra>"
                                    ),
                                )
                            )

                            scale_style(fig, axis_label)

                            ticks = (
                                years
                                if len(years) <= 8
                                else sorted(
                                    set(
                                        years[::2]
                                        + [years[-1]]
                                    )
                                )
                            )

                            fig.update_layout(
                                height=290,
                                margin={
                                    "l": 75,
                                    "r": 20,
                                    "t": 15,
                                    "b": 65,
                                },
                            )

                            fig.update_xaxes(
                                type="linear",
                                tickmode="array",
                                tickvals=ticks,
                                ticktext=[
                                    str(year)
                                    + (
                                        "*"
                                        if year in PARTIAL_YEARS
                                        else ""
                                    )
                                    for year in ticks
                                ],
                                tickangle=0,
                                range=[
                                    min(years) - .5,
                                    max(years) + .5,
                                ],
                            )

                            fig.update_yaxes(
                                tickformat=(
                                    ",.0f"
                                    if measure != "Project area"
                                    else ",.2f"
                                )
                            )

                            st.plotly_chart(
                                fig,
                                width="stretch",
                                theme=None,
                                config={
                                    "displayModeBar": False
                                },
                                key="pg_year_size51",
                            )

                            small = [
                                str(row["year"])
                                for row in rows
                                if row["n"] < 5
                            ]

                            if small:
                                st.caption(
                                    "Fewer than five measurements in: "
                                    + ", ".join(small)
                                    + ". Interpret these years cautiously."
                                )

                        basis = (
                            "all non-missing recorded quantities, "
                            "including zeros"
                            if include_zeros
                            else "positive recorded quantities only"
                        )

                        st.caption(
                            "Dots show the median; vertical lines show "
                            f"the middle 50% of {basis}. "
                            "Hover for the number of projects. "
                            "Undated projects and missing measurements "
                            "are excluded. Years without qualifying "
                            "values have no dot. * marks a partial year. "
                            "These lines describe variation, not "
                            "confidence intervals."
                        )

                        if include_zeros:
                            st.caption(
                                "A zero median can occur when at least "
                                "half the recorded quantities are zero. "
                                "Zeros remain unchanged in the source data."
                            )
            '''
        )
    )

    updated += '''
PROGRESS_STYLE += """
<style>
.pg-size-counts51 {
    display: flex;
    flex-wrap: wrap;
    gap: 10px 24px;
    margin: 12px 0 8px;
    font-family: Arial, Helvetica, sans-serif;
    font-size: 13px;
    color: #687363;
}

.pg-size-counts51 b {
    color: #153d32;
    font-size: 18px;
    margin-right: 5px;
}
</style>
"""
'''

    ast.parse(updated)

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
    / f"progress_before_51_{timestamp}.py"
)

backup.parent.mkdir(
    parents=True,
    exist_ok=True,
)

shutil.copy2(path, backup)

path.write_text(
    updated,
    encoding="utf-8",
)

print("Updated:", path)
print("Backup:", backup)

print(
    "Clear size bands and yearly medians added. "
    "Hedgerow units: metres."
)

print(
    "Recorded zeros, missing values and all saved data "
    "remain unchanged."
)
