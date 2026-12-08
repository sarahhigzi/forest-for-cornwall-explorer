# I used this script to show the Explore instructions as cards.
# Each card gives people a short bit of help while they learn
# how to use the map.

from pathlib import Path
import ast
import runpy
import shutil


ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "app/explore_page.py"


def is_card_render(node):
    if not (
        isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Call)
    ):
        return False

    call = node.value

    return (
        isinstance(call.func, ast.Attribute)
        and isinstance(call.func.value, ast.Name)
        and call.func.value.id == "st"
        and call.func.attr == "html"
        and any(
            isinstance(item, ast.Call)
            and isinstance(item.func, ast.Name)
            and item.func.id == "instructions"
            for argument in call.args
            for item in ast.walk(argument)
        )
    )


def main():
    source = PAGE.read_text(encoding="utf-8")
    tree = ast.parse(source)

    instruction_function = next(
        (
            node
            for node in tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name == "instructions"
        ),
        None,
    )

    if instruction_function is None:
        raise SystemExit(
            "No instructions function found. "
            "No files changed."
        )

    instruction_source = ast.get_source_segment(
        source,
        instruction_function,
    )

    # Apply the card design if Stage 43 was saved but not run.
    if "ex43-card" not in instruction_source:
        stage43 = (
            ROOT
            / "src/43_restyle_explore_instructions.py"
        )

        if not stage43.is_file():
            raise SystemExit(
                "Save src/43_restyle_explore_instructions.py "
                "first, then run this script again."
            )

        print("Applying the Stage 43 card design first...")

        runpy.run_path(
            str(stage43),
            run_name="__main__",
        )

        source = PAGE.read_text(encoding="utf-8")
        tree = ast.parse(source)

    explore = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef)
        and node.name == "explore"
    )

    # Remove the previous combined guidance output.
    explore.body = [
        node
        for node in explore.body
        if not (
            (
                isinstance(node, ast.Assign)
                and any(
                    isinstance(target, ast.Name)
                    and target.id == "guidance"
                    for target in node.targets
                )
            )
            or is_card_render(node)
        )
    ]

    matches = []

    for index, node in enumerate(explore.body):
        if not (
            isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Call)
        ):
            continue

        call = node.value

        if not (
            isinstance(call.func, ast.Attribute)
            and call.func.attr == "markdown"
            and call.args
        ):
            continue

        contains_header = any(
            isinstance(item, ast.Call)
            and isinstance(item.func, ast.Name)
            and item.func.id == "header"
            for item in ast.walk(call.args[0])
        )

        if contains_header:
            matches.append(index)

    if len(matches) != 1:
        raise SystemExit(
            "Could not identify the Explore header safely. "
            "No display changes saved."
        )

    index = matches[0]

    explore.body[index].value.args[0] = ast.parse(
        "HOME_STYLE + STYLE + EXTRA_STYLE + header()",
        mode="eval",
    ).body

    # Render the cards explicitly, directly after the header.
    explore.body.insert(
        index + 1,
        ast.parse(
            "st.html(instructions())"
        ).body[0],
    )

    updated = (
        ast.unparse(
            ast.fix_missing_locations(tree)
        )
        + "\n"
    )

    compile(
        updated,
        str(PAGE),
        "exec",
    )

    backup = (
        ROOT
        / "app/backups"
        / "explore_page_before_stage44.py"
    )

    backup.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if not backup.exists():
        shutil.copy2(PAGE, backup)

    PAGE.write_text(
        updated,
        encoding="utf-8",
    )

    print("Updated:", PAGE)
    print(
        "The three cards now render separately "
        "between the header and filters."
    )
    print(
        "Map behaviour, project selection "
        "and data were not changed."
    )


if __name__ == "__main__":
    main()