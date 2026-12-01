from __future__ import annotations

import itertools
import re
import string
from typing import Dict

from .ui import C, color, err, print_header, section
from .config import log_result
from .prompts import offer_save

# ═══════════════════════════════════════════════════════════════
# MODULE 13 — WORDLIST GENERATOR
# ═══════════════════════════════════════════════════════════════

_LEET: Dict[str, str] = {
    "a":"4","e":"3","i":"1","o":"0","s":"5","t":"7","g":"9","l":"1","b":"8","z":"2"
}

def module_wordlist() -> None:
    print_header("Wordlist Generator")
    section("Mode")
    MODES_: Dict[str, str] = {
        "1": "Permutations of words/chars",
        "2": "Combinations (nCr)",
        "3": "Cartesian product (char sets)",
        "4": "Leet-speak mutations",
        "5": "Case mutations",
        "6": "Common suffixes / prefixes",
        "7": "Mask-based generation (e.g. ?u?l?d)",
    }
    for k, v in MODES_.items():
        print(f"  {color('['+k+']', C.GREEN)}  {color(v, C.WHITE)}")
    print()
    ch = input(color("  [»] Choose: ", C.CYAN)).strip()
    if ch not in MODES_:
        err("Invalid choice."); return
    max_r = input(color("  [»] Max output entries [default 1000]: ", C.CYAN)).strip()
    max_n = int(max_r) if max_r.isdigit() else 1000
    max_n = max(1, min(max_n, 100_000))
    result_lines: list = []

    if ch == "1":
        words_r = input(color("  [»] Words/chars (space-separated): ", C.CYAN)).strip().split()
        r_r = input(color("  [»] Length r (blank = all): ", C.CYAN)).strip()
        r = int(r_r) if r_r.isdigit() else None
        gen = itertools.permutations(words_r, r) if r else itertools.permutations(words_r)
        result_lines = ["".join(p) for _, p in zip(range(max_n), gen)]
    elif ch == "2":
        words_r = input(color("  [»] Words (space-separated): ", C.CYAN)).strip().split()
        r_r = input(color("  [»] Choose r: ", C.CYAN)).strip()
        try:
            r = int(r_r)
        except ValueError:
            err("r must be integer."); return
        gen = itertools.combinations(words_r, r)
        result_lines = [" ".join(c) for _, c in zip(range(max_n), gen)]
    elif ch == "3":
        sets_r = input(color("  [»] Character sets (comma-separated, e.g. abc,012,!@#): ", C.CYAN)).strip()
        sets = [list(s) for s in sets_r.split(",") if s]
        if not sets:
            err("No sets provided."); return
        gen = itertools.product(*sets)
        result_lines = ["".join(p) for _, p in zip(range(max_n), gen)]
    elif ch == "4":
        word = input(color("  [»] Base word: ", C.CYAN)).strip()
        # generate all leet combinations
        def leet_combos(w: str, limit: int):
            chars = [
                {c, _LEET.get(c.lower(), c.lower()), c.upper()}
                for c in w
            ]
            return itertools.islice(itertools.product(*chars), limit)
        result_lines = ["".join(combo) for combo in leet_combos(word, max_n)]
    elif ch == "5":
        word = input(color("  [»] Base word: ", C.CYAN)).strip()
        combos: set = set()
        for mask in range(2 ** len(word)):
            s = "".join(
                c.upper() if (mask >> i) & 1 else c.lower()
                for i, c in enumerate(word)
            )
            combos.add(s)
            if len(combos) >= max_n:
                break
        result_lines = sorted(combos)[:max_n]
    elif ch == "6":
        word = input(color("  [»] Base word: ", C.CYAN)).strip()
        prefixes = ["", "1", "2", "!", "@", "123", "_"]
        suffixes = ["", "1", "2", "!", "123", "2024", "2025", "#", "@", "!!", "_"]
        result_lines = [
            f"{pre}{word}{suf}"
            for pre in prefixes for suf in suffixes
        ][:max_n]
    elif ch == "7":
        mask = input(color("  [»] Mask (?u=upper ?l=lower ?d=digit ?s=symbol ?a=all): ", C.CYAN)).strip()
        _CHARSETS: Dict[str, str] = {
            "u": string.ascii_uppercase,
            "l": string.ascii_lowercase,
            "d": string.digits,
            "s": "!@#$%^&*()_+-=[]{}|;:,.<>?",
            "a": string.ascii_letters + string.digits + "!@#$",
        }
        tokens = re.findall(r"\?([uldsa])|(.)", mask)
        char_sets_m = []
        for code, lit in tokens:
            if code:
                char_sets_m.append(list(_CHARSETS.get(code, "?")))
            elif lit:
                char_sets_m.append([lit])
        if not char_sets_m:
            err("Empty mask."); return
        gen = itertools.product(*char_sets_m)
        result_lines = ["".join(p) for _, p in zip(range(max_n), gen)]

    section(f"Generated ({len(result_lines)} entries)")
    for line in result_lines[:30]:
        print(f"  {color(line, C.WHITE)}")
    if len(result_lines) > 30:
        print(color(f"  … +{len(result_lines)-30} more (save to file)", C.DIM))

    log_result("Wordlist/" + MODES_.get(ch, ""), "", f"{len(result_lines)} entries")
    result_text = "\n".join(result_lines)
    print(); offer_save(result_text, "wordlist.txt")

