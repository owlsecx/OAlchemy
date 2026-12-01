from __future__ import annotations

import difflib
import itertools

from .ui import C, color, ok, print_header, section, table, terminal_width
from .config import log_result
from .prompts import choose_input, offer_save

# ═══════════════════════════════════════════════════════════════
# MODULE 11 — TEXT DIFF & COMPARE
# ═══════════════════════════════════════════════════════════════

def module_diff() -> None:
    print_header("Text Diff & Compare")
    section("First text (A)")
    text_a, _ = choose_input()
    if text_a is None:
        return
    section("Second text (B)")
    text_b, _ = choose_input()
    if text_b is None:
        return

    section("Diff Mode")
    print(color("  [1]", C.GREEN) + color("  Unified diff (± lines)", C.WHITE))
    print(color("  [2]", C.GREEN) + color("  Side-by-side diff", C.WHITE))
    print(color("  [3]", C.GREEN) + color("  Character-level diff", C.WHITE))
    print(color("  [4]", C.GREEN) + color("  Stats only", C.WHITE))
    print()
    mode = input(color("  [»] Mode [1]: ", C.CYAN)).strip() or "1"

    lines_a = text_a.splitlines(keepends=True)
    lines_b = text_b.splitlines(keepends=True)

    if mode == "1":
        context_r = input(color("  [»] Context lines [default 3]: ", C.CYAN)).strip()
        ctx = int(context_r) if context_r.isdigit() else 3
        diff = list(difflib.unified_diff(
            lines_a, lines_b, fromfile="A", tofile="B", n=ctx
        ))
        section(f"Unified Diff ({len(diff)} lines)")
        if not diff:
            ok("Files are identical.")
        else:
            for line in diff[:300]:
                line_s = line.rstrip("\n")
                if line_s.startswith("+"):
                    print(color("  " + line_s, C.GREEN))
                elif line_s.startswith("-"):
                    print(color("  " + line_s, C.RED))
                elif line_s.startswith("@"):
                    print(color("  " + line_s, C.CYAN))
                else:
                    print(color("  " + line_s, C.DIM))
            if len(diff) > 300:
                print(color(f"  … +{len(diff)-300} more lines", C.DIM))
        result = "".join(diff)
        log_result("Diff", f"A={len(lines_a)}L", f"B={len(lines_b)}L diff={len(diff)}L")
        print(); offer_save(result, "oalchemy_diff.patch")

    elif mode == "2":
        w = max(min(terminal_width() // 2 - 4, 60), 30)
        matcher = difflib.SequenceMatcher(None, lines_a, lines_b)
        section("Side-by-Side")
        print(f"  {color('A', C.CYAN+C.BOLD):<{w+10}} {color('B', C.CYAN+C.BOLD)}")
        print(color("  " + "─" * (w * 2 + 6), C.DIM))
        for op, i1, i2, j1, j2 in matcher.get_opcodes():
            la = lines_a[i1:i2]; lb = lines_b[j1:j2]
            for a_, b_ in itertools.zip_longest(la, lb, fillvalue=""):
                a_s = a_.rstrip("\n")[:w]; b_s = b_.rstrip("\n")[:w]
                if op == "equal":
                    print(f"  {color(a_s, C.DIM):<{w+6}} {color(b_s, C.DIM)}")
                elif op == "insert":
                    print(f"  {'':<{w+6}} {color(b_s, C.GREEN)}")
                elif op == "delete":
                    print(f"  {color(a_s, C.RED):<{w+6}}")
                else:
                    print(f"  {color(a_s, C.YELLOW):<{w+6}} {color(b_s, C.GREEN)}")
        log_result("Side-by-side diff", "", "")

    elif mode == "3":
        sm = difflib.SequenceMatcher(None, text_a, text_b)
        result_parts: list = []
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op == "equal":
                result_parts.append(color(text_a[i1:i2], C.WHITE))
            elif op == "replace":
                result_parts.append(color(text_a[i1:i2], C.RED))
                result_parts.append(color(text_b[j1:j2], C.GREEN))
            elif op == "delete":
                result_parts.append(color(text_a[i1:i2], C.RED))
            elif op == "insert":
                result_parts.append(color(text_b[j1:j2], C.GREEN))
        section("Character Diff")
        print(color("  Legend: ", C.DIM) + color("removed ", C.RED) + color("added", C.GREEN))
        print()
        display = "".join(result_parts)
        for line in display.split("\n"):
            print("  " + line)
        ratio = sm.ratio()
        print(f"\n    {color('Similarity:', C.CYAN)} {color(f'{ratio:.1%}', C.WHITE)}")
        log_result("Char diff", "", f"similarity={ratio:.1%}")

    elif mode == "4":
        matcher = difflib.SequenceMatcher(None, lines_a, lines_b)
        adds = dels = mods = 0
        for op, i1, i2, j1, j2 in matcher.get_opcodes():
            if op == "insert": adds += j2 - j1
            elif op == "delete": dels += i2 - i1
            elif op == "replace": mods += max(i2-i1, j2-j1)
        section("Statistics")
        table(
            ["Metric", "Value"],
            [["Lines in A",   f"{len(lines_a):,}"],
             ["Lines in B",   f"{len(lines_b):,}"],
             ["Added (+)",    f"{adds:,}"],
             ["Deleted (-)",  f"{dels:,}"],
             ["Modified (~)", f"{mods:,}"],
             ["Similarity",   f"{matcher.ratio():.1%}"]],
            [C.CYAN, C.WHITE]
        )
        log_result("Diff Stats", "", f"+{adds} -{dels} ~{mods}")

