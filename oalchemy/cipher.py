from __future__ import annotations

import base64 as _b64
import hashlib
import os
import re
from typing import Dict, Optional

from .ui import C, color, err, info, print_header, section
from .config import log_result
from .prompts import choose_input, display_result, offer_clipboard, offer_save
from .transform import _vigenere, _xor_bytes

# ── Optional third-party ────────────────────────────────────
try:
    from Crypto.Cipher import AES
    from Crypto.Util.Padding import pad as aes_pad, unpad as aes_unpad
    _AES_AVAILABLE = True
except ImportError:
    _AES_AVAILABLE = False

# ═══════════════════════════════════════════════════════════════
# MODULE 8 — CIPHER TOOLS
# ═══════════════════════════════════════════════════════════════

_ATBASH_MAP = str.maketrans(
    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
    "ZYXWVUTSRQPONMLKJIHGFEDCBAzyxwvutsrqponmlkjihgfedcba"
)

def _bacon_encode(text: str) -> str:
    bacon = {c: format(i, "05b").replace("0","A").replace("1","B")
             for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ")}
    out = []
    for c in text.upper():
        if c.isascii() and c.isalpha():
            out.append(bacon[c])
        else:
            out.append(c)
    return " ".join(out)

def _bacon_decode(text: str) -> str:
    bacon_rev = {format(i, "05b").replace("0","A").replace("1","B"): chr(ord("A")+i)
                 for i in range(26)}
    tokens = text.upper().split()
    out = []
    for t in tokens:
        if re.fullmatch(r"[AB]{5}", t):
            out.append(bacon_rev.get(t, "?"))
        else:
            out.append(t)
    return "".join(out)

def _rail_fence(text: str, rails: int, decrypt: bool = False) -> str:
    if rails < 2:
        return text
    if not decrypt:
        fence = [[] for _ in range(rails)]
        rail, direction = 0, 1
        for c in text:
            fence[rail].append(c)
            if rail == 0: direction = 1
            elif rail == rails - 1: direction = -1
            rail += direction
        return "".join("".join(r) for r in fence)
    else:
        n = len(text)
        pattern = []
        rail, direction = 0, 1
        for i in range(n):
            pattern.append(rail)
            if rail == 0: direction = 1
            elif rail == rails - 1: direction = -1
            rail += direction
        idx = sorted(range(n), key=lambda x: (pattern[x], x))
        result = [""] * n
        for pos, char in zip(idx, text):
            result[pos] = char
        return "".join(result)

def module_cipher() -> None:
    print_header("Cipher Tools — Classical Cryptography")
    section("Cipher")
    CIPHERS: Dict[str, str] = {
        "1": "Caesar (shift cipher)",
        "2": "Vigenère",
        "3": "Atbash",
        "4": "ROT-N (any rotation)",
        "5": "XOR (binary)",
        "6": "Bacon cipher (A/B encoding)",
        "7": "Rail Fence",
        "8": "Base64 encode/decode",
    }
    if _AES_AVAILABLE:
        CIPHERS["9"] = "AES-256-CBC (pycryptodome)"
    for k, v in CIPHERS.items():
        avail = "" if k != "9" or _AES_AVAILABLE else color(" [pip install pycryptodome]", C.DIM)
        print(f"  {color('['+k+']', C.GREEN)}  {color(v, C.WHITE)}{avail}")
    print()
    ch = input(color("  [»] Choose: ", C.CYAN)).strip()
    if ch not in CIPHERS:
        err("Invalid choice."); return

    mode_r = input(color("  [»] [E]ncrypt / [D]ecrypt [E]: ", C.CYAN)).strip().upper()
    decrypt = (mode_r == "D")

    text, raw = choose_input()
    if text is None:
        return
    data = raw if isinstance(raw, (bytes, bytearray)) else text.encode("utf-8")
    result_str = ""
    result_bytes: Optional[bytes] = None

    try:
        if ch == "1":
            s_r = input(color("  [»] Shift [default 13]: ", C.CYAN)).strip()
            shift = (int(s_r) if s_r.lstrip("-").isdigit() else 13) % 26
            if decrypt:
                shift = (26 - shift) % 26
            def _caesar_enc(s: str, n: int) -> str:
                out = []
                for c in s:
                    if c.isascii() and c.isalpha():
                        b = ord("A") if c.isupper() else ord("a")
                        out.append(chr((ord(c) - b + n) % 26 + b))
                    else:
                        out.append(c)
                return "".join(out)
            result_str = _caesar_enc(text, shift)
        elif ch == "2":
            key = input(color("  [»] Vigenère key (alpha): ", C.CYAN)).strip()
            result_str = _vigenere(text, key, decrypt)
        elif ch == "3":
            result_str = text.translate(_ATBASH_MAP)
        elif ch == "4":
            n_r = input(color("  [»] N (rotation, 1-25) [default 13]: ", C.CYAN)).strip()
            n   = (int(n_r) if n_r.isdigit() else 13) % 26
            if decrypt:
                n = (26 - n) % 26
            result_str = "".join(
                chr((ord(c) - (ord("A") if c.isupper() else ord("a")) + n) % 26 +
                    (ord("A") if c.isupper() else ord("a"))) if c.isascii() and c.isalpha() else c
                for c in text
            )
        elif ch == "5":
            k_r = input(color("  [»] XOR key (hex or text): ", C.CYAN)).strip()
            try:
                key_b = bytes.fromhex(k_r)
            except ValueError:
                key_b = k_r.encode()
            result_bytes = _xor_bytes(data, key_b)
            if decrypt:
                result_str = result_bytes.decode("utf-8", errors="replace")
            else:
                result_str = result_bytes.hex()
        elif ch == "6":
            if decrypt:
                result_str = _bacon_decode(text)
            else:
                result_str = _bacon_encode(text)
        elif ch == "7":
            r_r = input(color("  [»] Rails [default 3]: ", C.CYAN)).strip()
            rails = int(r_r) if r_r.isdigit() else 3
            result_str = _rail_fence(text, rails, decrypt)
        elif ch == "8":
            # Detect if text looks like base64 with hidden message pattern
            cleaned = text.strip()
            if decrypt:
                try:
                    padded = cleaned + "=" * (-len(cleaned) % 4)
                    decoded = _b64.b64decode(padded).decode("utf-8", errors="replace")
                    result_str = decoded
                    info("Decoded Base64 (potential stego layer)")
                except Exception as e:
                    err(f"Decode failed: {e}"); return
            else:
                result_str = _b64.b64encode(data).decode()
        elif ch == "9" and _AES_AVAILABLE:
            pw_r = input(color("  [»] Passphrase: ", C.CYAN))
            key_b = hashlib.sha256(pw_r.encode()).digest()
            if decrypt:
                raw_b = _b64.b64decode(text.strip())
                iv = raw_b[:16]
                ct = raw_b[16:]
                cipher = AES.new(key_b, AES.MODE_CBC, iv)
                result_bytes = aes_unpad(cipher.decrypt(ct), AES.block_size)
                result_str = result_bytes.decode("utf-8", errors="replace")
            else:
                iv = os.urandom(16)
                cipher = AES.new(key_b, AES.MODE_CBC, iv)
                padded = aes_pad(data, AES.block_size)
                ct = cipher.encrypt(padded)
                result_str = _b64.b64encode(iv + ct).decode()
                info("AES-256-CBC. IV prepended, Base64 encoded.")
    except Exception as e:
        err(f"Cipher operation failed: {e}"); return

    display_result(("Decrypt" if decrypt else "Encrypt") + " — " + CIPHERS[ch], result_str)
    log_result("Cipher/" + CIPHERS[ch], text[:80], result_str[:80])
    print()
    offer_save(result_bytes if result_bytes else result_str, "oalchemy_cipher.bin" if result_bytes else "oalchemy_cipher.txt")
    offer_clipboard(result_str)

