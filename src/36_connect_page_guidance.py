# I used this script to connect the help text to the dashboard
# pages. It puts the guidance where people can read it while
# looking at the information it explains.

import ast
import shutil
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
path=ROOT/'app/app.py'
if not (ROOT/'app/page_guidance.py').is_file():raise SystemExit('Save app/page_guidance.py first.')
source=path.read_text(encoding='utf-8')
tree=ast.parse(source)
if any(isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='render_page_guidance' for n in ast.walk(tree)):
    print('Page guidance is already connected. No launcher change needed.')
else:
    candidates=[]
    for node in tree.body:
        if not isinstance(node,ast.Expr) or not isinstance(node.value,ast.Call):continue
        call=node.value
        if isinstance(call.func,ast.Name) and call.func.id=='navigation':candidates.append(node)
        elif isinstance(call.func,ast.Attribute) and call.func.attr=='markdown' and any(isinstance(n,ast.Constant) and isinstance(n.value,str) and 'site-nav' in n.value for n in ast.walk(call)):
            candidates.append(node)
    if len(candidates)!=1:raise SystemExit('Navigation not found uniquely. No files changed; send the current app/app.py.')
    point=candidates[0].end_lineno
    lines=source.splitlines(keepends=True)
    update=''.join(lines[:point])+'\nfrom page_guidance import render_page_guidance\nrender_page_guidance(page)\n'+''.join(lines[point:])
    ast.parse(update)
    backup=ROOT/'app/backups/app_before_page_guidance.py'
    backup.parent.mkdir(parents=True,exist_ok=True)
    if not backup.exists():shutil.copy2(path,backup)
    path.write_text(update,encoding='utf-8')
    print('Updated:',path)
    print('Backup:',backup)
print('No raw data or analysis outputs were changed.')
