from __future__ import annotations

import csv
import io
import itertools
import json
import re
from typing import Any, Dict, List

from .ui import C, color, err, info, ok, print_header, section
from .config import log_result
from .prompts import choose_input, display_result, offer_clipboard, offer_save

# ═══════════════════════════════════════════════════════════════
# MODULE 6 — JSON TOOLS
# ═══════════════════════════════════════════════════════════════

def _flatten_json(obj: Any, prefix: str = "", sep: str = ".") -> Dict[str, Any]:
    result: Dict[str, Any] = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            key = f"{prefix}{sep}{k}" if prefix else str(k)
            result.update(_flatten_json(v, key, sep))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            result.update(_flatten_json(v, f"{prefix}[{i}]", sep))
    else:
        result[prefix] = obj
    return result

def _json_diff(a: Any, b: Any, path: str = "") -> List[str]:
    diffs = []
    if type(a) is not type(b):
        diffs.append(f"Type mismatch at {path!r}: {type(a).__name__} → {type(b).__name__}")
    elif isinstance(a, dict):
        for k in set(a) | set(b):
            p = f"{path}.{k}" if path else k
            if k not in a:
                diffs.append(f"Added   {p!r}: {b[k]!r}")
            elif k not in b:
                diffs.append(f"Removed {p!r}: {a[k]!r}")
            else:
                diffs.extend(_json_diff(a[k], b[k], p))
    elif isinstance(a, list):
        for i, (x, y) in enumerate(itertools.zip_longest(a, b)):
            p = f"{path}[{i}]"
            if x is None:
                diffs.append(f"Added   {p}")
            elif y is None:
                diffs.append(f"Removed {p}")
            else:
                diffs.extend(_json_diff(x, y, p))
    elif a != b:
        diffs.append(f"Changed {path!r}: {a!r} → {b!r}")
    return diffs

def module_json() -> None:
    print_header("JSON Tools")
    section("Mode")
    MODES: Dict[str, str] = {
        "1": "Pretty print",
        "2": "Minify",
        "3": "Validate",
        "4": "Extract keys (deep)",
        "5": "Flatten to dot-notation",
        "6": "JSON → CSV",
        "7": "JSON Diff (2 inputs)",
        "8": "JSON Merge (2 inputs)",
        "9": "Sort keys",
        "A": "JSONPath-style query",
    }
    for k, v in MODES.items():
        print(f"  {color('['+k+']', C.GREEN)}  {color(v, C.WHITE)}")
    print()
    ch = input(color("  [»] Choose: ", C.CYAN)).strip().upper()
    if ch not in MODES:
        err("Invalid choice."); return

    text, raw = choose_input()
    if text is None:
        return

    parsed_a: Any = None
    if ch != "3":
        try:
            parsed_a = json.loads(text)
        except json.JSONDecodeError as e:
            err(f"Invalid JSON: {e}"); return

    result = ""; op_name = MODES.get(ch, "")

    if ch == "1":
        result = json.dumps(parsed_a, indent=2, ensure_ascii=False)
        display_result(op_name, result)
    elif ch == "2":
        result = json.dumps(parsed_a, separators=(",", ":"), ensure_ascii=False)
        display_result(op_name, result)
    elif ch == "3":
        try:
            json.loads(text)
            ok("Valid JSON")
            info(f"Size: {len(text):,} chars")
        except json.JSONDecodeError as e:
            err(f"Invalid: {e}")
        result = "validated"
    elif ch == "4":
        def extract_keys(obj: Any, prefix: str = "") -> List[str]:
            keys = []
            if isinstance(obj, dict):
                for k, v in obj.items():
                    fk = f"{prefix}.{k}" if prefix else str(k)
                    keys.append(fk)
                    keys.extend(extract_keys(v, fk))
            elif isinstance(obj, list):
                for i, v in enumerate(obj[:10]):
                    keys.extend(extract_keys(v, f"{prefix}[{i}]"))
            return keys
        keys_ = extract_keys(parsed_a)
        result = "\n".join(keys_)
        section(f"Keys ({len(keys_)})")
        for k_ in keys_:
            print(f"    {color('»', C.DIM)} {color(k_, C.CYAN)}")
    elif ch == "5":
        flat = _flatten_json(parsed_a)
        result = json.dumps(flat, indent=2, ensure_ascii=False)
        section(f"Flattened ({len(flat)} leaves)")
        for k_, v_ in list(flat.items())[:40]:
            print(f"    {color(k_, C.CYAN)} = {color(repr(v_), C.WHITE)}")
        if len(flat) > 40:
            print(color(f"    … +{len(flat)-40} more", C.DIM))
    elif ch == "6":
        arr = parsed_a if isinstance(parsed_a, list) else [parsed_a]
        if not arr or not isinstance(arr[0], dict):
            err("Need an array of objects."); return
        headers_ = list(arr[0].keys())
        buf = io.StringIO()
        writer = csv.DictWriter(buf, fieldnames=headers_, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(arr)
        result = buf.getvalue()
        display_result(op_name, result)
    elif ch == "7":
        print(color("  [*] Now provide second JSON for comparison:", C.YELLOW))
        text2, _ = choose_input()
        if text2 is None:
            return
        try:
            parsed_b = json.loads(text2)
        except json.JSONDecodeError as e:
            err(f"Invalid second JSON: {e}"); return
        diffs = _json_diff(parsed_a, parsed_b)
        section(f"Diff ({len(diffs)} change(s))")
        if not diffs:
            ok("Identical")
        else:
            for d in diffs:
                clr = C.GREEN if d.startswith("Added") else C.RED if d.startswith("Removed") else C.YELLOW
                print(f"    {color(d, clr)}")
        result = "\n".join(diffs) if diffs else "# Identical"
    elif ch == "8":
        print(color("  [*] Now provide second JSON to merge:", C.YELLOW))
        text2, _ = choose_input()
        if text2 is None:
            return
        try:
            parsed_b = json.loads(text2)
        except json.JSONDecodeError as e:
            err(f"Invalid second JSON: {e}"); return
        if isinstance(parsed_a, dict) and isinstance(parsed_b, dict):
            merged = {**parsed_a, **parsed_b}
        elif isinstance(parsed_a, list) and isinstance(parsed_b, list):
            merged = parsed_a + parsed_b
        else:
            err("Both inputs must be same type (object or array)."); return
        result = json.dumps(merged, indent=2, ensure_ascii=False)
        display_result(op_name, result)
    elif ch == "9":
        result = json.dumps(parsed_a, indent=2, ensure_ascii=False, sort_keys=True)
        display_result(op_name, result)
    elif ch == "A":
        query = input(color("  [»] Key path (e.g. users[0].name): ", C.CYAN)).strip()
        parts = re.split(r"[\.\[\]]+", query)
        obj = parsed_a
        try:
            for part in parts:
                if not part:
                    continue
                if isinstance(obj, dict):
                    obj = obj[part]
                elif isinstance(obj, list):
                    obj = obj[int(part)]
                else:
                    raise KeyError(part)
            result = json.dumps(obj, indent=2, ensure_ascii=False)
            display_result(f"Query: {query}", result)
        except (KeyError, IndexError, TypeError, ValueError) as e:
            err(f"Query failed: {e}"); return

    log_result(op_name, text[:80], result[:80])
    if result and ch not in ("3",):
        print(); offer_save(result, "oalchemy_json.json"); offer_clipboard(result)

