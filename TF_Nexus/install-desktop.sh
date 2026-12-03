#!/usr/bin/env bash
set -e
cd -- "$(dirname -- "$(realpath -- "$0")")"
python - <<'PY'
import os, tempfile
from pathlib import Path
p = Path.cwd()
# Desktop Entry string escaping and Exec argument escaping are separate layers.
def string(s):
    return str(s).replace('\\','\\\\').replace('\n','\\n').replace('\r','\\r').replace('\t','\\t')
def arg(s):
    s = str(s).replace('\\','\\\\').replace('"','\\"').replace('$','\\$').replace('`','\\`').replace('%','%%')
    return string('"'+s+'"')
base = Path(os.environ.get('XDG_DATA_HOME') or Path.home()/'.local/share')
if not base.is_absolute():
    base = Path.home()/'.local/share'
folder = base/'applications'
folder.mkdir(parents=True, exist_ok=True)
entry = folder/'tf-nexus.desktop'
content = ('[Desktop Entry]\nType=Application\nName=TF Nexus\n'
           'Comment=Túlélők Földje alkalmazásközpont\n'
           f'Exec=/bin/bash {arg(p/"start.sh")}\n'
           f'Icon={string(p/"assets/portal.svg")}\n'
           'Terminal=false\nCategories=Game;Utility;\n')
if not entry.exists() or entry.read_text(encoding='utf-8') != content:
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=folder, delete=False) as f:
        tmp = Path(f.name)
        f.write(content)
    try:
        tmp.chmod(0o644)
        tmp.replace(entry)
    finally:
        tmp.unlink(missing_ok=True)
PY
