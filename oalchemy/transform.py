from __future__ import annotations

import random
import re
import unicodedata
from collections import OrderedDict
from typing import Any, Dict

from .ui import C, color, err, info, print_header, section
from .config import log_result
from .prompts import choose_input, display_result, offer_clipboard, offer_save

# ═══════════════════════════════════════════════════════════════
# MODULE 4 — TEXT TRANSFORM
# ═══════════════════════════════════════════════════════════════

_TRANSFORM_OPS: Dict[str, str] = OrderedDict([
    ("1",  "Reverse text"),
    ("2",  "Clean whitespace"),
    ("3",  "UPPERCASE"),
    ("4",  "lowercase"),
    ("5",  "Title Case"),
    ("6",  "Sentence case"),
    ("7",  "Camel → Snake"),
    ("8",  "Snake → Camel"),
    ("9",  "Kebab → Snake"),
    ("A",  "Remove duplicate lines"),
    ("B",  "Sort lines (A→Z)"),
    ("C",  "Sort lines (Z→A)"),
    ("D",  "Remove empty lines"),
    ("E",  "Trim each line"),
    ("F",  "Remove non-printable"),
    ("G",  "Normalize Unicode (NFKD)"),
    ("H",  "Caesar Cipher"),
    ("I",  "Vigenère Cipher"),
    ("J",  "XOR with key"),
    ("K",  "Regex filter lines"),
    ("L",  "Find & Replace"),
    ("M",  "Line numbering"),
    ("N",  "Reverse lines order"),
    ("O",  "Shuffle lines"),
    ("P",  "Wrap at column"),
    ("Q",  "Remove comments (# //)"),
    ("R",  "Deduplicate words"),
    ("S",  "Squeeze repeated chars"),
])

def _vigenere(text: str, key: str, decrypt: bool = False) -> str:
    key = key.upper()
    if not key or not re.fullmatch(r"[A-Za-z]+", key):
        raise ValueError("Vigenère key must be alphabetic.")
    out = []
    ki = 0
    for c in text:
        if c.isascii() and c.isalpha():
            b = ord("A") if c.isupper() else ord("a")
            k = ord(key[ki % len(key)]) - ord("A")
            shift = -k if decrypt else k
            out.append(chr((ord(c) - b + shift) % 26 + b))
            ki += 1
        else:
            out.append(c)
    return "".join(out)

def _xor_bytes(data: bytes, key: bytes) -> bytes:
    if not key:
        raise ValueError("XOR key must not be empty.")
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))

