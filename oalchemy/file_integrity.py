from __future__ import annotations

import hashlib
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from .ui import (
    C,
    color,
    err,
    info,
    print_header,
    progress_bar,
    section,
    stamp,
    table,
    warn,
)
from .config import log_result
from .util import crc32, entropy_bar, shannon_entropy
from .prompts import offer_save

# ═══════════════════════════════════════════════════════════════
# MODULE 5 — FILE INTEGRITY
# ═══════════════════════════════════════════════════════════════

def _hash_file(path: Path, algos: Optional[List[str]] = None) -> Dict[str, str]:
    algos = algos or ["md5", "sha1", "sha256", "sha512"]
    hashers = {a: hashlib.new(a) for a in algos}
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            for h in hashers.values():
                h.update(chunk)
    return {k: v.hexdigest() for k, v in hashers.items()}

def module_file_integrity() -> None:
    print_header("File Integrity — Hash, Verify & Compare")
    section("Mode")
    print(color("  [1]", C.GREEN) + color("  Hash a file             ", C.WHITE) + color("─ all common hashes", C.DIM))
    print(color("  [2]", C.GREEN) + color("  Verify file vs hash     ", C.WHITE) + color("─ compare to known value", C.DIM))
    print(color("  [3]", C.GREEN) + color("  Compare two files       ", C.WHITE) + color("─ byte-level equality check", C.DIM))
    print(color("  [4]", C.GREEN) + color("  Directory manifest      ", C.WHITE) + color("─ SHA-256 hash of all files", C.DIM))
    print(color("  [5]", C.GREEN) + color("  Verify manifest         ", C.WHITE) + color("─ check dir against manifest", C.DIM))
    print()
    ch = input(color("  [»] Choose: ", C.CYAN)).strip()

    if ch == "1":
        path_r = input(color("  [»] File path: ", C.CYAN)).strip().strip("'\"")
        p = Path(path_r).expanduser()
        if not p.exists() or not p.is_file():
            err(f"Not found: {path_r}"); return
        size = p.stat().st_size
        info(f"Hashing {p.name} ({size:,} bytes)…")
        t0 = time.time()
        try:
            digests = _hash_file(p, ["md5", "sha1", "sha256", "sha512"])
            ent_sample = p.read_bytes()[:65536]
        except Exception as e:
            err(f"Read error: {e}"); return
        section("Hashes")
        rows = [[k.upper(), v] for k, v in digests.items()]
        rows += [["CRC-32", crc32(ent_sample[:4096] if size > 65536 else ent_sample)]]
        table(["Algorithm", "Digest"], rows, [C.CYAN, C.WHITE])
        section("File Info")
        ent = shannon_entropy(ent_sample)
        mt  = datetime.fromtimestamp(p.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
        print(f"    {color('Name    :', C.CYAN)} {color(p.name, C.WHITE)}")
        print(f"    {color('Size    :', C.CYAN)} {color(f'{size:,} bytes', C.WHITE)}")
        print(f"    {color('Modified:', C.CYAN)} {color(mt, C.WHITE)}")
        print(f"    {color('Entropy :', C.CYAN)} {entropy_bar(ent)}  {color(f'{ent:.4f}', C.WHITE)}")
        print(f"    {color('Time    :', C.CYAN)} {color(f'{time.time()-t0:.3f}s', C.DIM)}")
        full = "\n".join(f"{k.upper()}: {v}" for k, v in digests.items())
        full += f"\nFile: {p.resolve()}\nSize: {size}\nTime: {stamp()}"
        log_result("File Hash", str(p), digests["sha256"])
        print(); offer_save(full, f"{p.stem}_hashes.txt")

    elif ch == "2":
        path_r = input(color("  [»] File path: ", C.CYAN)).strip().strip("'\"")
        p = Path(path_r).expanduser()
        if not p.exists():
            err(f"Not found: {path_r}"); return
        known  = input(color("  [»] Expected hash (hex): ", C.CYAN)).strip().lower()
        algos  = {"md5": "md5", "sha1": "sha1", "sha256": "sha256", "sha512": "sha512",
                  "sha3-256": "sha3_256", "sha3-512": "sha3_512"}
        algo_r = input(color("  [»] Algorithm [sha256]: ", C.CYAN)).strip().lower() or "sha256"
        algo   = algos.get(algo_r, "sha256")
        try:
            digests = _hash_file(p, [algo])
        except Exception as e:
            err(f"Read error: {e}"); return
        actual = digests[algo]
        section("Verification")
        print(f"    {color('Expected:', C.CYAN)} {color(known, C.WHITE)}")
        print(f"    {color('Actual  :', C.CYAN)} {color(actual, C.WHITE)}")
        print()
        match = actual == known
        if match:
            print(f"  {color('[✔]', C.GREEN+C.BOLD)} {color('MATCH — Integrity verified.', C.GREEN+C.BOLD)}")
        else:
            print(f"  {color('[✘]', C.RED+C.BOLD)} {color('MISMATCH — File may be tampered or corrupted!', C.RED+C.BOLD)}")
            # show where they diverge
            for i, (a, b) in enumerate(zip(actual, known)):
                if a != b:
                    print(f"    {color('First mismatch at position:', C.CYAN)} {color(str(i), C.RED)}")
                    break
        log_result("File Verify", str(p), "MATCH" if match else "MISMATCH")

    elif ch == "3":
        p1 = Path(input(color("  [»] First file : ", C.CYAN)).strip().strip("'\"")).expanduser()
        p2 = Path(input(color("  [»] Second file: ", C.CYAN)).strip().strip("'\"")).expanduser()
        for p in (p1, p2):
            if not p.exists():
                err(f"Not found: {p}"); return
        try:
            h1 = _hash_file(p1, ["sha256"])["sha256"]
            h2 = _hash_file(p2, ["sha256"])["sha256"]
        except Exception as e:
            err(f"Read error: {e}"); return
        section("Comparison")
        table(
            ["File", "Size", "SHA-256"],
            [[p1.name, f"{p1.stat().st_size:,}", h1],
             [p2.name, f"{p2.stat().st_size:,}", h2]],
            [C.CYAN, C.WHITE, C.DIM],
        )
        print()
        if h1 == h2:
            print(f"  {color('[✔]', C.GREEN+C.BOLD)} {color('IDENTICAL — Same SHA-256', C.GREEN+C.BOLD)}")
        else:
            print(f"  {color('[✘]', C.RED+C.BOLD)} {color('DIFFERENT', C.RED+C.BOLD)}")
            sz_diff = abs(p1.stat().st_size - p2.stat().st_size)
            if sz_diff:
                print(f"    {color('Size delta:', C.CYAN)} {color(f'{sz_diff:,} bytes', C.WHITE)}")
        log_result("File Compare", f"{p1.name} vs {p2.name}", "MATCH" if h1 == h2 else "DIFF")

    elif ch == "4":
        dir_r  = input(color("  [»] Directory path: ", C.CYAN)).strip().strip("'\"")
        dirp   = Path(dir_r).expanduser()
        if not dirp.is_dir():
            err("Not a directory."); return
        pattern_r = input(color("  [»] Glob pattern [**/*]: ", C.CYAN)).strip() or "**/*"
        files = sorted(f for f in dirp.glob(pattern_r) if f.is_file())
        if not files:
            warn("No files found."); return
        info(f"Hashing {len(files)} files…")
        manifest_lines = [f"# OAlchemy Directory Manifest", f"# {dirp.resolve()}", f"# Generated: {stamp()}", ""]
        errors = 0
        for i, f in enumerate(files):
            sys.stdout.write(f"\r  {progress_bar(i, len(files), label=f.name[:30])}")
            sys.stdout.flush()
            try:
                h = _hash_file(f, ["sha256"])["sha256"]
                rel = f.relative_to(dirp)
                manifest_lines.append(f"{h}  {rel}")
            except Exception:
                errors += 1
        sys.stdout.write("\r" + " " * 80 + "\r")
        if errors:
            warn(f"{errors} files could not be hashed.")
        manifest = "\n".join(manifest_lines)
        section("Manifest Preview")
        for line in manifest_lines[:20]:
            print(color("  │  ", C.DIM) + color(line, C.WHITE))
        if len(manifest_lines) > 20:
            print(color(f"  │  … +{len(manifest_lines)-20} more", C.DIM))
        log_result("Dir Manifest", str(dirp), f"{len(files)} files")
        print(); offer_save(manifest, "manifest.sha256")

    elif ch == "5":
        man_r = input(color("  [»] Manifest file: ", C.CYAN)).strip().strip("'\"")
        manp  = Path(man_r).expanduser()
        if not manp.exists():
            err(f"Not found: {man_r}"); return
        dir_r = input(color("  [»] Directory to verify: ", C.CYAN)).strip().strip("'\"")
        dirp  = Path(dir_r).expanduser()
        if not dirp.is_dir():
            err("Not a directory."); return
        lines_ = [l for l in manp.read_text(encoding="utf-8").splitlines()
                  if l and not l.startswith("#")]
        ok_c = fail_c = miss_c = 0
        for line in lines_:
            parts = line.split(None, 1)
            if len(parts) != 2:
                continue
            expected_h, rel_path = parts
            fp = dirp / rel_path.strip()
            if not fp.exists():
                miss_c += 1
                print(f"  {color('[?]', C.YELLOW)} {color('MISSING', C.YELLOW)} {color(rel_path, C.DIM)}")
                continue
            try:
                actual_h = _hash_file(fp, ["sha256"])["sha256"]
            except Exception:
                fail_c += 1
                continue
            if actual_h == expected_h:
                ok_c += 1
            else:
                fail_c += 1
                print(f"  {color('[✘]', C.RED)} {color('CHANGED', C.RED)} {color(rel_path, C.DIM)}")
        section("Summary")
        print(f"    {color('OK      :', C.CYAN)} {color(str(ok_c), C.GREEN)}")
        print(f"    {color('Changed :', C.CYAN)} {color(str(fail_c), C.RED)}")
        print(f"    {color('Missing :', C.CYAN)} {color(str(miss_c), C.YELLOW)}")
        log_result("Manifest Verify", str(dirp), f"OK={ok_c} FAIL={fail_c} MISS={miss_c}")
    else:
        err("Invalid choice.")

