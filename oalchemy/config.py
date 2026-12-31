from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional

from .ui import stamp

# ═══════════════════════════════════════════════════════════════
# HISTORY / PERSISTENCE
# ═══════════════════════════════════════════════════════════════

CONFIG_FILE  = Path.home() / ".oalchemy.json"
HISTORY_FILE = Path.home() / ".oalchemy_history.json"

_DEFAULT_CONFIG: Dict[str, Any] = {
    "theme":           "default",
    "save_previews":  False,  # Opt in only for non-sensitive data.
    "max_history":     500,
    "truncate_output": 3000,
    "save_dir":        str(Path.home() / "Documents"),
    "clipboard":       True,
    "spinner":         True,
    "utc_timestamps":  False,
}

def load_config() -> Dict[str, Any]:
    cfg = dict(_DEFAULT_CONFIG)
    if CONFIG_FILE.exists():
        try:
            cfg.update(json.loads(CONFIG_FILE.read_text(encoding="utf-8")))
        except Exception:
            pass
    return cfg

def save_config(cfg: Dict[str, Any]) -> None:
    try:
        CONFIG_FILE.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass

CONFIG = load_config()

def log_result(operation: str, inp: str, out: str, meta: Optional[Dict] = None) -> None:
    try:
        history: list = []
        if HISTORY_FILE.exists():
            try:
                history = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
            except Exception:
                history = []
        previews = CONFIG.get("save_previews") is True
        entry: Dict[str, Any] = {
            "timestamp": stamp(CONFIG.get("utc_timestamps", False)),
            "operation": operation,
            "input_preview":  str(inp)[:120] if previews else "[REDACTED]",
            "output_preview": str(out)[:120] if previews else "[REDACTED]",
        }
        if previews and meta:
            entry.update(meta)
        history.append(entry)
        limit = int(CONFIG.get("max_history", 500))
        HISTORY_FILE.write_text(
            json.dumps(history[-limit:], indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    except Exception:
        pass

