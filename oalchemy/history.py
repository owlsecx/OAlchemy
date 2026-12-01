from __future__ import annotations

import json

from .ui import C, color, err, info, ok, print_header, section, table, warn
from .config import HISTORY_FILE

def show_history() -> None:
    print_header("Operation History")
    if not HISTORY_FILE.exists():
        err("No history found."); return
    try:
        history = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except Exception:
        err("Could not read history."); return
    if not history:
        info("History is empty."); return

    print()
    filter_r = input(color("  [»] Filter by keyword (Enter to skip): ", C.CYAN)).strip().lower()
    if filter_r:
        history = [e for e in history if
                   filter_r in e.get("operation", "").lower() or
                   filter_r in e.get("input_preview", "").lower()]
    if not history:
        warn("No matching records."); return

    section(f"Records — {len(history)} total (last 40 shown)")
    headers = ["#", "Timestamp", "Operation", "Input Preview"]
    rows = []
    for i, e in enumerate(history[-40:], 1):
        rows.append([
            str(i),
            e.get("timestamp", "")[:19],
            e.get("operation", "")[:22],
            e.get("input_preview", "")[:20],
        ])
    table(headers, rows, [C.DIM, C.WHITE, C.CYAN, C.DIM])
    print()
    if input(color("  [»] Clear history? [y/N]: ", C.RED)).strip().lower() == "y":
        try:
            HISTORY_FILE.write_text("[]", encoding="utf-8")
            ok("History cleared.")
        except Exception as e:
            err(f"Could not clear: {e}")

