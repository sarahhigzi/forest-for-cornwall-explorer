# I used this script to make the main figure cards look consistent
# across the dashboard. It brings their layout and styling into
# line so the figures are presented in a familiar way on each page.

import ast
import re
import shutil
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / 'app'
BACKUPS = APP / 'backups/stage31'


def backup(path):
    target = BACKUPS / path.relative_to(APP)
    target.parent.mkdir(parents=True, exist_ok=True)
    if not target.exists():
        shutil.copy2(path, target)


def main():
    targets = [APP / name for name in ['ui.py','pages.py','water_page.py','nature_page.py']]
    classes = {'stat-card','nr-stat','w-stat','water-stat','wt-stat','water-kpi','w-kpi'}
    containers = {'nr-stats','w-stats','water-stats','wt-stats','water-kpis','w-kpis'}
    for path in targets:
        if not path.is_file():
            continue
        text = path.read_text(encoding='utf-8')
        # Discover exact summary-card classes in the locally installed page.
        for node in ast.walk(ast.parse(text)):
            if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
                continue
            for names in re.findall(r'class=[\"\']([^\"\']+)[\"\']', node.value):
                for name in names.split():
                    if not re.fullmatch(r'[a-zA-Z][a-zA-Z0-9_-]*',name):
                        continue
                    if re.search(r'(?:^|[-_])(stats|kpis|metrics)$',name):
                        containers.add(name)
                    elif re.search(r'(?:^|[-_])(stat|kpi|metric)(?:-card)?$',name):
                        classes.add(name)
    card = ','.join('.stApp .' + name for name in sorted(classes))
    grid = ','.join('.stApp .' + name for name in sorted(containers))
    svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" fill="none" stroke="%2316382c" stroke-width="1.8"><path d="M16 28V15M16 21C8 21 6 15 6 9c8 0 10 5 10 12ZM16 17C16 9 21 6 27 6c0 8-4 11-11 11Z"/></svg>'
    # Use plain escaped SVG data: icons are decorative, never data marks.
    icon = 'url("data:image/svg+xml,' + quote(svg.replace('%23','#')) + '")'
    css = f'''/* Shared Home-reference summary card design. */
{grid}{{display:grid!important;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:18px!important;margin:18px 0 24px!important}}
:is({card}){{position:relative!important;box-sizing:border-box;min-height:148px!important;background:#fffdf8!important;border:1px solid #d3ddd0!important;border-radius:12px!important;padding:34px 18px 30px 96px!important;box-shadow:0 4px 13px #16382c0b!important;display:flex!important;flex-direction:column!important;justify-content:center!important;overflow:hidden}}
:is({card})::before{{content:"";position:absolute;left:20px;top:34px;width:60px;height:60px;border-radius:50%;background:#c4d6cc {icon} center/32px no-repeat}}
:is({card})::after{{content:"";position:absolute;left:20px;right:20px;bottom:13px;height:1px;background:#a7c0af}}
:is({card}) :is(strong,.stat-value,.kpi-value,.metric-value){{font-family:Georgia,"Times New Roman",serif!important;font-size:clamp(25px,2vw,34px)!important;line-height:1.15!important;font-weight:700!important;color:#10382d!important;margin:0 0 5px!important;order:0}}
:is({card}) :is(span,.stat-label,.kpi-label,.metric-label){{font-family:var(--font,Arial,sans-serif)!important;font-size:15px!important;font-weight:600!important;line-height:1.3!important;color:#435b4e!important;margin:0!important;order:1}}
:is({card}) .stat-note{{font:12px/1.4 var(--font,Arial,sans-serif)!important;color:#6a7c6f!important;order:2;margin-top:5px}}
:is({card}):nth-child(2)::before{{background-color:#cadfd1}}
:is({card}):nth-child(3)::before{{background-color:#e5d4ae}}
:is({card}):nth-child(3)::after{{background:#c5a764}}
:is({card}):nth-child(4)::before{{background-color:#b8d5df}}
:is({card}):nth-child(4)::after{{background:#8ebbc9}}
.stApp .stat-card.gold::before{{background-color:#e5d4ae}}
.stApp .stat-card.gold::after{{background:#c5a764}}
.stApp .stat-card.blue::before{{background-color:#b8d5df}}
.stApp .stat-card.blue::after{{background:#8ebbc9}}
.stApp .stat-card.sage::before{{background-color:#cadfd1}}
@media(max-width:1100px){{:is({card}){{padding-left:76px!important}}:is({card})::before{{left:14px;width:48px;height:48px}}}}
@media(max-width:700px){{{grid}{{grid-template-columns:1fr!important}}}}
'''
    css_path = APP / 'summary_cards.css'
    if css_path.exists():
        backup(css_path)
    css_path.write_text(css,encoding='utf-8')
    path = APP / 'app.py'
    text = path.read_text(encoding='utf-8')
    if '# Stage 31: shared summary-card design' not in text:
        tree = ast.parse(text)
        calls = [node for node in tree.body if isinstance(node, ast.Expr)
                 and isinstance(node.value, ast.Call)
                 and isinstance(node.value.func, ast.Subscript)]
        if len(calls) != 1 or 'PAGES' not in ast.unparse(calls[0].value.func):
            raise SystemExit('Could not find the final page-render call uniquely. Send app/app.py; no Python file changed.')
        lines = text.splitlines(keepends=True)
        insertion = calls[0].end_lineno
        addition = '''\n# Stage 31: shared summary-card design (after page-specific CSS).\nst.markdown("<style>" + (Path(__file__).resolve().parent / "summary_cards.css").read_text(encoding="utf-8") + "</style>", unsafe_allow_html=True)\n'''
        updated = ''.join(lines[:insertion]) + addition + ''.join(lines[insertion:])
        ast.parse(updated)
        backup(path)
        path.write_text(updated,encoding='utf-8')
    print('Saved:',css_path)
    print('Updated:',path)
    print('Summary card classes styled:', ', '.join(sorted(classes)))
    print('Backups:',BACKUPS)
    print('Raw data, figures, filters and map functions were not edited.')


if __name__ == '__main__':
    main()
