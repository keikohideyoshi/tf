#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(realpath "$0")")"
if python3 -c 'import PySide6,pyqtgraph,bs4,openpyxl' 2>/dev/null; then exec python3 app.py "$@"; fi
if [[ ! -d .venv ]]; then python3 -m venv .venv; fi
if ! .venv/bin/python -c 'import PySide6,pyqtgraph,bs4,openpyxl' 2>/dev/null; then .venv/bin/python -m pip install -r requirements.txt; fi
exec .venv/bin/python app.py "$@"
