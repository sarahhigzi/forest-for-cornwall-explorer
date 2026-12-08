# I used this script to tidy up labels and spacing on Progress.
# It gives the charts and text enough room to be read comfortably.

import ast
from datetime import datetime
from pathlib import Path
import shutil
import textwrap


ROOT = Path(__file__).resolve().parents[1]
path = ROOT / "app" / "progress_page.py"

text = path.read_text(encoding="utf-8")
marker = "# PROGRESS_TEXT_FLOW_54"

if marker in text:
    raise SystemExit(
        "This Stage 54 text update is already applied. "
        "Restart Streamlit."
    )

if "PROGRESS_POLISH_54" not in text:
    raise SystemExit(
        "This replaces Stage 54 after its original update "
        "was applied. No files changed."
    )


def contains_text(node, phrase):
    return any(
        isinstance(child, ast.Constant)
        and isinstance(child.value, str)
        and phrase in child.value
        for child in ast.walk(node)
    )


def replace_range(source, first, last, replacement):
    lines = source.splitlines(keepends=True)

    new = textwrap.indent(
        textwrap.dedent(replacement).strip(),
        " " * first.col_offset,
    )

    return (
        "".join(lines[:first.lineno - 1])
        + new
        + "\n"
        + "".join(lines[last.end_lineno:])
    )


try:
    tree = ast.parse(text)

    function = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "render_delivery_analysis52"
    )

    summary = next(
        node
        for node in ast.walk(function)
        if isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Call)
        and contains_text(node, "pg-insight52")
    )

    details = next(
        node
        for node in ast.walk(function)
        if isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Call)
        and contains_text(
            node,
            "non-missing quantities are included",
        )
    )

    if details.lineno <= summary.lineno:
        raise ValueError(
            "The concentration text blocks were not "
            "in the expected order."
        )

    text = replace_range(
        text,
        summary,
        details,
        "render_concentration_text54(result, values)",
    )

    tree = ast.parse(text)

    function = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "render_delivery_analysis52"
    )

    methods = next(
        node
        for node in function.body
        if isinstance(node, ast.With)
        and any(
            isinstance(item.context_expr, ast.Call)
            and any(
                keyword.arg == "key"
                and isinstance(keyword.value, ast.Constant)
                and keyword.value.value == "pg_methods52"
                for keyword in item.context_expr.keywords
            )
            for item in node.items
        )
    )

    text = replace_range(
        text,
        methods,
        methods,
        "render_progress_methods54()",
    )

    text += (
        "\n"
        + marker
        + "\n"
        + textwrap.dedent(
            r'''
            def render_concentration_text54(result, values):
                share = (
                    100 * result["k"] / result["n"]
                )

                st.html(
                    '<div class="pg-copy54 pg-concentration-copy54">'

                    + '<p>The largest '
                    + f'<strong>{result["k"]:,} projects</strong> '
                    + f'({share:.2f}% of records with this measurement) '
                    + 'account for '
                    + f'<strong>{result["top_share"]:.2f}%</strong> '
                    + 'of its recorded total.</p>'

                    + f'<p>{result["n"]:,} non-missing quantities '
                    + 'are included, including zeros. '
                    + f'{int(values.isna().sum()):,} missing measurements '
                    + 'are excluded. Undated projects remain included.</p>'

                    + '<p>The dotted diagonal represents equal quantities '
                    + 'per project; it is a reference, not a target. '
                    + 'Concentration in larger projects is not itself '
                    + 'a judgement about fairness or project quality.</p>'

                    + '</div>'
                )


            def render_progress_methods54():
                cards = [
                    (
                        "Annual delivery",
                        r"A_t = \sum_{i \in D_t} q_i",
                        "Add the recorded quantity q for projects with "
                        "a recorded year t. Missing measurements are "
                        "excluded, not replaced with zero.",
                    ),
                    (
                        "Cumulative delivery",
                        r"C_t = \sum_{u\leq t} A_u",
                        "Add annual delivery over the years shown. "
                        "Undated projects remain outside this time series. "
                        "A year without records adds zero recorded delivery; "
                        "an entirely missing measurement total remains unknown.",
                    ),
                    (
                        "Change from the previous year",
                        r"g_t = \frac{A_t-A_{t-1}}{A_{t-1}}\times100\%",
                        "Compare consecutive annual totals. "
                        "The earlier total must be positive, and both years "
                        "must have complete measurements. Partial-year "
                        "comparisons remain explicitly labelled.",
                    ),
                    (
                        "Share delivered by the largest projects",
                        r"S_k = \frac{\sum_{i=1}^{k}q_{(i)}}"
                        r"{\sum_{i=1}^{n}q_{(i)}}\times100\%",
                        "Order non-missing quantities from largest to smallest. "
                        "Divide the total from the largest k projects by the "
                        "recorded total. For the highlighted figure, k is "
                        "10% of eligible records, rounded up.",
                    ),
                ]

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

                    # Separate rows keep the next pair of headings aligned.
                    for start in (0, 2):
                        columns = st.columns(
                            2,
                            gap="large",
                        )

                        for column, card in zip(
                            columns,
                            cards[start:start + 2],
                        ):
                            title, equation, explanation = card

                            with column:
                                st.markdown(f"**{title}**")
                                st.latex(equation)

                                st.html(
                                    '<div class="pg-copy54"><p>'
                                    + escape(explanation)
                                    + '</p></div>'
                                )

                    st.html(
                        '<div class="pg-copy54 pg-method-divider54">'

                        '<p>Typical project size uses the median '
                        '(50th percentile). The variation lines span '
                        'the 25th to 75th percentiles: the middle 50% '
                        'of recorded quantities.</p>'

                        '<p>The zero-inclusion switch changes that yearly '
                        'comparison only. Recorded zeros remain unchanged '
                        'in the source data.</p>'

                        '<p>Gross project area is not a measure of net '
                        'new woodland or canopy gain.</p>'

                        '</div>'
                    )
            '''
        )
    )

    text += '''
PROGRESS_STYLE += """
<style>
/* One text style for summaries, explanations and methods notes. */
html body .pg-copy54,
html body .pg-copy54 p,
html body .pg-copy54 strong {
    font-family: Arial, Helvetica, sans-serif !important;
    font-size: 14px !important;
    line-height: 1.65 !important;
    color: #687363 !important;
    opacity: 1 !important;
}

html body .pg-copy54 {
    margin: 0 !important;
    padding: 0 !important;
    font-weight: 400 !important;
}

html body .pg-copy54 p {
    margin: 0 0 8px !important;
    padding: 0 !important;
    font-weight: 400 !important;
}

html body .pg-copy54 p:last-child {
    margin-bottom: 0 !important;
}

html body .pg-copy54 strong {
    font-weight: 700 !important;
}

html body .pg-concentration-copy54 {
    margin-top: 8px !important;
}

/* Keep the separator, with tighter spacing above and below. */
html body .pg-method-divider54 {
    margin-top: 12px !important;
    padding-top: 12px !important;
    border-top: 1px solid #dce0d3;
}

.st-key-pg_methods52 [data-testid="stVerticalBlock"] {
    gap: 12px;
}
</style>
"""
'''

    ast.parse(text)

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
    / f"progress_text_flow_54_{timestamp}.py"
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
    "Explanatory text now shares one font, size and colour."
)

print(
    "Divider spacing tightened and calculation headings "
    "aligned in rows."
)

print(
    "Existing green heading dots, chart calculations "
    "and saved data were retained."
)