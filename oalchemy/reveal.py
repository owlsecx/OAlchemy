from __future__ import annotations

import base64 as _b64
import json
import re
import urllib.parse
from typing import Any, Dict, Optional

from .ui import C, color, hint, info, print_header, section
from .config import log_result
from .util import entropy_bar, shannon_entropy
from .prompts import choose_input, display_result, offer_clipboard, offer_save
from .encode import _MORSE_REV
from .network import _cidr_info, _is_private_ip

# ═══════════════════════════════════════════════════════════════
# REVEAL — identify unknown data and unwrap one layer
# ═══════════════════════════════════════════════════════════════

def _printable_ratio(data: bytes) -> float:
    if not data:
        return 0.0
    good = sum(1 for b in data if b in (9, 10, 13) or 32 <= b < 127)
    return good / len(data)

def _b64_pad(s: str) -> str:
    return s + "=" * (-len(s) % 4)

def _try_json(text: str) -> Optional[Any]:
    body = text.strip()
    if not body or body[0] not in "{[":
        return None
    try:
        return json.loads(body)
    except Exception:
        return None

def _try_jwt(text: str) -> Optional[str]:
    parts = text.strip().split(".")
    if len(parts) != 3 or not all(re.fullmatch(r"[A-Za-z0-9_-]{4,}", p) for p in parts):
        return None
    try:
        header = json.loads(_b64.urlsafe_b64decode(_b64_pad(parts[0])))
        payload = json.loads(_b64.urlsafe_b64decode(_b64_pad(parts[1])))
    except Exception:
        return None
    if not isinstance(header, dict) or "alg" not in header:
        return None
    return json.dumps({"header": header, "payload": payload}, indent=2, ensure_ascii=False)

def _try_hex(text: str) -> Optional[bytes]:
    body = re.sub(r"[\s:]", "", text.strip())
    if body.lower().startswith("0x"):
        body = body[2:]
    if len(body) < 4 or len(body) % 2 or not re.fullmatch(r"[0-9a-fA-F]+", body):
        return None
    if re.fullmatch(r"[A-Fa-f]+", body) and len(body) < 8:
        return None
    try:
        raw = bytes.fromhex(body)
    except ValueError:
        return None
    if _printable_ratio(raw) >= 0.85 or len(raw) >= 8:
        return raw
    return None

def _try_b64(text: str) -> Optional[bytes]:
    body = re.sub(r"\s+", "", text.strip())
    if len(body) < 8 or not re.fullmatch(r"[A-Za-z0-9+/]+={0,2}", body):
        return None
    try:
        raw = _b64.b64decode(_b64_pad(body), validate=True)
    except Exception:
        return None
    if raw and _printable_ratio(raw) >= 0.85:
        return raw
    return None

def _try_b32(text: str) -> Optional[bytes]:
    body = re.sub(r"\s+", "", text.strip()).upper()
    if len(body) < 8 or not re.fullmatch(r"[A-Z2-7]+={0,6}", body):
        return None
    try:
        raw = _b64.b32decode(_b64_pad(body))
    except Exception:
        return None
    if raw and _printable_ratio(raw) >= 0.85:
        return raw
    return None

def _try_morse_text(text: str) -> Optional[str]:
    body = text.strip()
    if not body or not re.fullmatch(r"[.\-\s/]+", body) or not re.search(r"[.\-]", body):
        return None
    groups = [g for g in re.split(r"\s*/\s*", body) if g.strip()]
    words = []
    for group in groups:
        tokens = group.split()
        if not tokens:
            return None
        chars = []
        for token in tokens:
            letter = _MORSE_REV.get(token)
            if letter is None:
                return None
            chars.append(letter)
        words.append("".join(chars))
    return " ".join(words)

def _try_binary(text: str) -> Optional[bytes]:
    bits = text.strip().split()
    if not bits or not all(re.fullmatch(r"[01]{8}", bit) for bit in bits):
        return None
    return bytes(int(bit, 2) for bit in bits)

