from __future__ import annotations

from .interrupt import single_interrupt
import argparse
import base64 as _b64
import hmac as _hmac
import json
import re
import sys
import urllib.parse
from pathlib import Path
from typing import Optional

from . import ui
from .identity import __version__
from .ui import C, color
from .util import shannon_entropy
from .hashing import _HASH_ALGOS, _hash_single
from .encode import _MORSE, _MORSE_REV
from .transform import _xor_bytes
from .baseconv import _from_decimal, _to_decimal
from .reveal import reveal_report
from .menu import main_menu

# ═══════════════════════════════════════════════════════════════
# CLI MODE
# ═══════════════════════════════════════════════════════════════

def cli_main() -> None:
    """Non-interactive CLI for scripting and piping."""
    parser = argparse.ArgumentParser(
        prog="oalchemy",
        description=f"OAlchemy v{__version__} — Advanced Data Processing Toolkit",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  echo 'hello' | OAlchemy --hash sha256
  echo 'hello' | OAlchemy --encode b64
  echo 'aGVsbG8=' | OAlchemy --decode b64
  OAlchemy --hash sha256 --file /etc/hostname
  echo 'aGVsbG8=' | OAlchemy --reveal
  OAlchemy --entropy --file /bin/bash
  OAlchemy --base --from 10 --to 16 123456
  OAlchemy --analyze --file document.txt
"""
    )
    parser.add_argument("input", nargs="?", help="Input text (or use stdin / --file)")
    parser.add_argument("--file",    "-f", metavar="PATH",  help="Read input from file")
    parser.add_argument("--hash",          metavar="ALGO",  help="Hash algorithm (md5/sha1/sha256/sha512/all)")
    parser.add_argument("--hmac",          metavar="KEY",   help="HMAC with --hash; the key is text, hex:6b6579 gives its bytes")
    parser.add_argument("--encode",        metavar="FMT",   help="Encode: b64/b32/b85/hex/url/bin/rot13/morse")
    parser.add_argument("--decode",        metavar="FMT",   help="Decode: b64/b32/b85/hex/url/bin/morse")
    parser.add_argument("--caesar",        metavar="N",     help="Caesar cipher shift (use negative to decrypt)")
    parser.add_argument("--xor",           metavar="KEY",   help="XOR with key (hex or text)")
    parser.add_argument("--reveal",        action="store_true", help="Identify input and unwrap one layer")
    parser.add_argument("--entropy",       action="store_true", help="Show Shannon entropy")
    parser.add_argument("--analyze",       action="store_true", help="Full text analysis report")
    parser.add_argument("--base",          action="store_true", help="Base converter mode")
    parser.add_argument("--from",  dest="from_base", metavar="N", type=int, help="Source base")
    parser.add_argument("--to",    dest="to_base",   metavar="N", type=int, help="Target base")
    parser.add_argument("--regex",         metavar="PAT",   help="Regex match/findall")
    parser.add_argument("--replace",       metavar="REPL",  help="Replacement string (use with --regex)")
    parser.add_argument("--json-pretty",   action="store_true", help="Pretty-print JSON")
    parser.add_argument("--json-minify",   action="store_true", help="Minify JSON")
    parser.add_argument("--no-color",      action="store_true", help="Disable ANSI colours")
    parser.add_argument("--version",       action="version",    version=f"OAlchemy {__version__}")

    args = parser.parse_args()

    if args.no_color:
        ui._NO_COLOR = True

    # Gather input
    data: Optional[bytes] = None
    text: Optional[str]   = None
    if args.file:
        p = Path(args.file).expanduser()
        if not p.exists():
            print(f"[ERROR] File not found: {args.file}", file=sys.stderr)
            sys.exit(1)
        data = p.read_bytes()
        text = data.decode("utf-8", errors="replace")
    elif args.input:
        text = args.input
        data = text.encode("utf-8")
    elif not sys.stdin.isatty():
        data = sys.stdin.buffer.read()
        text = data.decode("utf-8", errors="replace")

    if data is None and not args.base:
        parser.print_help()
        sys.exit(0)

    # Dispatch
    if args.hash:
        algo = args.hash.lower().replace("-","_")
        if algo == "all" and args.hmac is not None:
            print("[ERROR] --hmac needs one algorithm, not all", file=sys.stderr); sys.exit(1)
        if algo == "all":
            for name_, aid_ in _HASH_ALGOS.values():
                if aid_.startswith("_"): continue
                try:
                    h = _hash_single(aid_, data or b"")
                    print(f"{name_:<12} {h}")
                except Exception:
                    pass
        else:
            try:
                if args.hmac is not None:
                    key_b = bytes.fromhex(args.hmac[4:]) if args.hmac.startswith("hex:") else args.hmac.encode()
                    h = _hmac.new(key_b, data or b"", algo).hexdigest()
                else:
                    h = _hash_single(algo, data or b"")
                print(h)
            except Exception as e:
                print(f"[ERROR] {e}", file=sys.stderr); sys.exit(1)

    elif args.encode or args.decode:
        fmt = (args.encode or args.decode or "").lower()
        enc = bool(args.encode)
        result_s = ""
        try:
            if "b64" in fmt or "base64" in fmt:
                result_s = _b64.b64encode(data or b"").decode() if enc else _b64.b64decode("".join((text or "").split()), validate=True).decode("utf-8", errors="replace")
            elif "b32" in fmt:
                result_s = _b64.b32encode(data or b"").decode() if enc else _b64.b32decode("".join((text or "").split()).upper()).decode("utf-8", errors="replace")
            elif "b85" in fmt:
                result_s = _b64.b85encode(data or b"").decode() if enc else _b64.b85decode((text or "").strip()).decode("utf-8", errors="replace")
            elif "hex" in fmt:
                result_s = (data or b"").hex() if enc else bytes.fromhex((text or "").strip()).decode("utf-8","replace")
            elif "url" in fmt:
                result_s = urllib.parse.quote(text or "", safe="") if enc else urllib.parse.unquote(text or "")
            elif "bin" in fmt:
                result_s = " ".join(format(b, "08b") for b in (data or b"")) if enc else \
                           bytes(int(b, 2) for b in (text or "").split()).decode("utf-8","replace")
            elif "rot13" in fmt or "rot" in fmt:
                result_s = (text or "").translate(str.maketrans(
                    "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
                    "NOPQRSTUVWXYZABCDEFGHIJKLMnopqrstuvwxyzabcdefghijklm"))
            elif "morse" in fmt:
                if enc:
                    unknown = sorted({c for c in (text or "") if not c.isspace() and c.upper() not in _MORSE})
                    if unknown:
                        raise ValueError("no Morse code for: " + " ".join(unknown))
                    result_s = " / ".join(
                        " ".join(_MORSE.get(c.upper(), "?") for c in w)
                        for w in (text or "").split()
                    )
                else:
                    wgs = [wg for wg in re.split(r"\s*/\s*", (text or "").strip()) if wg.strip()]
                    result_s = " ".join(
                        "".join(_MORSE_REV.get(t, "?") for t in wg.split())
                        for wg in wgs
                    )
            else:
                print(f"[ERROR] Unknown format: {fmt}", file=sys.stderr); sys.exit(1)
        except Exception as e:
            print(f"[ERROR] {e}", file=sys.stderr); sys.exit(1)
        print(result_s)

    elif args.reveal:
        print(reveal_report(text or ""))

    elif args.entropy:
        ent = shannon_entropy(data or b"")
        print(f"{ent:.6f}")

    elif args.caesar:
        try:
            shift = int(args.caesar) % 26
        except ValueError:
            print(f"[ERROR] Caesar shift must be an integer: {args.caesar}", file=sys.stderr); sys.exit(1)
        out = []
        for c in (text or ""):
            if c.isascii() and c.isalpha():
                b = ord("A") if c.isupper() else ord("a")
                out.append(chr((ord(c) - b + shift) % 26 + b))
            else:
                out.append(c)
        print("".join(out))

    elif args.xor:
        try:
            key_b = bytes.fromhex(args.xor)
        except ValueError:
            key_b = args.xor.encode()
        print(_xor_bytes(data or b"", key_b).hex())

    elif args.regex:
        try:
            pat = re.compile(args.regex)
        except re.error as e:
            print(f"[ERROR] Invalid regex: {e}", file=sys.stderr); sys.exit(1)
        if args.replace is not None:
            print(pat.sub(args.replace, text or ""))
        else:
            for m in pat.finditer(text or ""):
                print(m.group(0))

    elif args.json_pretty:
        try:
            obj = json.loads(text or "")
            print(json.dumps(obj, indent=2, ensure_ascii=False))
        except json.JSONDecodeError as e:
            print(f"[ERROR] {e}", file=sys.stderr); sys.exit(1)

    elif args.json_minify:
        try:
            obj = json.loads(text or "")
            print(json.dumps(obj, separators=(",", ":"), ensure_ascii=False))
        except json.JSONDecodeError as e:
            print(f"[ERROR] {e}", file=sys.stderr); sys.exit(1)

    elif args.base:
        from_b = args.from_base or 10
        to_b   = args.to_base   or 16
        val    = args.input or (text or "").strip()
        try:
            dec = _to_decimal(val, from_b)
            print(_from_decimal(dec, to_b))
        except Exception as e:
            print(f"[ERROR] {e}", file=sys.stderr); sys.exit(1)

    elif args.analyze:
        if text is None:
            sys.exit(0)
        enc_data = text.encode("utf-8")
        words    = re.findall(r"\b\w+\b", text)
        lines_   = text.splitlines()
        ent      = shannon_entropy(enc_data)
        emails   = re.findall(r"[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}", text)
        urls_    = re.findall(r"https?://[^\s]+", text)
        ips_     = re.findall(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", text)
        print(f"characters: {len(text)}")
        print(f"words:      {len(words)}")
        print(f"lines:      {len(lines_)}")
        print(f"bytes:      {len(enc_data)}")
        print(f"entropy:    {ent:.6f}")
        print(f"emails:     {len(emails)}")
        print(f"urls:       {len(urls_)}")
        print(f"ips:        {len(ips_)}")
    else:
        parser.print_help()

# ═══════════════════════════════════════════════════════════════
# ENTRY POINT
# ═══════════════════════════════════════════════════════════════

def main() -> None:
    single_interrupt()
    # Detect CLI mode: any flags other than just a script name
    if len(sys.argv) > 1:
        cli_main()
    else:
        try:
            main_menu()
        except (KeyboardInterrupt, EOFError):
            print(color("\n\n  [!] Interrupted. Goodbye!\n", C.YELLOW))
            sys.exit(0)
        except Exception as e:
            print(color(f"\n  [✘] Fatal error: {e}", C.RED))
            import traceback
            traceback.print_exc()
            sys.exit(1)

