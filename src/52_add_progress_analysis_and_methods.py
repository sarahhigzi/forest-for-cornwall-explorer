# I used this script to add more analysis to the Progress page.
# It also adds explanations of how the figures were worked out
# so people can understand what is behind the comparisons.

import ast
from datetime import datetime
from pathlib import Path
import shutil
import textwrap


ROOT = Path(__file__).resolve().parents[1]
path = ROOT / "app" / "progress_page.py"

text = path.read_text(encoding="utf-8")
marker = "# PROGRESS_ANALYSIS_52"

if marker in text:
    raise SystemExit(
        "Stage 52 is already applied. Restart Streamlit."
    )

if "PROJECT_SIZE_CLARITY_51" not in text:
    raise SystemExit(
        "Run Stage 51 first. No files changed."
    )


try:
    tree = ast.parse(text)

    node = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "size_band_counts51"
    )

    replacement = '''
    def size_band_counts51(values, edges):
        positive = values.dropna().loc[
            lambda series: series.gt(0)
        ]

        whole_numbers = (
            all(
                float(value).is_integer()
                for value in positive.tolist()
            )
            and all(
                float(edge).is_integer()
                for edge in edges
                if np.isfinite(edge)
            )
        )

        def label_number(value):
            return (
                f"{value:,.3f}"
                .rstrip("0")
                .rstrip(".")
            )

        labels = []
        counts = []

        for low, high in zip(edges[:-1], edges[1:]):
            if low == 0:
                label = f"Below {label_number(high)}"

            elif np.isinf(high):
                label = f"{label_number(low)}+"

            elif whole_numbers:
                label = (
                    f"{label_number(low)}–"
                    f"{label_number(high - 1)}"
                )

            else:
                label = (
                    f"{label_number(low)}–"
                    f"{label_number(high)}"
                )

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
                "Size bands do not sum to positive project quantities."
            )

        return labels, counts
    '''

    lines = text.splitlines(keepends=True)

    updated = (
        "".join(lines[:node.lineno - 1])
        + textwrap.dedent(replacement).strip()
        + "\n\n"
        + "".join(lines[node.end_lineno:])
    )

    old = "Bands are display choices, not "

    new = (
        "Where quantities contain decimals, ranges include "
        "the lower limit and stop before the upper limit. "
        "Bands are display choices, not "
    )

    if old not in updated:
        raise ValueError(
            "Expected size-band explanation was not found."
        )

    updated = updated.replace(old, new, 1)

    footer = (
        "    st.markdown(\n"
        "        '<section class=\"pg-footer\">'"
    )

    if updated.count(footer) != 1:
        raise ValueError(
            "Expected one Progress footer."
        )

    updated = updated.replace(
        footer,
        "    render_delivery_analysis52(data)\n\n" + footer,
        1,
    )

    # Apply one consistent chart font throughout Progress.
    updated = updated.replace(
        "st.plotly_chart(",
        "progress_plot52(",
    )

    updated += (
        "\n"
        + marker
        + "\n"
        + textwrap.dedent(
            r'''
            def progress_plot52(fig, **kwargs):
                family = "Arial, Helvetica, sans-serif"

                fig.update_layout(
                    font={
                        "family": family,
                        "size": 14,
                        "color": "#153d32",
                    },
                    hoverlabel={
                        "font": {
                            "family": family,
                            "size": 14,
                        }
                    },
                    legend={
                        "font": {
                            "family": family,
                            "size": 13,
                        }
                    },
                )

                fig.update_xaxes(
                    tickfont={
                        "family": family,
                        "size": 14,
                        "color": "#506354",
                    },
                    title_font={
                        "family": family,
                        "size": 14,
                        "color": "#153d32",
                    },
                    automargin=True,
                )

                fig.update_yaxes(
                    tickfont={
                        "family": family,
                        "size": 14,
                        "color": "#506354",
                    },
                    title_font={
                        "family": family,
                        "size": 14,
                        "color": "#153d32",
                    },
                    automargin=True,
                )

                fig.update_traces(
                    textfont={
                        "family": family,
                        "size": 14,
                        "color": "#153d32",
                    },
                    selector={"type": "bar"},
                )

                kwargs["theme"] = None

                return st.plotly_chart(fig, **kwargs)


            def annual_changes52(data, measure, include_partial):
                series = annual_series(
                    data,
                    measure,
                    include_partial,
                )

                rows = []

                for index in range(1, len(series)):
                    previous = series.iloc[index - 1]
                    current = series.iloc[index]

                    consecutive = (
                        int(current["year"])
                        == int(previous["year"]) + 1
                    )

                    if not consecutive:
                        continue

                    if previous["missing"] or current["missing"]:
                        continue

                    before = previous["value"]
                    after = current["value"]

                    if (
                        pd.isna(before)
                        or pd.isna(after)
                        or before <= 0
                    ):
                        continue

                    rows.append({
                        "year": int(current["year"]),
                        "change": (
                            100 * (after - before) / before
                        ),
                    })

                return rows


            def concentration52(values):
                import math

                known = sorted(
                    (
                        float(value)
                        for value in values.dropna().tolist()
                    ),
                    reverse=True,
                )

                if any(
                    value < 0 or not math.isfinite(value)
                    for value in known
                ):
                    raise ValueError(
                        "Concentration needs finite, "
                        "non-negative recorded quantities."
                    )

                total = math.fsum(known)

                if not known or total <= 0:
                    return None

                x = [0.0]
                y = [0.0]
                ranks = [0]

                running = 0.0

                for rank, value in enumerate(known, 1):
                    running += value

                    ranks.append(rank)
                    x.append(100 * rank / len(known))
                    y.append(
                        min(
                            100.0,
                            100 * running / total,
                        )
                    )

                y[-1] = 100.0

                k = max(
                    1,
                    math.ceil(.1 * len(known)),
                )

                return {
                    "x": x,
                    "y": y,
                    "ranks": ranks,
                    "n": len(known),
                    "k": k,
                    "top_share": (
                        100
                        * math.fsum(known[:k])
                        / total
                    ),
                }


            def render_delivery_analysis52(data):
                with st.container(key="pg_analysis52"):
                    st.markdown(
                        '<div class="pg-kicker">'
                        'Reading the pattern'
                        '</div>'
                        '<div class="pg-heading">'
                        'What sits behind changes in delivery?'
                        '</div>'
                        '<div class="pg-sub">'
                        'Compare annual change and see how strongly '
                        'larger projects contribute to the recorded total.'
                        '</div>',
                        unsafe_allow_html=True,
                    )

                    measure = st.radio(
                        "Analysis measure",
                        ["Trees", "Project area", "Hedgerow"],
                        horizontal=True,
                        label_visibility="collapsed",
                        key="pg_analysis_measure52",
                    )

                    include = st.toggle(
                        "Include partial year (2026)",
                        value=False,
                        key="pg_analysis_partial52",
                    )

                    if include:
                        st.caption(
                            "2026 is partial: comparison with a full "
                            "year is not like-for-like. "
                            "It is not annualised."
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

                    column, unit, divisor = MEASURES[measure]

                    left, right = st.columns(
                        2,
                        gap="large",
                    )

                    with left:
                        st.markdown(
                            '<div class="pg-heading pg-small-heading">'
                            'Change from the previous year'
                            '</div>',
                            unsafe_allow_html=True,
                        )

                        rows = annual_changes52(
                            data,
                            measure,
                            include,
                        )

                        if not rows:
                            st.info(
                                "No eligible consecutive-year "
                                "comparison is available."
                            )

                        else:
                            labels = [
                                str(row["year"])
                                + (
                                    "*"
                                    if row["year"] in PARTIAL_YEARS
                                    else ""
                                )
                                for row in rows
                            ]

                            values = [
                                row["change"]
                                for row in rows
                            ]

                            fig = go.Figure(
                                go.Bar(
                                    x=labels,
                                    y=values,
                                    marker={
                                        "color": [
                                            "#387f78"
                                            if value >= 0
                                            else "#b18b4c"
                                            for value in values
                                        ],
                                        "pattern": {
                                            "shape": [
                                                "/"
                                                if row["year"]
                                                in PARTIAL_YEARS
                                                else ""
                                                for row in rows
                                            ]
                                        },
                                    },
                                    hovertemplate=(
                                        "%{x}<br>"
                                        "%{y:+.1f}% from previous year"
                                        "<extra></extra>"
                                    ),
                                )
                            )

                            scale_style(
                                fig,
                                "Change (%)",
                            )

                            fig.update_xaxes(
                                type="category",
                                tickangle=0,
                            )

                            fig.update_yaxes(
                                ticksuffix="%",
                                zeroline=True,
                                zerolinecolor="#aeb9a6",
                            )

                            progress_plot52(
                                fig,
                                width="stretch",
                                config={
                                    "displayModeBar": False
                                },
                                key="pg_change52",
                            )

                            st.caption(
                                "Teal shows an increase; gold shows "
                                "a decrease. * identifies a partial year."
                            )

                        st.caption(
                            "Only consecutive dated years are compared. "
                            "Percentage change is omitted when the "
                            "earlier total is zero or either year has "
                            "missing measurements. A change in recorded "
                            "delivery does not measure ecological impact."
                        )

                    with right:
                        st.markdown(
                            '<div class="pg-heading pg-small-heading">'
                            'How much comes from larger projects?'
                            '</div>',
                            unsafe_allow_html=True,
                        )

                        values = selected[column] / divisor
                        result = concentration52(values)

                        if result is None:
                            st.info(
                                "A positive recorded total is needed "
                                "for this comparison."
                            )

                        else:
                            fig = go.Figure()

                            fig.add_trace(
                                go.Scatter(
                                    x=[0, 100],
                                    y=[0, 100],
                                    mode="lines",
                                    line={
                                        "color": "#c4cbbd",
                                        "width": 1,
                                        "dash": "dot",
                                    },
                                    hoverinfo="skip",
                                    name="Equal quantities per project",
                                )
                            )

                            fig.add_trace(
                                go.Scatter(
                                    x=result["x"],
                                    y=result["y"],
                                    mode="lines",
                                    customdata=result["ranks"],
                                    line={
                                        "color": "#387f78",
                                        "width": 2.5,
                                    },
                                    fill="tozeroy",
                                    fillcolor=(
                                        "rgba(56,127,120,.12)"
                                    ),
                                    hovertemplate=(
                                        "Largest %{customdata:,} "
                                        "projects (%{x:.1f}%)"
                                        "<br>%{y:.1f}% of "
                                        "recorded delivery"
                                        "<extra></extra>"
                                    ),
                                )
                            )

                            scale_style(
                                fig,
                                "Share of recorded delivery (%)",
                            )

                            fig.update_xaxes(
                                title=(
                                    "Projects ranked largest first (%)"
                                ),
                                range=[0, 100],
                            )

                            fig.update_yaxes(
                                range=[0, 102]
                            )

                            progress_plot52(
                                fig,
                                width="stretch",
                                config={
                                    "displayModeBar": False
                                },
                                key="pg_concentration52",
                            )

                            share_of_projects = (
                                100
                                * result["k"]
                                / result["n"]
                            )

                            st.markdown(
                                '<div class="pg-insight52">'
                                + 'The largest '
                                + f'<strong>{result["k"]:,} projects</strong> '
                                + f'({share_of_projects:.1f}% of records '
                                + 'with this measurement) account for '
                                + f'<strong>{result["top_share"]:.1f}%</strong> '
                                + 'of its recorded total.'
                                + '</div>',
                                unsafe_allow_html=True,
                            )

                            st.caption(
                                f'{result["n"]:,} non-missing quantities '
                                'are included, including zeros. '
                                f'{int(values.isna().sum()):,} missing '
                                'measurements are excluded. Undated '
                                'projects remain included. The dotted '
                                'diagonal represents equal quantities '
                                'per project; it is a reference, not '
                                'a target. Concentration in larger '
                                'projects is not itself a judgement '
                                'about fairness or project quality.'
                            )

                with st.container(key="pg_methods52"):
                    st.markdown(
                        '<div class="pg-kicker">'
                        'The calculations'
                        '</div>'
                        '<div class="pg-heading">'
                        'From project records to these figures'
                        '</div>',
                        unsafe_allow_html=True,
                    )

                    left, right = st.columns(
                        2,
                        gap="large",
                    )

                    with left:
                        st.markdown("**Annual delivery**")

                        st.latex(
                            r"A_t = \sum_{i \in D_t} q_i"
                        )

                        st.caption(
                            "Add the recorded quantity q for projects "
                            "with a recorded year t. Missing measurements "
                            "are excluded, not replaced with zero."
                        )

                        st.markdown(
                            "**Change from the previous year**"
                        )

                        st.latex(
                            r"g_t = \frac{A_t-A_{t-1}}{A_{t-1}}"
                            r"\times 100\%"
                        )

                        st.caption(
                            "Compare consecutive annual totals. "
                            "The earlier total must be positive, and "
                            "both years must have complete measurements. "
                            "Partial-year comparisons remain explicitly "
                            "labelled."
                        )

                    with right:
                        st.markdown("**Cumulative delivery**")

                        st.latex(
                            r"C_t = \sum_{u\leq t} A_u"
                        )

                        st.caption(
                            "Add annual delivery over the years shown. "
                            "Undated projects remain outside this time "
                            "series. A year without records adds zero "
                            "recorded delivery; an entirely missing "
                            "measurement total remains unknown."
                        )

                        st.markdown(
                            "**Share delivered by the largest projects**"
                        )

                        st.latex(
                            r"S_k = "
                            r"\frac{\sum_{i=1}^{k}q_{(i)}}"
                            r"{\sum_{i=1}^{n}q_{(i)}}"
                            r"\times100\%"
                        )

                        st.caption(
                            "Order non-missing quantities from largest "
                            "to smallest. Divide the total from the "
                            "largest k projects by the recorded total. "
                            "For the highlighted figure, k is 10% of "
                            "eligible records, rounded up."
                        )

                    st.caption(
                        "Typical project size uses the median "
                        "(50th percentile); its variation lines span "
                        "the 25th to 75th percentiles. The zero-inclusion "
                        "switch changes that comparison only. "
                        "Gross project area is not a measure of net "
                        "new woodland or canopy gain."
                    )
            '''
        )
    )

    updated += '''
PROGRESS_STYLE += """
<style>
.st-key-pg_analysis52,
.st-key-pg_methods52 {
    margin-top: 24px;
    padding: 24px;
    border: 1px solid #dce0d3;
    border-radius: 20px;
    background: #f3f2eb;
}

.st-key-pg_methods52 {
    background: transparent;
}

.pg-insight52 {
    font-family: Arial, Helvetica, sans-serif;
    font-size: 15px;
    line-height: 1.65;
    color: #506354;
    margin: 10px 0;
}

.pg-insight52 strong {
    color: #153d32;
}

@media (max-width: 600px) {
    .st-key-pg_analysis52,
    .st-key-pg_methods52 {
        padding: 18px 12px;
    }
}
</style>
"""
'''

    ast.parse(updated)

except (
    ValueError,
    SyntaxError,
    StopIteration,
) as exc:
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
    / f"progress_before_52_{timestamp}.py"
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
    "Range labels, chart fonts, annual-change analysis "
    "and concentration analysis updated."
)

print(
    "Calculation explanations added. "
    "Data, images and crash fixes were retained."
)