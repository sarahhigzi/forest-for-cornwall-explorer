# I used this script to change how the Explore instructions
# look. It makes the help easier to spot and read alongside
# the rest of the page.

from pathlib import Path
import ast
import shutil


ROOT = Path(__file__).resolve().parents[1]


REPLACEMENT = '''
def instructions():
    style = """
    <style>
    .ex43-guide,
    .ex43-guide * {
        box-sizing: border-box;
        font-family: Arial, Helvetica, sans-serif !important;
    }

    .ex43-guide {
        margin: 15px 0 27px;
    }

    .ex43-kicker {
        font-size: 10px;
        letter-spacing: .17em;
        font-weight: 600;
        color: #387f78;
        margin-bottom: 11px;
    }

    .ex43-heading {
        font-size: clamp(25px, 2.5vw, 35px);
        font-weight: 600;
        color: #153d32;
        line-height: 1.15;
        letter-spacing: -.045em;
        margin: 0;
    }

    .ex43-grid {
        position: relative;
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 23px;
        margin-top: 22px;
        padding-top: 24px;
        isolation: isolate;
    }

    .ex43-grid::before {
        content: "";
        position: absolute;
        top: 0;
        left: 16.67%;
        right: 16.67%;
        height: 1px;
        background: linear-gradient(
            to right,
            #879b54,
            #387f78,
            #b18b4c
        );
    }

    .ex43-card {
        --accent: #879b54;
        --tint: #edf0e3;

        position: relative;
        display: flex;
        flex-direction: column;
        min-width: 0;
        min-height: 240px;
        padding: 23px;
        border: 1px solid #dfe4d5;
        border-radius: 22px;
        background: #fbfbf6;
        box-shadow: 0 7px 20px rgba(35,55,35,.035);
    }

    .ex43-card::before {
        content: "";
        position: absolute;
        top: -28px;
        left: calc(50% - 4px);
        width: 8px;
        height: 8px;
        border: 2px solid #f7f6f0;
        border-radius: 50%;
        background: var(--accent);
    }

    .ex43-card.filter {
        --accent: #387f78;
        --tint: #e6efeb;
    }

    .ex43-card.explore {
        --accent: #b18b4c;
        --tint: #f3ecdf;
    }

    .ex43-card-top {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 15px;
        margin-bottom: 20px;
    }

    .ex43-label {
        color: var(--accent);
        font-size: 10px;
        font-weight: 600;
        letter-spacing: .15em;
    }

    .ex43-number {
        display: grid;
        place-items: center;
        width: 35px;
        height: 35px;
        flex-shrink: 0;
        border-radius: 50%;
        background: var(--tint);
        color: var(--accent);
        font-size: 13px;
    }

    .ex43-guide .ex43-card h3 {
        font-family: Arial, Helvetica, sans-serif !important;
        font-size: clamp(18px, 1.8vw, 23px) !important;
        font-weight: 600 !important;
        line-height: 1.25 !important;
        letter-spacing: -.035em;
        color: #153d32 !important;
        margin: 0 0 10px !important;
        padding: 0 !important;
    }

    .ex43-guide .ex43-card p {
        font-size: 12px !important;
        font-weight: 400 !important;
        line-height: 1.75 !important;
        color: #6c7666 !important;
        margin: 0 0 22px !important;
    }

    .ex43-footer {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 12px;
        margin-top: auto;
        padding-top: 15px;
        border-top: 1px solid #e2e6d9;
        color: var(--accent);
        font-size: 11px;
        font-weight: 600;
    }

    .ex43-footer span {
        font-size: 20px;
        font-weight: 400;
        line-height: 1;
    }

    @media (max-width: 850px) {
        .ex43-grid {
            gap: 14px;
        }

        .ex43-card {
            padding: 19px;
        }
    }

    @media (max-width: 700px) {
        .ex43-grid {
            grid-template-columns: 1fr;
            gap: 14px;
            padding-top: 0;
            margin-top: 18px;
        }

        .ex43-grid::before,
        .ex43-card::before {
            display: none;
        }

        .ex43-card {
            min-height: 0;
        }

        .ex43-card-top {
            margin-bottom: 15px;
        }
    }
    </style>
    """

    steps = [
        (
            "search",
            "SEARCH",
            "01",
            "Find a project or place",
            "Type a project identifier or choose Places to "
            "search a Cornwall town. Select a suggestion "
            "to move the map.",
            "Choose a suggestion",
        ),
        (
            "filter",
            "FILTER",
            "02",
            "Choose what to show",
            "Open Project filters to compare years, planting "
            "types and funding. A project can have more "
            "than one planting type.",
            "Adjust the project filters",
        ),
        (
            "explore",
            "EXPLORE",
            "03",
            "Select a project",
            "Click a project point to read its details. "
            "Use + and − to zoom, or drag the map to explore.",
            "Read the project details",
        ),
    ]

    cards = "".join(
        f'<article class="ex43-card {kind}">'
        '<div class="ex43-card-top">'
        f'<span class="ex43-label">{label}</span>'
        f'<span class="ex43-number">{number}</span>'
        '</div>'
        f'<h3>{title}</h3>'
        f'<p>{description}</p>'
        '<div class="ex43-footer">'
        f'{footer}<span aria-hidden="true">→</span>'
        '</div>'
        '</article>'
        for (
            kind,
            label,
            number,
            title,
            description,
            footer,
        ) in steps
    )

    return (
        style
        + '<section class="ex43-guide" '
        'aria-labelledby="ex43-heading">'
        '<div class="ex43-kicker">GETTING STARTED</div>'
        '<div id="ex43-heading" class="ex43-heading" '
        'role="heading" aria-level="2">'
        'How to use this map'
        '</div>'
        '<div class="ex43-grid">'
        + cards
        + '</div></section>'
    )
'''


def main():
    path = ROOT / "app/explore_page.py"

    original = path.read_text(encoding="utf-8")
    tree = ast.parse(original)

    node = next(
        (
            item
            for item in tree.body
            if isinstance(item, ast.FunctionDef)
            and item.name == "instructions"
        ),
        None,
    )

    if node is None:
        raise ValueError(
            "The instructions function was not found. "
            "No files changed."
        )

    lines = original.splitlines(keepends=True)

    updated = (
        "".join(lines[:node.lineno - 1])
        + REPLACEMENT.strip()
        + "\n"
        + "".join(lines[node.end_lineno:])
    )

    compile(
        updated,
        str(path),
        "exec",
    )

    backup = (
        ROOT
        / "app/backups"
        / "explore_page_before_stage43.py"
    )

    backup.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if not backup.exists():
        shutil.copy2(path, backup)

    path.write_text(
        updated,
        encoding="utf-8",
    )

    print(
        "Updated: app/explore_page.py "
        "— instruction cards only."
    )

    print(
        "Backup: app/backups/"
        "explore_page_before_stage43.py"
    )

    print(
        "Map behaviour, project selection "
        "and data were not changed."
    )


if __name__ == "__main__":
    main()