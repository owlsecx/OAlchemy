from __future__ import annotations

import math

from .ui import C, color, err, print_header, section, table
from .config import log_result
from .prompts import offer_clipboard, offer_save

# ═══════════════════════════════════════════════════════════════
# MODULE 9 — NUMBER BASE CONVERTER
# ═══════════════════════════════════════════════════════════════

_BASE_CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"

def _to_decimal(s: str, base: int) -> int:
    s = s.strip().upper()
    if s.startswith("0X"):
        s = s[2:]
        base = 16
    elif s.startswith("0B"):
        s = s[2:]
        base = 2
    elif s.startswith("0O"):
        s = s[2:]
        base = 8
    val = 0
    for c in s:
        idx = _BASE_CHARS.upper().index(c) if c in _BASE_CHARS.upper() else -1
        if idx < 0 or idx >= base:
            raise ValueError(f"Invalid character {c!r} for base {base}")
        val = val * base + idx
    return val

def _from_decimal(n: int, base: int) -> str:
    if n == 0:
        return "0"
    chars = []
    neg = n < 0
    n = abs(n)
    while n:
        chars.append(_BASE_CHARS[n % base])
        n //= base
    if neg:
        chars.append("-")
    return "".join(reversed(chars))

def module_base_converter() -> None:
    print_header("Number Base Converter")
    section("Convert between any bases (2–36)")
    print(color("  Common: 2=Binary  8=Octal  10=Decimal  16=Hex", C.DIM))
    print()
    in_base_r  = input(color("  [»] Input base  [default 10]: ", C.CYAN)).strip()
    out_base_r = input(color("  [»] Output base [default 16]: ", C.CYAN)).strip()
    try:
        in_base  = int(in_base_r)  if in_base_r  else 10
        out_base = int(out_base_r) if out_base_r else 16
        assert 2 <= in_base <= 36 and 2 <= out_base <= 36
    except (ValueError, AssertionError):
        err("Bases must be integers between 2 and 36."); return

    print(color("  [*] Enter numbers (one per line, blank to finish):", C.DIM))
    numbers: list = []
    while True:
        n_r = input(color("  │  ", C.DIM)).strip()
        if not n_r:
            break
        numbers.append(n_r)
    if not numbers:
        return

    section(f"Base {in_base} → Base {out_base}")
    rows_ = []
    all_conversions = []
    for n_r in numbers:
        try:
            dec = _to_decimal(n_r, in_base)
            out_val = _from_decimal(dec, out_base)
            # always show all common bases
            b2  = format(dec, "b")
            b8  = format(dec, "o")
            b10 = str(dec)
            b16 = format(dec, "X")
            rows_.append([n_r, out_val, b10, b16, b2, b8])
            all_conversions.append(
                f"{n_r} (base {in_base}) → {out_val} (base {out_base}) | dec={b10} hex={b16} bin={b2} oct={b8}"
            )
        except (ValueError, IndexError) as e:
            rows_.append([n_r, f"ERROR: {e}", "", "", "", ""])
    table(["Input", f"Base {out_base}", "Dec", "Hex", "Bin", "Oct"],
          rows_, [C.CYAN, C.GREEN+C.BOLD, C.WHITE, C.YELLOW, C.MAGENTA, C.DIM])

    # Bit analysis for single number
    if len(numbers) == 1:
        try:
            dec_ = _to_decimal(numbers[0], in_base)
            section("Bit Analysis")
            bits = dec_.bit_length()
            print(f"    {color('Decimal   :', C.CYAN)} {color(str(dec_), C.WHITE)}")
            print(f"    {color('Bit length:', C.CYAN)} {color(str(bits), C.WHITE)}")
            print(f"    {color('Bytes     :', C.CYAN)} {color(str(math.ceil(bits/8)), C.WHITE)}")
            if 0 <= dec_ < 128:
                print(f"    {color('ASCII char:', C.CYAN)} {color(repr(chr(dec_)), C.WHITE)}")
            if 0 <= dec_ <= 0xFFFF:
                print(f"    {color('Unicode   :', C.CYAN)} {color(repr(chr(dec_)), C.WHITE)}")
        except Exception:
            pass

    log_result("Base Convert", f"base {in_base}", f"base {out_base}")
    result = "\n".join(all_conversions)
    print(); offer_save(result, "oalchemy_bases.txt"); offer_clipboard(result)