def module_transform() -> None:
    print_header("Text Transform")
    section("Modes")
    for k, v in _TRANSFORM_OPS.items():
        print(f"  {color('['+k+']', C.GREEN)}  {color(v, C.WHITE)}")
    print()
    ch = input(color("  [»] Choose: ", C.CYAN)).strip().upper()
    if ch not in _TRANSFORM_OPS:
        err("Invalid choice."); return
    op_name = _TRANSFORM_OPS[ch]
    text, raw = choose_input()
    if text is None:
        return
    extra: Any = None

    # Gather extra params
    if ch == "H":
        s = input(color("  [»] Shift [default 13]: ", C.CYAN)).strip()
        try:
            extra = int(s) if s else 13
        except ValueError:
            extra = 13
    elif ch == "I":
        extra = {"key": input(color("  [»] Vigenère key: ", C.CYAN)).strip()}
        mode_r = input(color("  [»] Mode [E]ncrypt / [D]ecrypt: ", C.CYAN)).strip().upper()
        extra["decrypt"] = (mode_r == "D")
    elif ch == "J":
        k_r = input(color("  [»] XOR key (hex or text): ", C.CYAN)).strip()
        try:
            extra = bytes.fromhex(k_r)
        except ValueError:
            extra = k_r.encode()
    elif ch == "K":
        extra = input(color("  [»] Regex pattern: ", C.CYAN)).strip()
    elif ch == "L":
        find = input(color("  [»] Find    : ", C.CYAN))
        repl = input(color("  [»] Replace : ", C.CYAN))
        extra = (find, repl)
    elif ch == "P":
        w_r = input(color("  [»] Column width [default 80]: ", C.CYAN)).strip()
        extra = int(w_r) if w_r.isdigit() else 80
    elif ch == "S":
        extra = input(color("  [»] Character to squeeze (blank = all runs): ", C.CYAN)).strip()

    result = text
    lines  = text.splitlines()
    data   = raw if isinstance(raw, (bytes, bytearray)) else text.encode("utf-8")

    try:
        if   ch == "1": result = text[::-1]
        elif ch == "2": result = " ".join(text.split())
        elif ch == "3": result = text.upper()
        elif ch == "4": result = text.lower()
        elif ch == "5": result = text.title()
        elif ch == "6":
            result = ". ".join(s.strip().capitalize() for s in re.split(r"\.\s*", text) if s.strip())
        elif ch == "7":
            s = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", text)
            result = re.sub(r"([a-z])([A-Z])", r"\1_\2", s).lower()
        elif ch == "8":
            parts = text.split("_")
            result = parts[0] + "".join(p.title() for p in parts[1:])
        elif ch == "9":
            result = text.replace("-", "_")
        elif ch == "A":
            seen: set = set(); dedup = []
            for line in lines:
                if line not in seen:
                    seen.add(line); dedup.append(line)
            result = "\n".join(dedup)
            info(f"Removed {len(lines) - len(dedup)} duplicate lines.")
        elif ch == "B": result = "\n".join(sorted(lines))
        elif ch == "C": result = "\n".join(sorted(lines, reverse=True))
        elif ch == "D": result = "\n".join(l for l in lines if l.strip())
        elif ch == "E": result = "\n".join(l.strip() for l in lines)
        elif ch == "F": result = "".join(c for c in text if c.isprintable() or c in "\n\t")
        elif ch == "G":
            result = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
        elif ch == "H":
            shift = extra % 26
            def caesar(s: str, n: int) -> str:
                out = []
                for c in s:
                    if c.isascii() and c.isalpha():
                        b = ord("A") if c.isupper() else ord("a")
                        out.append(chr((ord(c) - b + n) % 26 + b))
                    else:
                        out.append(c)
                return "".join(out)
            result = caesar(text, shift)
        elif ch == "I":
            result = _vigenere(text, extra["key"], extra["decrypt"])
        elif ch == "J":
            xored = _xor_bytes(data, extra)
            result = xored.hex()
            info("XOR result shown as hex. Save binary with offer below.")
        elif ch == "K":
            try:
                pat = re.compile(extra)
                matched = [l for l in lines if pat.search(l)]
                result  = "\n".join(matched)
                info(f"{len(matched)}/{len(lines)} lines matched.")
            except re.error as e:
                err(f"Regex error: {e}"); return
        elif ch == "L":
            find, repl = extra
            cnt    = text.count(find)
            result = text.replace(find, repl)
            info(f"Replaced {cnt} occurrence(s).")
        elif ch == "M":
            w = len(str(len(lines)))
            result = "\n".join(f"{i+1:>{w}}: {l}" for i, l in enumerate(lines))
        elif ch == "N": result = "\n".join(reversed(lines))
        elif ch == "O":
            shuffled = lines[:]
            random.shuffle(shuffled)
            result = "\n".join(shuffled)
        elif ch == "P":
            import textwrap
            result = "\n".join(textwrap.fill(l, width=extra) for l in lines)
        elif ch == "Q":
            result = "\n".join(
                re.sub(r"(#|//).*$", "", l) for l in lines
            )
        elif ch == "R":
            seen2: set = set(); uniq2 = []
            for w in text.split():
                if w not in seen2:
                    seen2.add(w); uniq2.append(w)
            result = " ".join(uniq2)
        elif ch == "S":
            if extra:
                result = re.sub(re.escape(extra) + r"+", extra, text)
            else:
                result = re.sub(r"(.)\1+", r"\1", text)
    except Exception as e:
        err(f"Operation failed: {e}"); return

    display_result(op_name, result)
    section("Delta")
    print(f"    {color('Before:', C.CYAN)} {color(f'{len(text):,} chars', C.WHITE)}")
    print(f"    {color('After :', C.CYAN)} {color(f'{len(result):,} chars', C.WHITE)}")
    diff = len(result) - len(text)
    if diff:
        diff_clr = C.GREEN if diff < 0 else C.YELLOW
        print(f"    {color('Delta :', C.CYAN)} {color(f'{diff:+,} chars', diff_clr)}")
    log_result("Transform/" + op_name, text[:80], result[:80])
    print()
    offer_save(result, "oalchemy_transform.txt")
    offer_clipboard(result)

