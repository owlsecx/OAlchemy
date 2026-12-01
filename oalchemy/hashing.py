from __future__ import annotations

import hashlib
import hmac
from typing import Dict, Tuple

from .ui import C, color, err, print_header, section, table, warn
from .config import log_result
from .util import adler32, crc32, entropy_bar, shannon_entropy
from .prompts import choose_input, offer_clipboard, offer_save

# ═══════════════════════════════════════════════════════════════
# MODULE 1 — HASH
# ═══════════════════════════════════════════════════════════════

_HASH_ALGOS: Dict[str, Tuple[str, str]] = {
    "1": ("MD5",       "md5"),
    "2": ("SHA-1",     "sha1"),
    "3": ("SHA-224",   "sha224"),
    "4": ("SHA-256",   "sha256"),
    "5": ("SHA-384",   "sha384"),
    "6": ("SHA-512",   "sha512"),
    "7": ("SHA3-224",  "sha3_224"),
    "8": ("SHA3-256",  "sha3_256"),
    "9": ("SHA3-384",  "sha3_384"),
    "A": ("SHA3-512",  "sha3_512"),
    "B": ("BLAKE2b",   "blake2b"),
    "C": ("BLAKE2s",   "blake2s"),
    "D": ("CRC-32",    "_crc32"),
    "E": ("Adler-32",  "_adler32"),
    "H": ("HMAC-SHA256","_hmac256"),
    "Z": ("ALL",       "_all"),
}

def _hash_single(algo_id: str, data: bytes, key: bytes = b"") -> str:
    if algo_id == "_crc32":
        return crc32(data)
    if algo_id == "_adler32":
        return adler32(data)
    if algo_id == "_hmac256":
        if not key:
            warn("No HMAC key provided — using empty key. Provide a key for proper HMAC.")
        return hmac.new(key, data, hashlib.sha256).hexdigest()
    return hashlib.new(algo_id, data).hexdigest()

def module_hash() -> None:
    print_header("Hash — Cryptographic Fingerprinting")
    section("Algorithm")
    for k, (name, _) in _HASH_ALGOS.items():
        print(f"  {color('['+k+']', C.GREEN)}  {color(name, C.WHITE)}")
    print()
    algo_r = input(color("  [»] Choose: ", C.CYAN)).strip().upper()
    if algo_r not in _HASH_ALGOS:
        err("Invalid choice."); return
    algo_name, algo_id = _HASH_ALGOS[algo_r]

    hmac_key = b""
    if algo_id == "_hmac256":
        k_r = input(color("  [»] HMAC key (hex, or text): ", C.CYAN)).strip()
        try:
            hmac_key = bytes.fromhex(k_r)
        except ValueError:
            hmac_key = k_r.encode()

    text, raw = choose_input()
    if raw is None:
        return
    data = raw if isinstance(raw, (bytes, bytearray)) else raw.encode("utf-8")

    section("Results")
    results: list = []

    if algo_id == "_all":
        rows = []
        for k, (name, aid) in _HASH_ALGOS.items():
            if aid.startswith("_") and aid != "_crc32" and aid != "_adler32":
                continue
            try:
                h = _hash_single(aid, data)
                rows.append([name, h])
                results.append(f"{name}: {h}")
            except Exception:
                pass
        table(["Algorithm", "Digest"], rows, [C.CYAN, C.WHITE])
    else:
        try:
            h = _hash_single(algo_id, data, hmac_key)
        except Exception as e:
            err(f"Hash error: {e}"); return
        print(f"    {color(f'{algo_name:<12}', C.CYAN)} {color(h, C.GREEN + C.BOLD)}")
        results.append(h)
        # also show uppercase
        print(f"    {color('Uppercase     ', C.DIM)} {color(h.upper(), C.DIM)}")

    section("Data Info")
    print(f"    {color('Size    :', C.CYAN)} {color(f'{len(data):,} bytes', C.WHITE)}")
    ent = shannon_entropy(data)
    print(f"    {color('Entropy :', C.CYAN)} {entropy_bar(ent)}  {color(f'{ent:.4f} bpb', C.WHITE)}")
    print(f"    {color('CRC-32  :', C.CYAN)} {color(crc32(data), C.DIM)}")

    full = "\n".join(results)
    log_result("Hash/" + algo_name, (text or "")[:80], results[0] if results else "")
    print()
    offer_save(full, "oalchemy_hashes.txt")
    offer_clipboard(full)

