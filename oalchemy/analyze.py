from __future__ import annotations

import re
from collections import Counter
from typing import Optional

from .identity import __author__, __website__
from .ui import C, color, print_header, section, stamp, table
from .config import log_result
from .util import crc32, entropy_bar, shannon_entropy
from .prompts import choose_input, offer_save

# ═══════════════════════════════════════════════════════════════
# MODULE 3 — TEXT ANALYSIS
# ═══════════════════════════════════════════════════════════════

def _readability_flesch(text: str) -> Optional[float]:
    """Flesch Reading Ease score (approx)."""
    sentences = max(len(re.findall(r"[.!?]+", text)), 1)
    words     = re.findall(r"\b\w+\b", text)
    if not words:
        return None
    syllables = sum(_count_syllables(w) for w in words)
    return 206.835 - 1.015 * (len(words) / sentences) - 84.6 * (syllables / len(words))

def _count_syllables(word: str) -> int:
    word = word.lower()
    vowels = "aeiouy"
    count = 0
    prev_vowel = False
    for ch in word:
        is_vowel = ch in vowels
        if is_vowel and not prev_vowel:
            count += 1
        prev_vowel = is_vowel
    if word.endswith("e") and count > 1:
        count -= 1
    return max(count, 1)

def module_analyze() -> None:
    print_header("Text Analysis — Deep Inspection")
    text, raw = choose_input()
    if text is None:
        return
    data  = text.encode("utf-8")
    lines = text.splitlines()
    words = re.findall(r"\b\w+\b", text)
    chars = list(text)
    ent   = shannon_entropy(data)
    letters   = sum(1 for c in chars if c.isalpha())
    digits    = sum(1 for c in chars if c.isdigit())
    spaces    = sum(1 for c in chars if c.isspace())
    symbols   = sum(1 for c in chars if not c.isalnum() and not c.isspace())
    uppercase = sum(1 for c in chars if c.isupper())
    lowercase = sum(1 for c in chars if c.islower())
    unicode_c = sum(1 for c in chars if ord(c) > 127)
    sentences = len(re.findall(r"[.!?]+", text))
    paragraphs= len([p for p in text.split("\n\n") if p.strip()])
    top_chars = Counter(c for c in text if not c.isspace()).most_common(8)
    top_words = Counter(w.lower() for w in words).most_common(8)
    emails    = re.findall(r"[\w.+-]+@[\w-]+\.[a-zA-Z]{2,}", text)
    urls      = re.findall(r"https?://[^\s]+", text)
    ips       = re.findall(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", text)
    hashes_   = re.findall(r"\b[0-9a-fA-F]{32,64}\b", text)
    b64_blobs = re.findall(r"[A-Za-z0-9+/]{40,}={0,2}", text)
    has_null  = b"\x00" in data
    is_printable = all(32 <= b < 127 or b in (9, 10, 13) for b in data)
    avg_word  = sum(len(w) for w in words) / max(len(words), 1)
    avg_line  = sum(len(l) for l in lines) / max(len(lines), 1)
    uniq_words = len(set(w.lower() for w in words))
    lex_div   = uniq_words / max(len(words), 1)

    section("Basic Stats")
    rows = [
        ["Characters",  f"{len(chars):,}"],
        ["Words",        f"{len(words):,}"],
        ["Unique Words", f"{uniq_words:,}"],
        ["Lines",        f"{len(lines):,}"],
        ["Sentences",    f"{sentences:,}"],
        ["Paragraphs",   f"{paragraphs:,}"],
        ["Bytes (UTF-8)",f"{len(data):,}"],
    ]
    table(["Metric", "Value"], rows, [C.CYAN, C.WHITE])

    section("Character Breakdown")
    def pct(n: int) -> str:
        return f"{n / max(len(chars), 1) * 100:.1f}%"
    cb_rows = [
        ["Letters",   f"{letters:>7,}", pct(letters)],
        ["Digits",    f"{digits:>7,}",  pct(digits)],
        ["Symbols",   f"{symbols:>7,}", pct(symbols)],
        ["Spaces",    f"{spaces:>7,}",  pct(spaces)],
        ["Uppercase", f"{uppercase:>7,}",pct(uppercase)],
        ["Lowercase", f"{lowercase:>7,}",pct(lowercase)],
    ]
    if unicode_c:
        cb_rows.append(["Unicode", f"{unicode_c:>7,}", pct(unicode_c)])
    table(["Type", "Count", "%"], cb_rows, [C.CYAN, C.WHITE, C.DIM])

    section("Readability & Diversity")
    fre = _readability_flesch(text)
    if fre is not None:
        fre_label = (
            "Very Easy" if fre >= 90 else "Easy" if fre >= 70 else
            "Standard" if fre >= 60 else "Fairly Difficult" if fre >= 50 else
            "Difficult" if fre >= 30 else "Very Difficult"
        )
        print(f"    {color('Flesch RE  :', C.CYAN)} {color(f'{fre:.1f}', C.WHITE)} — {color(fre_label, C.YELLOW)}")
    print(f"    {color('Lexical div:', C.CYAN)} {color(f'{lex_div:.3f}', C.WHITE)} (unique/total words)")
    print(f"    {color('Avg word len:', C.CYAN)} {color(f'{avg_word:.1f} chars', C.WHITE)}")
    print(f"    {color('Avg line len:', C.CYAN)} {color(f'{avg_line:.1f} chars', C.WHITE)}")

    section("Shannon Entropy")
    print(f"    {entropy_bar(ent)}  {color(f'{ent:.4f} bpb', C.WHITE)}")
    ent_label = (
        color("Low  — likely plain text / structured data", C.GREEN) if ent < 3.5 else
        color("Med  — mixed content / compressed",          C.YELLOW) if ent < 6.0 else
        color("High — encrypted / compressed / binary",     C.RED)
    )
    print(f"    {color('Assessment:', C.CYAN)} {ent_label}")

    section("Top Characters")
    for c_, cnt in top_chars:
        disp = repr(c_) if c_ in "\n\t\r" else f"'{c_}'"
        bar  = color("█" * min(cnt, 20), C.CYAN) + color(f" {cnt}", C.DIM)
        print(f"    {color(f'{disp:<6}', C.WHITE)} {bar}")

    section("Top Words")
    for w, cnt in top_words:
        bar = color("█" * min(cnt, 20), C.MAGENTA) + color(f" {cnt}", C.DIM)
        print(f"    {color(f'{w:<18}', C.WHITE)} {bar}")

    section("Pattern Detection")
    def show_pat(label: str, items: list, clr: str = C.YELLOW) -> None:
        if items:
            print(f"    {color(label+':', C.CYAN)} {color(f'{len(items)} found', clr)}")
            for item in items[:3]:
                print(f"      {color('»', C.DIM)} {color(str(item)[:90], C.WHITE)}")
            if len(items) > 3:
                print(color(f"      … +{len(items)-3} more", C.DIM))
        else:
            print(f"    {color(label+':', C.CYAN)} {color('none', C.DIM)}")
    show_pat("Emails",       emails,    C.GREEN)
    show_pat("URLs",         urls,      C.CYAN)
    show_pat("IP Addresses", ips,       C.YELLOW)
    show_pat("Hash strings", hashes_,   C.ORANGE)
    show_pat("Base64 blobs", b64_blobs, C.MAGENTA)

    section("Encoding Hints")
    print(f"    {color('Printable ASCII:', C.CYAN)} {color('Yes', C.GREEN) if is_printable else color('No (contains binary)', C.RED)}")
    print(f"    {color('Null bytes     :', C.CYAN)} {color('Yes', C.RED) if has_null else color('No', C.GREEN)}")
    print(f"    {color('CRC-32         :', C.CYAN)} {color(crc32(data), C.DIM)}")

    log_result("Text Analysis", text[:80], f"{len(chars)}ch {len(words)}w ent={ent:.2f}")
    report = (
        f"OAlchemy Text Analysis Report\n"
        f"Generated   : {stamp()}\n"
        f"Author      : {__author__} | {__website__}\n"
        f"{'─'*50}\n"
        f"Characters  : {len(chars):,}\n"
        f"Words       : {len(words):,}\n"
        f"Unique Words: {uniq_words:,}\n"
        f"Lines       : {len(lines):,}\n"
        f"Sentences   : {sentences:,}\n"
        f"Bytes(UTF-8): {len(data):,}\n"
        f"Entropy     : {ent:.4f} bpb\n"
        f"Lexical Div : {lex_div:.3f}\n"
        f"{'─'*50}\n"
        f"Letters     : {letters:,}\n"
        f"Digits      : {digits:,}\n"
        f"Symbols     : {symbols:,}\n"
        f"Emails      : {len(emails)}\n"
        f"URLs        : {len(urls)}\n"
        f"IPs         : {len(ips)}\n"
        f"Hashes      : {len(hashes_)}\n"
    )
    print()
    offer_save(report, "oalchemy_analysis.txt")