def reveal_data(text: str) -> Dict[str, Any]:
    """Classify input and unwrap a single encoding layer."""
    body = text.strip()
    ent = shannon_entropy(body.encode("utf-8")) if body else 0.0
    result: Dict[str, Any] = {
        "kind": "Plain text",
        "detail": "No known encoding layer.",
        "unwrap": None,
        "inner": None,
        "entropy": ent,
        "length": len(body),
    }
    if not body:
        result["kind"] = "Empty"
        result["detail"] = "Nothing to identify."
        return result

    parsed = _try_json(body)
    if parsed is not None:
        result["kind"] = "JSON"
        result["detail"] = "Parses as JSON."
        result["unwrap"] = json.dumps(parsed, indent=2, ensure_ascii=False)
        result["inner"] = type(parsed).__name__
        return result

    jwt = _try_jwt(body)
    if jwt is not None:
        result["kind"] = "JWT"
        result["detail"] = "Three Base64url parts, header contains alg."
        result["unwrap"] = jwt
        result["inner"] = "JSON"
        return result

    url = urllib.parse.urlparse(body)
    if url.scheme in ("http", "https", "ftp") and url.netloc:
        result["kind"] = "URL"
        result["detail"] = f"Scheme {url.scheme}, host {url.netloc}."
        result["unwrap"] = body
        result["inner"] = "URL"
        return result

    if re.fullmatch(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", body):
        result["kind"] = "Email"
        result["detail"] = "Single email address."
        return result

    if re.fullmatch(r"(?:\d{1,3}\.){3}\d{1,3}/\d{1,2}", body):
        try:
            info = _cidr_info(body)
            result["kind"] = "CIDR"
            result["detail"] = f"Network {info['Network']}{info['Prefix']}, {info['Hosts']} hosts."
            result["unwrap"] = "\n".join(f"{k}: {v}" for k, v in info.items())
            result["inner"] = "subnet"
            return result
        except Exception:
            pass

    if re.fullmatch(r"(?:\d{1,3}\.){3}\d{1,3}", body) and _is_private_ip(body) or (
        re.fullmatch(r"(?:\d{1,3}\.){3}\d{1,3}", body)
        and all(0 <= int(p) <= 255 for p in body.split("."))
    ):
        private = _is_private_ip(body)
        result["kind"] = "IPv4"
        result["detail"] = "Private or loopback address." if private else "Public address."
        return result

    if re.search(r"\\u[0-9a-fA-F]{4}|\\x[0-9a-fA-F]{2}", body):
        try:
            unescaped = body.encode("utf-8").decode("unicode_escape")
        except Exception:
            unescaped = ""
        if unescaped and unescaped != body:
            result["kind"] = "Unicode escape"
            result["detail"] = "Contains \\\\u or \\\\x escapes."
            result["unwrap"] = unescaped
            result["inner"] = reveal_data(unescaped)["kind"] if len(unescaped) < 20000 else "text"
            return result

    if re.search(r"%[0-9A-Fa-f]{2}", body):
        plain = urllib.parse.unquote(body)
        if plain != body:
            result["kind"] = "URL encoding"
            result["detail"] = "Percent-escapes decode to a different string."
            result["unwrap"] = plain
            result["inner"] = reveal_data(plain)["kind"] if len(plain) < 20000 else "text"
            return result

    binary = _try_binary(body)
    if binary is not None and _printable_ratio(binary) >= 0.85:
        inner_text = binary.decode("utf-8", errors="replace")
        result["kind"] = "Binary"
        result["detail"] = "Groups of 8 bits."
        result["unwrap"] = inner_text
        result["inner"] = "text"
        return result

    morse = _try_morse_text(body)
    if morse is not None:
        result["kind"] = "Morse"
        result["detail"] = "Dots, dashes, and word slashes."
        result["unwrap"] = morse
        result["inner"] = "text"
        return result

    hx = _try_hex(body)
    if hx is not None and _printable_ratio(hx) >= 0.85:
        inner_text = hx.decode("utf-8", errors="replace")
        result["kind"] = "Hex"
        result["detail"] = "Even-length hex that decodes to text."
        result["unwrap"] = inner_text
        result["inner"] = reveal_data(inner_text)["kind"] if len(inner_text) < 20000 else "text"
        return result

    b64 = _try_b64(body)
    if b64 is not None:
        inner_text = b64.decode("utf-8", errors="replace")
        result["kind"] = "Base64"
        result["detail"] = "Base64 alphabet that decodes to text."
        result["unwrap"] = inner_text
        result["inner"] = reveal_data(inner_text)["kind"] if len(inner_text) < 20000 else "text"
        return result

    b32 = _try_b32(body)
    if b32 is not None:
        inner_text = b32.decode("utf-8", errors="replace")
        result["kind"] = "Base32"
        result["detail"] = "Base32 alphabet that decodes to text."
        result["unwrap"] = inner_text
        result["inner"] = reveal_data(inner_text)["kind"] if len(inner_text) < 20000 else "text"
        return result

    return result

def reveal_report(text: str) -> str:
    found = reveal_data(text)
    lines = [
        f"kind: {found['kind']}",
        f"detail: {found['detail']}",
        f"length: {found['length']}",
        f"entropy: {found['entropy']:.6f}",
    ]
    if found["unwrap"] is not None:
        shown = found["unwrap"]
        if len(shown) > 2000:
            shown = shown[:2000] + "\n… truncated"
        lines.append(f"inner: {found['inner']}")
        lines.append("unwrap:")
        lines.append(shown)
    return "\n".join(lines)

def module_reveal() -> None:
    print_header("Reveal — Identify and unwrap one layer")
    hint("Paste unknown data. OAlchemy names it and opens a single encoding layer.")
    text, _raw = choose_input(allow_binary=True)
    if text is None:
        return
    found = reveal_data(text)
    section("Identification")
    print(f"    {color('Kind    :', C.CYAN)} {color(found['kind'], C.GREEN + C.BOLD)}")
    print(f"    {color('Detail  :', C.CYAN)} {color(found['detail'], C.WHITE)}")
    length = found["length"]
    entropy = found["entropy"]
    print(f"    {color('Length  :', C.CYAN)} {color(f'{length:,} chars', C.WHITE)}")
    print(f"    {color('Entropy :', C.CYAN)} {entropy_bar(entropy)}  {color(f'{entropy:.4f}', C.WHITE)}")
    if found["unwrap"] is not None:
        section(f"Unwrapped  →  {found['inner']}")
        display_result(found["kind"], found["unwrap"], truncate=2000)
    else:
        info("No encoding layer to remove.")
    report = reveal_report(text)
    log_result("Reveal/" + found["kind"], text[:80], (found["unwrap"] or found["kind"])[:80])
    print()
    offer_save(report, "oalchemy_reveal.txt")
    offer_clipboard(found["unwrap"] if found["unwrap"] is not None else report)

