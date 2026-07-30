"""Render the full AAPL report to docs/demo.svg for the README.

Usage: python scripts/render_demo.py [TICKER]
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rich.console import Console

import report

ticker = sys.argv[1] if len(sys.argv) > 1 else "AAPL"
report.console = Console(record=True, width=100, force_terminal=True)

import valuate

valuate.main([ticker])
out = Path(__file__).resolve().parent.parent / "docs" / "demo.svg"
out.parent.mkdir(exist_ok=True)
report.console.save_svg(str(out), title=f"python valuate.py {ticker}")
print(f"wrote {out}")
