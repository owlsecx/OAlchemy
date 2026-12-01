from __future__ import annotations

import re

from .ui import C, color, err, info, ok, print_header, section, table, warn
from .config import log_result
from .prompts import choose_input, display_result, offer_clipboard, offer_save

# ═══════════════════════════════════════════════════════════════
# MODULE 10 — REGEX PLAYGROUND
# ═══════════════════════════════════════════════════════════════

def module_regex() -> None:
    print_header("Regex Playground — Live Pattern Testing")
    section("Flags")
    print(color("  [I]gnorecase  [M]ultiline  [S]dotall  [X]verbose", C.DIM))
    flags_r = input(color("  [»] Flags (e.g. IM): ", C.CYAN)).strip().upper()
    flag_val = 0
    if "I" in flags_r: flag_val |= re.IGNORECASE
    if "M" in flags_r: flag_val |= re.MULTILINE
    if "S" in flags_r: flag_val |= re.DOTALL
    if "X" in flags_r: flag_val |= re.VERBOSE
    pattern_r = input(color("  [»] Pattern: ", C.CYAN)).strip()
    if not pattern_r:
        err("Pattern is required."); return
    try:
        pat = re.compile(pattern_r, flag_val)
    except re.error as e:
        err(f"Invalid regex: {e}"); return

    section("Mode")
    print(color("  [1]", C.GREEN) + color("  Find all matches", C.WHITE))
    print(color("  [2]", C.GREEN) + color("  Test match / search", C.WHITE))
    print(color("  [3]", C.GREEN) + color("  Find & Replace", C.WHITE))
    print(color("  [4]", C.GREEN) + color("  Split text", C.WHITE))
    print(color("  [5]", C.GREEN) + color("  Extract groups", C.WHITE))
    print()
    mode = input(color("  [»] Mode [1]: ", C.CYAN)).strip() or "1"

    text, raw = choose_input()
    if text is None:
        return

    if mode == "1":
        matches = list(pat.finditer(text))
        section(f"Matches ({len(matches)})")
        if not matches:
            warn("No matches found.")
        else:
            rows_ = []
            for m in matches[:100]:
                gs = list(m.groups()) if m.groups() else [m.group(0)]
                rows_.append([
                    str(m.start()), str(m.end()),
                    repr(m.group(0))[:40],
                    str(gs)[:40] if m.groups() else ""
                ])
            table(["Start", "End", "Match", "Groups"], rows_, [C.DIM, C.DIM, C.GREEN, C.CYAN])
            if len(matches) > 100:
                print(color(f"  … +{len(matches)-100} more", C.DIM))
        result = "\n".join(m.group(0) for m in matches)
        log_result("Regex Find", pattern_r, f"{len(matches)} matches")
        print(); offer_save(result, "oalchemy_regex.txt"); offer_clipboard(result)

    elif mode == "2":
        m = pat.search(text)
        if m:
            ok(f"Match found at [{m.start()}:{m.end()}]")
            print(f"    {color('Match   :', C.CYAN)} {color(repr(m.group(0)), C.GREEN+C.BOLD)}")
            if m.groups():
                section("Groups")
                for i, g in enumerate(m.groups(), 1):
                    print(f"    {color(f'Group {i}:', C.CYAN)} {color(repr(g), C.WHITE)}")
            if m.groupdict():
                section("Named Groups")
                for k_, v_ in m.groupdict().items():
                    print(f"    {color(f'{k_}:', C.CYAN)} {color(repr(v_), C.WHITE)}")
        else:
            warn("No match found.")
        log_result("Regex Test", pattern_r, "match" if m else "no match")

    elif mode == "3":
        repl = input(color("  [»] Replacement (supports \\1 groups): ", C.CYAN))
        count_r = input(color("  [»] Max replacements [0=all]: ", C.CYAN)).strip()
        count_n = int(count_r) if count_r.isdigit() else 0
        result, n_subs = pat.subn(repl, text, count=count_n or 0)
        info(f"{n_subs} substitution(s) made.")
        display_result("Regex Replace", result)
        log_result("Regex Replace", pattern_r, f"{n_subs} subs")
        print(); offer_save(result, "oalchemy_replaced.txt"); offer_clipboard(result)

    elif mode == "4":
        parts = pat.split(text)
        section(f"Split Result ({len(parts)} parts)")
        for i, part in enumerate(parts, 1):
            print(f"  {color(str(i)+':', C.DIM)} {color(repr(part)[:80], C.WHITE)}")
        result = "\n".join(parts)
        log_result("Regex Split", pattern_r, f"{len(parts)} parts")
        print(); offer_save(result, "oalchemy_split.txt"); offer_clipboard(result)

    elif mode == "5":
        groups_all = [m.groups() for m in pat.finditer(text) if m.groups()]
        section(f"Group Extractions ({len(groups_all)} matches)")
        if not groups_all:
            warn("No groups captured.")
        else:
            buf_rows = []
            for i, gs in enumerate(groups_all[:50], 1):
                for j, g in enumerate(gs, 1):
                    buf_rows.append([str(i), str(j), repr(g)[:60]])
            table(["Match", "Group", "Value"], buf_rows, [C.DIM, C.DIM, C.WHITE])
        result = "\n".join(str(g) for gs in groups_all for g in gs)
        print(); offer_save(result, "oalchemy_groups.txt"); offer_clipboard(result)

