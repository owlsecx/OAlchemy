from __future__ import annotations

import sys
import time
from typing import Any, Dict, List, Tuple

from .identity import __website__
from .ui import C, banner, clear, color, err, pause, terminal_width, warn
from .history import show_history
from .hashing import module_hash
from .encode import module_encode
from .analyze import module_analyze
from .transform import module_transform
from .file_integrity import module_file_integrity
from .json_tools import module_json
from .password import module_password
from .cipher import module_cipher
from .baseconv import module_base_converter
from .regex import module_regex
from .diff import module_diff
from .formats import module_format_converter
from .wordlist import module_wordlist
from .network import module_network
from .settings import module_settings
from .help import show_help
from .reveal import module_reveal

# ═══════════════════════════════════════════════════════════════
# MAIN MENU
# ═══════════════════════════════════════════════════════════════

_MENU_ITEMS: List[Tuple[str, str, str, str]] = [
    ("1", C.GREEN,  "Hash              ",  "MD5/SHA-1/SHA-2/SHA-3/BLAKE2/HMAC"),
    ("2", C.GREEN,  "Encode / Decode   ",  "Base64/32/85, Hex, URL, Binary, Morse"),
    ("R", C.MAGENTA,"Reveal            ",  "Identify unknown data, unwrap one layer"),
    ("3", C.GREEN,  "Text Analysis     ",  "Entropy, patterns, readability"),
    ("4", C.GREEN,  "Text Transform    ",  "Reverse, case, sort, Caesar, XOR"),
    ("5", C.GREEN,  "File Integrity    ",  "Hash, verify, compare, manifest"),
    ("6", C.GREEN,  "JSON Tools        ",  "Pretty, minify, validate, diff, merge"),
    ("7", C.GREEN,  "Password Tools    ",  "Strength, generate, passphrase, PBKDF2"),
    ("8", C.CYAN,   "Cipher Tools      ",  "Caesar, Vigenère, Bacon, Rail Fence"),
    ("9", C.CYAN,   "Base Converter    ",  "Convert between any bases 2–36"),
    ("A", C.CYAN,   "Regex Playground  ",  "Match, replace, extract groups"),
    ("B", C.CYAN,   "Diff & Compare    ",  "Unified, side-by-side, char diff"),
    ("C", C.CYAN,   "Format Converter  ",  "JSON↔CSV↔XML↔YAML↔TOML"),
    ("D", C.MAGENTA,"Wordlist Generator",  "Permutations, leet, masks, combos"),
    ("E", C.MAGENTA,"Network Utilities ",  "DNS, CIDR, IP classify, URL parse"),
    ("S", C.YELLOW, "Settings          ",  "Configure OAlchemy"),
    ("H", C.YELLOW, "History           ",  "View & search past operations"),
    ("?", C.BLUE,   "Help              ",  "Usage guide"),
    ("X", C.RED,    "Exit              ",  ""),
]

_DISPATCH: Dict[str, Any] = {
    "1": module_hash,
    "2": module_encode,
    "R": module_reveal,
    "3": module_analyze,
    "4": module_transform,
    "5": module_file_integrity,
    "6": module_json,
    "7": module_password,
    "8": module_cipher,
    "9": module_base_converter,
    "A": module_regex,
    "B": module_diff,
    "C": module_format_converter,
    "D": module_wordlist,
    "E": module_network,
    "S": module_settings,
    "H": show_history,
    "?": show_help,
}

def main_menu() -> None:
    while True:
        clear(); banner()
        for key, clr, label, desc in _MENU_ITEMS:
            desc_s = color(f"─ {desc}", C.DIM) if desc else ""
            print(f"  {color('['+key+']', clr)}  {color(label, C.WHITE)} {desc_s}")
        print()
        print(color("─" * min(terminal_width(), 70), C.CYAN))
        choice = input(color("[»] Select option: ", C.YELLOW)).strip().upper()
        if choice == "X":
            print(color(f"\n  [✔] Goodbye! — {__website__}\n", C.GREEN))
            sys.exit(0)
        fn = _DISPATCH.get(choice)
        if fn:
            clear()
            try:
                fn()
            except KeyboardInterrupt:
                warn("Operation cancelled.")
            pause()
        else:
            err(f"Unknown option '{choice}'. Type ? for help.")
            time.sleep(1)

