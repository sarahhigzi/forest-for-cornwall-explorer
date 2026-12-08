# I used this script to fix how the icons appear on the summary
# cards. The icons help people recognise the type of figure each
# card shows at a glance.

import ast
import shutil
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'app'
BACKUPS = APP / 'backups/stage32'
ICONS = {
 'trees': ('#c1d2ca','#103f32','<path d="M16 26V14m0 6-5-4m5 1 4-4"/><path d="M10 22c-8 0-9-10-3-12-1-6 8-9 11-4 7-3 13 6 7 10 3 5-2 10-7 7"/>'),
 'area': ('#c6ded2','#16382C','<path d="M16 28V15M16 21C8 21 6 15 6 9c8 0 10 5 10 12ZM16 17C16 9 21 6 27 6c0 8-4 11-11 11Z"/>'),
 'hedge': ('#e5d4ae','#ffffff','<path d="M4 27 27 4M9 22l-4-6m9 1-4-7m9 2-4-7M10 21l8 1m-3-6 8 1m-3-6 8 1"/>'),
 'projects': ('#b8d5df','#ffffff','<path d="M16 29S6 19 6 12a10 10 0 0 1 20 0c0 7-10 17-10 17Z"/><circle cx="16" cy="12" r="3.5"/>'),
 'areas': ('#cadfd1','#16382C','<path d="m3 7 8-4 10 4 8-4v22l-8 4-10-4-8 4Z"/><path d="M11 3v22M21 7v22"/>'),
 'unrecorded': ('#e5d4ae','#705827','<circle cx="16" cy="16" r="11"/><path d="M10 16h12"/>'),
 'distance': ('#b8d5df','#234f62','<path d="m4 22 18-18 6 6-18 18Z"/><path d="m10 16 3 3m1-7 3 3m1-7 3 3"/>'),
 'habitat': ('#cadfd1','#16382C','<path d="m3 24 8-16 8 16H3Zm12 0 7-13 7 13H15ZM11 24v5m11-5v5"/>'),
 'connections': ('#c6ded2','#16382C','<circle cx="6" cy="16" r="3"/><circle cx="25" cy="7" r="3"/><circle cx="25" cy="25" r="3"/><path d="m9 15 13-7M9 17l13 7"/>')
}


def backup(path):
    destination = BACKUPS / path.name
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.exists():
        shutil.copy2(path,destination)


def rewrite(path):
    source = path.read_text(encoding='utf-8')
    tree = ast.parse(source)
    lines = source.splitlines(keepends=True)
    edits = []
    for node in ast.walk(tree):
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr == 'markdown' and isinstance(node.func.value,ast.Name) and node.func.value.id == 'st':
            func = node.func
            edits.append((func.lineno-1,func.col_offset,func.end_col_offset))
    for line,start,end in sorted(edits,reverse=True):
        encoded = lines[line].encode('utf-8')
        lines[line] = (encoded[:start] + b'styled_markdown' + encoded[end:]).decode('utf-8')
    updated = ''.join(lines)
    if edits and 'from summary_card_icons import styled_markdown' not in updated:
        parsed = ast.parse(updated)
        insert = 0
        if parsed.body and isinstance(parsed.body[0],ast.Expr) and isinstance(parsed.body[0].value,ast.Constant) and isinstance(parsed.body[0].value.value,str):
            insert = parsed.body[0].end_lineno
        for node in parsed.body:
            if isinstance(node,ast.ImportFrom) and node.module == '__future__':
                insert = max(insert,node.end_lineno)
        parts = updated.splitlines(keepends=True)
        updated = ''.join(parts[:insert]) + '\nfrom summary_card_icons import styled_markdown\n' + ''.join(parts[insert:])
    ast.parse(updated)
    if updated != source:
        backup(path); path.write_text(updated,encoding='utf-8')
        print('Updated:',path.name)


def main():
    if not (APP / 'summary_card_icons.py').is_file():
        raise SystemExit('Save app/summary_card_icons.py first.')
    css_path = APP / 'summary_cards.css'
    if not css_path.exists():
        raise SystemExit('Run Stage 31 first so the shared summary-card stylesheet exists.')
    source = css_path.read_text(encoding='utf-8')
    marker = '/* Stage 32: measure-specific icons */'
    source = source.split(marker)[0].rstrip() + '\n' + marker + '\n'
    for kind,(background,stroke,paths) in ICONS.items():
        svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" fill="none" stroke="{stroke}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{paths}</svg>'
        selector = f'.stApp div[data-card-kind="{kind}"][data-card-kind]'
        source += f'{selector}::before{{background-color:{background}!important;background-image:url("data:image/svg+xml,{quote(svg,safe="")}")!important;background-position:center!important;background-repeat:no-repeat!important;background-size:32px!important}}\n'
        source += f'{selector}::after{{background:{background}!important}}\n'
    source += '.stApp .pa-stat::before{display:none!important}.stApp .pa-stat .pa-icon{display:grid;place-items:center;width:60px;height:60px;border-radius:50%;flex-shrink:0}\n'
    for index,background in enumerate(['#b8d5df','#cadfd1','#e5d4ae'],1):
        source += f'.stApp .pa-stat:nth-child({index}) .pa-icon{{background:{background}!important}}\n'
    backup(css_path);css_path.write_text(source,encoding='utf-8')
    for name in ['ui.py','pages.py','water_page.py','nature_page.py','people_page.py','climate_page.py','opportunities_page.py']:
        path = APP / name
        if path.is_file():
            rewrite(path)
    print('Updated:',css_path)
    print('Backups:',BACKUPS)
    print('Home page, figures, calculations and filters retained.')


if __name__ == '__main__':
    main()
