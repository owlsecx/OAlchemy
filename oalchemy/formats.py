from __future__ import annotations

import csv
import io
import json
import re
from typing import Any, Dict, List

from .ui import C, color, err, print_header, section, warn
from .config import log_result
from .prompts import choose_input, display_result, offer_clipboard, offer_save

# ── Optional stdlib (Python 3.11+) ──────────────────────────
try:
    import tomllib  # Python 3.11+
    _TOML_READ = True
except ImportError:
    _TOML_READ = False

try:
    import tomli as tomllib  # pip install tomli  (3.8-3.10)
    _TOML_READ = True
except ImportError:
    pass

try:
    import xml.etree.ElementTree as ET
    _XML_AVAILABLE = True
except ImportError:
    _XML_AVAILABLE = False

# ═══════════════════════════════════════════════════════════════
# MODULE 12 — DATA FORMAT CONVERTER
# ═══════════════════════════════════════════════════════════════

def _parse_csv_to_list(text: str) -> List[Dict[str, str]]:
    reader = csv.DictReader(io.StringIO(text))
    return list(reader)

def _list_to_csv(data: List[Dict]) -> str:
    if not data:
        return ""
    buf = io.StringIO()
    headers_ = list(data[0].keys())
    writer = csv.DictWriter(buf, fieldnames=headers_, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(data)
    return buf.getvalue()

def _json_to_xml(obj: Any, root_tag: str = "root", indent: int = 0) -> str:
    pad = "  " * indent
    if isinstance(obj, dict):
        lines = [f"{pad}<{root_tag}>"]
        for k, v in obj.items():
            tag = re.sub(r"[^\w]", "_", str(k))
            lines.append(_json_to_xml(v, tag, indent + 1))
        lines.append(f"{pad}</{root_tag}>")
        return "\n".join(lines)
    elif isinstance(obj, list):
        lines = [f"{pad}<{root_tag}>"]
        for item in obj:
            lines.append(_json_to_xml(item, "item", indent + 1))
        lines.append(f"{pad}</{root_tag}>")
        return "\n".join(lines)
    else:
        val = str(obj).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;")
        return f"{pad}<{root_tag}>{val}</{root_tag}>"

def _xml_to_dict(element) -> Any:
    if len(element) == 0:
        return element.text or ""
    result: Dict[str, Any] = {}
    for child in element:
        tag = child.tag
        val = _xml_to_dict(child)
        if tag in result:
            existing = result[tag]
            if not isinstance(existing, list):
                result[tag] = [existing]
            result[tag].append(val)
        else:
            result[tag] = val
    return result

def _dict_to_toml(obj: Any, indent: int = 0, prefix: str = "") -> str:
    """Minimal TOML serialiser (flat/one-level tables only)."""
    lines: list = []
    tables: list = []
    for k, v in obj.items():
        if isinstance(v, dict):
            tables.append((k, v))
        elif isinstance(v, list):
            for item in v:
                if isinstance(item, dict):
                    lines.append(f"\n[[{k}]]")
                    for ik, iv in item.items():
                        lines.append(f"{ik} = {_toml_val(iv)}")
                else:
                    lines.append(f"{k} = {_toml_val(v)}")
                    break
        else:
            lines.append(f"{k} = {_toml_val(v)}")
    for tk, tv in tables:
        lines.append(f"\n[{tk}]")
        for sk, sv in tv.items():
            if not isinstance(sv, (dict, list)):
                lines.append(f"{sk} = {_toml_val(sv)}")
    return "\n".join(lines)

def _toml_val(v: Any) -> str:
    if isinstance(v, bool): return "true" if v else "false"
    if isinstance(v, int): return str(v)
    if isinstance(v, float): return str(v)
    if isinstance(v, str): return json.dumps(v)
    if isinstance(v, list): return "[" + ", ".join(_toml_val(i) for i in v) + "]"
    return json.dumps(str(v))

def module_format_converter() -> None:
    print_header("Data Format Converter")
    FORMATS: Dict[str, str] = {
        "1":  "JSON → CSV",
        "2":  "CSV → JSON",
        "3":  "JSON → XML",
        "4":  "XML → JSON",
        "5":  "JSON → TOML",
        "6":  "JSON → YAML (basic)",
        "7":  "YAML → JSON (basic)",
        "8":  "CSV → XML",
        "9":  "Minify JSON",
        "A":  "Pretty JSON",
    }
    section("Conversion")
    for k, v in FORMATS.items():
        print(f"  {color('['+k+']', C.GREEN)}  {color(v, C.WHITE)}")
    print()
    ch = input(color("  [»] Choose: ", C.CYAN)).strip().upper()
    if ch not in FORMATS:
        err("Invalid choice."); return
    op_name = FORMATS[ch]
    text, raw = choose_input()
    if text is None:
        return
    result = ""
    try:
        if ch == "1":
            data_ = json.loads(text)
            arr   = data_ if isinstance(data_, list) else [data_]
            result = _list_to_csv(arr)
        elif ch == "2":
            rows_ = _parse_csv_to_list(text)
            result = json.dumps(rows_, indent=2, ensure_ascii=False)
        elif ch == "3":
            data_ = json.loads(text)
            result = '<?xml version="1.0" encoding="UTF-8"?>\n' + _json_to_xml(data_)
        elif ch == "4":
            if not _XML_AVAILABLE:
                err("xml module unavailable."); return
            root = ET.fromstring(text)
            data_ = _xml_to_dict(root)
            result = json.dumps(data_, indent=2, ensure_ascii=False)
        elif ch == "5":
            data_ = json.loads(text)
            if not isinstance(data_, dict):
                err("TOML root must be an object/dict."); return
            result = _dict_to_toml(data_)
        elif ch == "6":
            # Basic JSON→YAML (stdlib, no pyyaml)
            data_ = json.loads(text)
            def to_yaml(obj: Any, indent: int = 0) -> str:
                pad = "  " * indent
                if isinstance(obj, dict):
                    lines = []
                    for k, v in obj.items():
                        if isinstance(v, (dict, list)):
                            lines.append(f"{pad}{k}:")
                            lines.append(to_yaml(v, indent+1))
                        else:
                            lines.append(f"{pad}{k}: {_yaml_scalar(v)}")
                    return "\n".join(lines)
                elif isinstance(obj, list):
                    lines = []
                    for item in obj:
                        if isinstance(item, (dict, list)):
                            first = to_yaml(item, indent+1)
                            first_line = first.split("\n", 1)
                            lines.append(f"{pad}- {first_line[0].lstrip()}")
                            if len(first_line) > 1:
                                lines.append(first_line[1])
                        else:
                            lines.append(f"{pad}- {_yaml_scalar(item)}")
                    return "\n".join(lines)
                else:
                    return f"{pad}{_yaml_scalar(obj)}"
            result = to_yaml(data_)
        elif ch == "7":
            # Very basic YAML→JSON (single-pass line parser, handles simple cases)
            def _basic_yaml_parse(text_: str) -> Any:
                lines_ = text_.splitlines()
                stack: list = [{}]
                indent_stack: list = [0]
                key_stack: list = [None]
                for raw_line in lines_:
                    if not raw_line.strip() or raw_line.strip().startswith("#"):
                        continue
                    stripped = raw_line.lstrip()
                    indent_ = len(raw_line) - len(stripped)
                    is_list = stripped.startswith("- ")
                    if is_list:
                        stripped = stripped[2:]
                    kv_match = re.match(r'^([^:]+):\s*(.*)$', stripped)
                    if kv_match:
                        k_ = kv_match.group(1).strip()
                        v_ = kv_match.group(2).strip()
                        val: Any = v_ if v_ else {}
                        if val in ("true", "True"): val = True
                        elif val in ("false", "False"): val = False
                        elif val in ("null", "~", "None", ""): val = None
                        else:
                            try: val = int(val)
                            except ValueError:
                                try: val = float(val)
                                except ValueError: pass
                        if isinstance(stack[-1], dict):
                            stack[-1][k_] = val
                        elif isinstance(stack[-1], list):
                            stack[-1].append({k_: val})
                return stack[0]
            try:
                data_ = _basic_yaml_parse(text)
                result = json.dumps(data_, indent=2, ensure_ascii=False)
                warn("Basic YAML parser — may not handle complex YAML. Install PyYAML for full support.")
            except Exception as e:
                err(f"YAML parse failed: {e}"); return
        elif ch == "8":
            rows_ = _parse_csv_to_list(text)
            xml_rows = "\n".join(_json_to_xml(r, "row", 1) for r in rows_)
            result = f'<?xml version="1.0" encoding="UTF-8"?>\n<records>\n{xml_rows}\n</records>'
        elif ch == "9":
            data_ = json.loads(text)
            result = json.dumps(data_, separators=(",", ":"), ensure_ascii=False)
        elif ch == "A":
            data_ = json.loads(text)
            result = json.dumps(data_, indent=2, ensure_ascii=False)
    except Exception as e:
        err(f"Conversion failed: {e}"); return

    display_result(op_name, result)
    log_result("Format/" + op_name, text[:80], result[:80])
    print(); offer_save(result, "oalchemy_converted.txt"); offer_clipboard(result)

def _yaml_scalar(v: Any) -> str:
    if v is None: return "null"
    if isinstance(v, bool): return "true" if v else "false"
    if isinstance(v, (int, float)): return str(v)
    s = str(v)
    if any(c in s for c in ':#{}[]|>&*!,') or s.lower() in ("true","false","null","yes","no"):
        return f'"{s}"'
    return s

