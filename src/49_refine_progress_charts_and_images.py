# I used this script to tidy up the charts and images on
# Progress. It adjusts how they appear on the page so the
# planting figures are easier to read.

import ast
from datetime import datetime
from pathlib import Path
import shutil
import textwrap


ROOT = Path(__file__).resolve().parents[1]
path = ROOT / "app" / "progress_page.py"

text = path.read_text(encoding="utf-8")
marker = "# PROGRESS_REFINEMENT_49"

if marker in text:
    raise SystemExit(
        "Stage 49 is already applied. Restart Streamlit."
    )

if "PROGRESS_TEXT_STORAGE_48" not in text:
    raise SystemExit(
        "Run Stage 48 first so the text-storage crash fix is retained."
    )


def replace_node(source, node, replacement):
    lines = source.splitlines(keepends=True)

    return (
        "".join(lines[:node.lineno - 1])
        + textwrap.dedent(replacement).strip()
        + "\n\n"
        + "".join(lines[node.end_lineno:])
    )


try:
    tree = ast.parse(text)

    annual = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "annual_series"
    )

    text = replace_node(
        text,
        annual,
        '''
        def annual_series(data, measure, include_partial):
            column, label, divisor = MEASURES[measure]

            dated = data.loc[
                data["Planting Year"].notna()
            ].copy()

            if not include_partial:
                dated = dated.loc[
                    ~dated["Planting Year"].isin(PARTIAL_YEARS)
                ]

            if dated.empty:
                return pd.DataFrame(
                    columns=["year", "value", "missing"]
                )

            rows = []

            first = int(dated["Planting Year"].min())
            last = int(dated["Planting Year"].max())

            for year in range(first, last + 1):
                if not include_partial and year in PARTIAL_YEARS:
                    continue

                group = dated.loc[
                    dated["Planting Year"].eq(year)
                ]

                if column is None:
                    value = len(group)
                    missing = 0

                elif group.empty:
                    # No records means no recorded delivery that year.
                    # It does not prove that no planting occurred.
                    value = 0.0
                    missing = 0

                else:
                    # Missing measurements on existing records stay missing.
                    value = group[column].sum(min_count=1) / divisor
                    missing = int(group[column].isna().sum())

                rows.append({
                    "year": year,
                    "value": value,
                    "missing": missing,
                })

            return pd.DataFrame(rows)
        ''',
    )

    # Pass ordinary arrays to Plotly and allow room for axis labels.
    text = text.replace(
        "y=values,",
        "y=values.tolist(),",
    )

    text = text.replace(
        'margin={"l": 12, "r": 12, "t": 24, "b": 12},',
        'margin={"l": 80, "r": 28, "t": 28, "b": 60},',
    )

    text = text.replace(
        "height=295,",
        "height=320,",
    )

    text = text.replace(
        '"fixedrange": True,',
        '"fixedrange": True, "automargin": True,',
    )

    # Give the title its own styling instead of colouring every span lime.
    old_title = (
        "<h1>Delivery,<br>season by season<span>.</span></h1>"
    )

    if old_title not in text:
        raise ValueError(
            "Expected Progress title was not found."
        )

    text = text.replace(
        old_title,
        '<div class="pg-title" role="heading" aria-level="1">'
        'Delivery,<br>season by season'
        '<span class="pg-dot">.</span>'
        '</div>',
    )

    tree = ast.parse(text)

    render = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "progress"
    )

    panel = next(
        node
        for node in render.body
        if isinstance(node, ast.With)
        and len(node.items) > 1
        and "key='pg_mix'" in ast.unparse(
            node.items[1].context_expr
        )
    )

    text = replace_node(
        text,
        panel,
        '''
        with left, st.container(key="pg_mix"):
            render_planting_cards(data)
        ''',
    )

    # Keep the replacement inside progress().
    text = text.replace(
        '\nwith left, st.container(key="pg_mix"):\n'
        '    render_planting_cards(data)\n',
        '\n    with left, st.container(key="pg_mix"):\n'
        '        render_planting_cards(data)\n',
    )

    text = text.replace(
        '"Running totals use dated records only. "',
        '"Running totals use dated records only. '
        'Years without project records "\n'
        '            "add zero recorded delivery; '
        'missing measurements are not filled. "',
    )

    # Keep the page's own chart colours.
    text = text.replace(
        'width="stretch",',
        'width="stretch", theme=None,',
    )

    text = text.replace(
        "max_entries=4)",
        "max_entries=12)",
    )

    text += (
        "\n"
        + marker
        + "\n"
        + textwrap.dedent(
            '''
            def planting_card_counts(data):
                labels = (
                    data["Woodland Type"]
                    .astype(pd.StringDtype(storage="python"))
                    .str.strip()
                    .fillna("Not recorded")
                    .replace("", "Not recorded")
                )

                counts = {
                    "Woodland": 0,
                    "Hedgerow": 0,
                    "Orchard": 0,
                    "Other recorded labels": 0,
                    "Not recorded": 0,
                }

                exact_labels = {
                    "woodland": "Woodland",
                    "hedgerow": "Hedgerow",
                    "orchard": "Orchard",
                }

                for label in labels.tolist():
                    normal = label.casefold()

                    if normal == "not recorded":
                        key = "Not recorded"

                    elif normal in exact_labels:
                        key = exact_labels[normal]

                    else:
                        # Combined entries stay together.
                        # A project is never counted twice.
                        key = "Other recorded labels"

                    counts[key] += 1

                if sum(counts.values()) != len(data):
                    raise ValueError(
                        "Planting card counts do not match the project total."
                    )

                return counts


            def render_planting_cards(data):
                counts = planting_card_counts(data)

                cards = [
                    (
                        "Woodland",
                        "woodland",
                        "progress_mix_woodland.png",
                    ),
                    (
                        "Hedgerow",
                        "hedgerow",
                        "progress_mix_hedgerow.png",
                    ),
                    (
                        "Orchard",
                        "orchard",
                        "progress_mix_orchard.png",
                    ),
                    (
                        "Other recorded labels",
                        "other",
                        "progress_coastal_footer.png",
                    ),
                ]

                blocks = []

                for label, css, filename in cards:
                    blocks.append(
                        f'<div class="pg-photo-card pg-photo-{css}">'
                        + image_html(filename)
                        + '<div class="pg-photo-copy">'
                        + f'<strong>{escape(label)}</strong>'
                        + f'<b>{counts[label]:,}</b>'
                        + '<span>projects</span>'
                        + '</div></div>'
                    )

                known = len(data) - counts["Not recorded"]

                percentage = (
                    100 * known / len(data)
                    if len(data)
                    else 0
                )

                st.html(
                    '<div class="pg-kicker">Planting mix</div>'
                    '<div class="pg-heading">'
                    'Different ways to plant'
                    '</div>'
                    '<div class="pg-sub">'
                    'Project counts by recorded planting label.'
                    '</div>'
                    '<div class="pg-photo-grid">'
                    + ''.join(blocks)
                    + '</div>'
                    '<div class="pg-label-coverage">'
                    + f'<strong>{known:,} labelled</strong>'
                    + f'<span>{counts["Not recorded"]:,} not recorded</span>'
                    + '</div>'
                    '<div class="pg-label-track">'
                    + f'<i style="width:{percentage:.3f}%"></i>'
                    + '</div>'
                )

                st.caption(
                    "Card sizes are for layout, not proportions. "
                    "Each project is counted once. Other recorded labels "
                    "include agroforestry, copse/field corner, shelterbelt "
                    "and combined entries. Unknown labels are shown "
                    "separately. Images are decorative illustrations, "
                    "not photographs of these projects."
                )
            '''
        )
    )

    # These rules follow the original CSS so they take precedence.
    text += '''
PROGRESS_STYLE += """
<style>
.pg-copy .pg-title,
.pg-copy .pg-title span {
    font-family: Arial, Helvetica, sans-serif !important;
    color: #153d32 !important;
    -webkit-text-fill-color: #153d32 !important;
    background: transparent !important;
    text-shadow: none !important;
}

.pg-copy .pg-title {
    font-size: clamp(44px, 5.1vw, 78px) !important;
    font-weight: 700 !important;
    line-height: 1.02 !important;
    letter-spacing: -.065em !important;
    margin: 0 0 24px !important;
    padding: 0 !important;
}

.pg-copy .pg-title .pg-dot {
    color: #aabd64 !important;
    -webkit-text-fill-color: #aabd64 !important;
}

.pg-copy p {
    font-family: Arial, Helvetica, sans-serif !important;
    font-weight: 400 !important;
}

.pg-photo-grid {
    display: grid;
    grid-template-columns: 1.05fr 1fr 1fr;
    grid-template-rows: 160px 145px;
    gap: 6px;
    margin: 12px 0 18px;
}

.pg-photo-card {
    position: relative;
    isolation: isolate;
    overflow: hidden;
    border-radius: 10px;
    background: #567365;
    font-family: Arial, Helvetica, sans-serif;
}

.pg-photo-card img {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    object-fit: cover;
    z-index: -2;
}

.pg-photo-card::after {
    content: "";
    position: absolute;
    inset: 0;
    z-index: -1;
    background: linear-gradient(
        0deg,
        rgba(15, 38, 30, .82),
        rgba(15, 38, 30, .12)
    );
}

.pg-photo-woodland {
    grid-row: 1 / 3;
    grid-column: 1;
}

.pg-photo-hedgerow {
    grid-column: 2 / 4;
}

.pg-photo-orchard {
    grid-column: 2;
}

.pg-photo-other {
    grid-column: 3;
}

.pg-photo-copy {
    position: absolute;
    left: 14px;
    right: 10px;
    bottom: 14px;
    color: white;
}

.pg-photo-copy strong {
    display: block;
    font-size: clamp(14px, 1.4vw, 21px);
    line-height: 1.2;
}

.pg-photo-copy b {
    display: block;
    font-size: clamp(22px, 2.2vw, 32px);
    margin: 7px 0 2px;
}

.pg-photo-copy span {
    font-size: 12px;
    color: #e8ede5;
}

.pg-label-coverage {
    display: flex;
    justify-content: space-between;
    gap: 12px;
    color: #687363;
    font-family: Arial, Helvetica, sans-serif;
    font-size: 13px;
}

.pg-label-coverage strong {
    color: #153d32;
}

.pg-label-track {
    height: 6px;
    background: #deded3;
    border-radius: 10px;
    overflow: hidden;
    margin-top: 10px;
}

.pg-label-track i {
    display: block;
    height: 100%;
    background: #879b54;
}

@media (max-width: 600px) {
    .pg-copy .pg-title {
        font-size: 44px !important;
    }

    .pg-photo-grid {
        grid-template-rows: 145px 140px;
    }
}
</style>
"""
'''

    ast.parse(text)

except (
    SyntaxError,
    ValueError,
    StopIteration,
    IndexError,
) as exc:
    raise SystemExit(
        "Could not match the expected Progress code: "
        f"{exc}\nNo files changed."
    )


timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

backup = (
    ROOT
    / "app"
    / "backups"
    / f"progress_before_49_{timestamp}.py"
)

backup.parent.mkdir(parents=True, exist_ok=True)

shutil.copy2(path, backup)
path.write_text(text, encoding="utf-8")

print("Updated:", path)
print("Backup:", backup)
print(
    "Cumulative chart, title and picture cards updated. "
    "Stage 48 is retained."
)
print(
    "No source records, processed data or analysis outputs "
    "were changed."
)