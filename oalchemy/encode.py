from __future__ import annotations

import base64 as _b64
import re
import urllib.parse
from collections import OrderedDict
from typing import Dict, Optional

from .ui import C, color, err, print_header, section
from .config import log_result
from .prompts import choose_input, display_result, offer_clipboard, offer_save

# ═══════════════════════════════════════════════════════════════
# MODULE 2 — ENCODE / DECODE
# ═══════════════════════════════════════════════════════════════

_MORSE: Dict[str, str] = {
    "A":".-","B":"-...","C":"-.-.","D":"-..","E":".","F":"..-.","G":"--.","H":"....","I":"..","J":".---",
    "K":"-.-","L":".-..","M":"--","N":"-.","O":"---","P":".--.","Q":"--.-","R":".-.","S":"...","T":"-",
    "U":"..-","V":"...-","W":".--","X":"-..-","Y":"-.--","Z":"--..","0":"-----","1":".----","2":"..---",
    "3":"...--","4":"....-","5":".....","6":"-....","7":"--...","8":"---..","9":"----.",".":".-.-.-",
    ",":"--..--","?":"..--..","'":".----.","!":"-.-.--","/":"-..-.","(":"-.--.",")":"-.--.-","&":".-...",
    ":":"---...",";":"-.-.-.","=":"-...-","+":".-.-.","-":"-....-","_":"..--.-",'"':".-..-.","$":"...-..-","@":".--.-.",
}
_MORSE_REV = {v: k for k, v in _MORSE.items()}

