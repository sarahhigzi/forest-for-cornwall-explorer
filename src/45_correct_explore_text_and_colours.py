# I used this script to tidy up wording and colours on Explore.
# It makes the text easier to follow and brings the page in line
# with the rest of the dashboard.

import ast
import textwrap
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "app/progress_page.py"
MARKER = "# PROGRESS_CHANGE_COLOURS_45"

BODY = """
trace.marker.color = [
    year_colour45(x, i)
    for i, x in enumerate(trace.x)
]
patterns45 = trace.marker.pattern.shape

if isinstance(patterns45, str):
    patterns45 = [patterns45] * len(trace.y)
elif patterns45 is None:
    patterns45 = [''] * len(trace.y)

trace.marker.pattern.shape = [
    'x'
    if y is not None and float(y) < 0
    else patterns45[i]
    for i, y in enumerate(trace.y)
]
""".lstrip()

STYLE = '''
# PROGRESS_CHANGE_COLOURS_45
PROGRESS_STYLE += """<style>
html body .st-key-pg_analysis52
[data-testid="stCaptionContainer"],
html body .st-key-pg_analysis52
[data-testid="stCaptionContainer"] p {
    font-family:Arial,Helvetica,sans-serif!important;
    font-size:14px!important;
    line-height:1.65!important;
    color:#687363!important;
    -webkit-text-fill-color:#687363!important;
    opacity:1!important;
}
</style>"""
'''


def main():
    original = PAGE.read_text(encoding="utf-8")

    if MARKER in original:
        print("Progress change colours are already updated.")
        return

    tree = ast.parse(original)
    functions = [
        node for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "polished_plot54"
    ]

    if "def year_colour45" not in original or not functions:
        raise SystemExit(
            "Run the previous shared-palette update first. "
            "No files changed."
        )

    matches = []
    for node in ast.walk(functions[-1]):
        if (
            isinstance(node, ast.If)
            and ast.unparse(node.test)
            == "key == 'pg_change52'"
        ):
            matches.append(node)

    if len(matches) != 1:
        raise SystemExit(
            "Expected change-chart colour section "
            "not found. No files changed."
        )

    branch = matches[0]
    first = branch.body[0]
    last = branch.body[-1]

    lines = original.splitlines(keepends=True)
    lines[first.lineno-1:last.end_lineno] = [
        textwrap.indent(
            BODY, " " * first.col_offset
        )
    ]
    updated = "".join(lines)

    old_descriptions = [
        "Forest green shows an increase; ochre shows a decrease.",
        "Teal shows an increase; gold shows a decrease.",
    ]
    for old in old_descriptions:
        updated = updated.replace(
            old,
            "Colours identify years; crossed hatching "
            "marks a decrease.",
        )

    updated = updated.rstrip() + "\n\n" + STYLE
    ast.parse(updated)

    backups = ROOT / "app/backups"
    backups.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S_%f"
    )
    backup = backups / (
        "progress_before_change_colours_45_"
        + stamp + ".py"
    )

    backup.write_text(original, encoding="utf-8")
    PAGE.write_text(updated, encoding="utf-8")

    print("Updated:", PAGE)
    print("Backup:", backup)


if __name__ == "__main__":
    main()