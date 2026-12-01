#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
if python -c 'import PySide6, openpyxl' 2>/dev/null; then exec python main.py; fi
if [[ ! -x .venv/bin/python ]]; then python -m venv .venv; fi
.venv/bin/python -c 'import PySide6, openpyxl' 2>/dev/null || .venv/bin/python -m pip install PySide6 openpyxl
exec .venv/bin/python main.py