def _html_encode(text: str) -> str:
    return (text
            .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;").replace("'", "&#x27;"))

def _html_decode(text: str) -> str:
    return (text
            .replace("&amp;", "&").replace("&lt;", "<").replace("&gt;", ">")
            .replace("&quot;", '"').replace("&#x27;", "'").replace("&#39;", "'"))

_ENCODE_MODES: Dict[str, str] = OrderedDict([
    ("1",  "Base64 Encode"),
    ("2",  "Base64 Decode"),
    ("3",  "Base64 URL Encode"),
    ("4",  "Base64 URL Decode"),
    ("5",  "Base32 Encode"),
    ("6",  "Base32 Decode"),
    ("7",  "Base85 Encode"),
    ("8",  "Base85 Decode"),
    ("9",  "Hex Encode"),
    ("A",  "Hex Decode"),
    ("B",  "URL Encode"),
    ("C",  "URL Decode"),
    ("D",  "ROT13"),
    ("E",  "Binary Encode"),
    ("F",  "Binary Decode"),
    ("G",  "HTML Entity Encode"),
    ("H",  "HTML Entity Decode"),
    ("I",  "Morse Code Encode"),
    ("J",  "Morse Code Decode"),
    ("K",  "Punycode Encode"),
    ("L",  "Punycode Decode"),
    ("M",  "Unicode Escape (\\uXXXX)"),
    ("N",  "Unicode Unescape"),
])

def module_encode() -> None:
    print_header("Encode / Decode")
    section("Modes")
    for k, v in _ENCODE_MODES.items():
        print(f"  {color('['+k+']', C.GREEN)}  {color(v, C.WHITE)}")
    print()
    ch = input(color("  [»] Choose: ", C.CYAN)).strip().upper()
    if ch not in _ENCODE_MODES:
        err("Invalid choice."); return
    op_name = _ENCODE_MODES[ch]
    text, raw = choose_input()
    if text is None:
        return
    data = raw if isinstance(raw, (bytes, bytearray)) else text.encode("utf-8")
    result_str = ""
    result_bytes: Optional[bytes] = None

    try:
        if ch == "1":
            result_str = _b64.b64encode(data).decode()
        elif ch == "2":
            padded = text.strip() + "=" * (-len(text.strip()) % 4)
            result_bytes = _b64.b64decode(padded)
            result_str = result_bytes.decode("utf-8", errors="replace")
        elif ch == "3":
            result_str = _b64.urlsafe_b64encode(data).decode()
        elif ch == "4":
            padded = text.strip() + "=" * (-len(text.strip()) % 4)
            result_bytes = _b64.urlsafe_b64decode(padded)
            result_str = result_bytes.decode("utf-8", errors="replace")
        elif ch == "5":
            result_str = _b64.b32encode(data).decode()
        elif ch == "6":
            padded = text.strip().upper()
            padded += "=" * (-len(padded) % 8)
            result_bytes = _b64.b32decode(padded)
            result_str = result_bytes.decode("utf-8", errors="replace")
        elif ch == "7":
            result_str = _b64.b85encode(data).decode()
        elif ch == "8":
            result_bytes = _b64.b85decode(text.strip())
            result_str = result_bytes.decode("utf-8", errors="replace")
        elif ch == "9":
            result_str = data.hex()
        elif ch == "A":
            cleaned = re.sub(r"[\s:.\-]", "", text.strip())
            # support 0x prefix
            cleaned = cleaned.replace("0x", "").replace("0X", "")
            if len(cleaned) % 2 != 0:
                err("Hex string has odd length."); return
            result_bytes = bytes.fromhex(cleaned)
            result_str = result_bytes.decode("utf-8", errors="replace")
        elif ch == "B":
            result_str = urllib.parse.quote(text, safe="")
        elif ch == "C":
            result_str = urllib.parse.unquote(text)
        elif ch == "D":
            result_str = text.translate(str.maketrans(
                "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
                "NOPQRSTUVWXYZABCDEFGHIJKLMnopqrstuvwxyzabcdefghijklm"))
        elif ch == "E":
            result_str = " ".join(format(b, "08b") for b in data)
        elif ch == "F":
            bits = text.strip().split()
            bad = [b for b in bits if not re.fullmatch(r"[01]{8}", b)]
            if bad:
                err(f"Invalid binary tokens: {bad[:5]}"); return
            result_bytes = bytes(int(b, 2) for b in bits)
            result_str = result_bytes.decode("utf-8", errors="replace")
        elif ch == "G":
            result_str = _html_encode(text)
        elif ch == "H":
            result_str = _html_decode(text)
        elif ch == "I":
            words = text.upper().split()
            morse_words = []
            for word in words:
                chars = [_MORSE.get(c, "?") for c in word]
                morse_words.append(" ".join(chars))
            result_str = "  /  ".join(morse_words)
        elif ch == "J":
            word_groups = re.split(r"\s*/\s*", text.strip())
            decoded_words = []
            for wg in word_groups:
                tokens = wg.strip().split()
                if tokens:
                    decoded_words.append("".join(_MORSE_REV.get(t, "?") for t in tokens))
            result_str = " ".join(decoded_words)
        elif ch == "K":
            result_str = text.encode("punycode").decode("ascii")
        elif ch == "L":
            result_str = text.encode("ascii").decode("punycode")
        elif ch == "M":
            result_str = text.encode("unicode_escape").decode("ascii")
        elif ch == "N":
            result_str = text.encode("ascii").decode("unicode_escape")
    except Exception as e:
        err(f"Failed: {e}"); return

    display_result(op_name, result_str)
    section("Stats")
    print(f"    {color('Input :', C.CYAN)} {color(f'{len(data):,} bytes', C.WHITE)}")
    print(f"    {color('Output:', C.CYAN)} {color(f'{len(result_str):,} chars', C.WHITE)}")
    if len(data):
        ratio = len(result_str) / len(data)
        print(f"    {color('Ratio :', C.CYAN)} {color(f'{ratio:.2f}x', C.WHITE)}")
    log_result(op_name, text[:80], result_str[:80])
    print()
    offer_save(result_bytes if result_bytes is not None else result_str, "oalchemy_encode.bin" if result_bytes else "oalchemy_encode.txt")
    offer_clipboard(result_str)

