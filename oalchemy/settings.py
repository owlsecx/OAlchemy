from __future__ import annotations

from pathlib import Path

from .ui import C, color, err, info, ok, print_header, section, table
from .config import CONFIG, CONFIG_FILE, _DEFAULT_CONFIG, load_config, save_config

# ═══════════════════════════════════════════════════════════════
# MODULE 15 — SETTINGS
# ═══════════════════════════════════════════════════════════════

def module_settings() -> None:
    print_header("Settings & Configuration")
    cfg = load_config()
    section("Current Configuration")
    table(["Key", "Value", "Description"], [
        ["max_history",     str(cfg.get("max_history", 500)),      "Max history entries"],
        ["truncate_output", str(cfg.get("truncate_output", 3000)), "Output character limit"],
        ["save_dir",        str(cfg.get("save_dir", str(Path.home()))), "Default save directory"],
        ["clipboard",       str(cfg.get("clipboard", True)),       "Clipboard support"],
        ["utc_timestamps",  str(cfg.get("utc_timestamps", False)), "Use UTC in timestamps"],
        ["spinner",         str(cfg.get("spinner", True)),         "Show spinner"],
    ], [C.CYAN, C.WHITE, C.DIM])
    print()
    print(color("  [1]", C.GREEN) + color("  Set max_history", C.WHITE))
    print(color("  [2]", C.GREEN) + color("  Set truncate_output", C.WHITE))
    print(color("  [3]", C.GREEN) + color("  Set default save_dir", C.WHITE))
    print(color("  [4]", C.GREEN) + color("  Toggle clipboard", C.WHITE))
    print(color("  [5]", C.GREEN) + color("  Toggle utc_timestamps", C.WHITE))
    print(color("  [6]", C.GREEN) + color("  Reset to defaults", C.WHITE))
    print(color("  [7]", C.GREEN) + color("  Show config file path", C.WHITE))
    print()
    ch = input(color("  [»] Choose (Enter to skip): ", C.CYAN)).strip()
    if ch == "1":
        v = input(color("  [»] max_history: ", C.CYAN)).strip()
        if v.isdigit(): cfg["max_history"] = int(v)
    elif ch == "2":
        v = input(color("  [»] truncate_output: ", C.CYAN)).strip()
        if v.isdigit(): cfg["truncate_output"] = int(v)
    elif ch == "3":
        v = input(color("  [»] save_dir (full path): ", C.CYAN)).strip().strip("'\"")
        if v:
            p = Path(v).expanduser()
            try:
                p.mkdir(parents=True, exist_ok=True)
                cfg["save_dir"] = str(p.resolve())
                ok(f"Default save directory set to: {color(str(p.resolve()), C.CYAN)}")
            except Exception as e:
                err(f"Cannot create directory: {e}")
    elif ch == "4":
        cfg["clipboard"] = not cfg.get("clipboard", True)
        info(f"Clipboard: {cfg['clipboard']}")
    elif ch == "5":
        cfg["utc_timestamps"] = not cfg.get("utc_timestamps", False)
        info(f"UTC timestamps: {cfg['utc_timestamps']}")
    elif ch == "6":
        cfg = dict(_DEFAULT_CONFIG)
        ok("Reset to defaults.")
    elif ch == "7":
        print(f"    {color('Config file:', C.CYAN)} {color(str(CONFIG_FILE), C.WHITE)}")
        return
    save_config(cfg)
    CONFIG.update(cfg)
    ok("Settings saved.")

