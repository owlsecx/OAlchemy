from __future__ import annotations

from .identity import __author__, __version__, __website__
from .ui import C, _strip_ansi, color, terminal_width
from .config import CONFIG_FILE, HISTORY_FILE

# ═══════════════════════════════════════════════════════════════
# HELP
# ═══════════════════════════════════════════════════════════════

def show_help() -> None:
    w = min(terminal_width(), 72)
    inner = w - 2  # space inside ║ ... ║

    def _pad(text: str, width: int) -> str:
        """Pad text to visible width, accounting for ANSI codes."""
        visible = len(_strip_ansi(text))
        return text + " " * max(0, width - visible)

    def box_line(content: str = "") -> None:
        padded = _pad(content, inner)
        print(color("║", C.CYAN) + padded + color("║", C.CYAN))

    def box_hdr(title: str) -> None:
        txt = color(f" ◈  {title}", C.BOLD + C.WHITE)
        box_line(txt)

    def box_sep() -> None:
        print(color("╠" + "═" * inner + "╣", C.CYAN))

    def box_item(key: str, desc: str) -> None:
        k_part = color(f"  {key:<6}", C.GREEN + C.BOLD)
        d_part = color(desc, C.WHITE)
        box_line(k_part + d_part)

    def box_row(text: str) -> None:
        box_line(color(f"  {text}", C.DIM))

    print()
    print(color("╔" + "═" * inner + "╗", C.CYAN))
    box_line(color(f"  OAlchemy v{__version__}  ─  Professional Data Processing Toolkit", C.BOLD + C.CYAN))
    box_line(color(f"  {__author__}   │   {__website__}", C.DIM))
    box_sep()

    box_hdr("MODULES")
    box_line()
    modules = [
        ("[1]",  "Hash              ", "MD5/SHA-1/SHA-2/SHA-3/BLAKE2/HMAC/CRC"),
        ("[2]",  "Encode / Decode   ", "Base64/32/85, Hex, URL, Binary, Morse, HTML"),
        ("[R]",  "Reveal            ", "Identify unknown data and unwrap one layer"),
        ("[3]",  "Text Analysis     ", "Entropy, patterns, readability, char stats"),
        ("[4]",  "Text Transform    ", "Reverse, case, sort, Caesar, Vigenère, XOR"),
        ("[5]",  "File Integrity    ", "Hash, verify, compare, directory manifest"),
        ("[6]",  "JSON Tools        ", "Pretty/minify/validate/diff/merge/query"),
        ("[7]",  "Password Tools    ", "Strength, generator, passphrase, PBKDF2"),
        ("[8]",  "Cipher Tools      ", "Caesar, Vigenère, Atbash, ROT-N, Bacon, Rail Fence"),
        ("[9]",  "Base Converter    ", "Convert between any bases 2–36"),
        ("[A]",  "Regex Playground  ", "Match, replace, split, group extraction"),
        ("[B]",  "Diff & Compare    ", "Unified/side-by-side/char-level diff"),
        ("[C]",  "Format Converter  ", "JSON↔CSV↔XML↔YAML↔TOML"),
        ("[D]",  "Wordlist Generator", "Permutations, leet, masks, case mutations"),
        ("[E]",  "Network Utilities ", "DNS, CIDR, IP classify, URL parse"),
        ("[S]",  "Settings          ", "Configure OAlchemy behaviour"),
        ("[H]",  "History           ", "View and search past operations"),
        ("[?]",  "Help              ", "This reference screen"),
    ]
    for key, label, desc in modules:
        k = color(key, C.GREEN)
        l = color(label, C.WHITE + C.BOLD)
        d = color(f"─ {desc}", C.DIM)
        box_line(f"  {k}  {l} {d}")
    box_line()
    box_sep()

    box_hdr("INPUT METHODS")
    box_line()
    box_row("[1] Type / paste text  (blank line to finish)")
    box_row("[2] Load from file path")
    box_row("[S] Pipe via stdin  (non-interactive)")
    box_line()
    box_sep()

    box_hdr("SAVE RESULTS")
    box_line()
    box_row("After each operation you can save output to:")
    box_row("  [1] Default save directory (see Settings)")
    box_row("  [2] Current working directory")
    box_row("  [3] Home directory")
    box_row("  [4] Any custom path you type")
    box_row("You can also copy results to clipboard.")
    box_line()
    box_sep()

    box_hdr("CLI USAGE  (pipe / scripting)")
    box_line()
    box_row("OAlchemy --help")
    box_row("echo 'hello' | OAlchemy --hash sha256")
    box_row("echo 'hello' | OAlchemy --encode b64")
    box_row("OAlchemy --hash sha256 --file /etc/hostname")
    box_row("OAlchemy --reveal --file unknown.txt")
    box_row("echo 'aGVsbG8=' | OAlchemy --reveal")
    box_row("OAlchemy --base --from 10 --to 16 255")
    box_line()
    box_sep()

    box_hdr("FILES")
    box_line()
    box_row(f"History : {HISTORY_FILE}")
    box_row(f"Config  : {CONFIG_FILE}")
    box_line()
    print(color("╚" + "═" * inner + "╝", C.CYAN))
    print()

