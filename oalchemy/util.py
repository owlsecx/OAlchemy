from __future__ import annotations

import math
import zlib
from collections import Counter

from .ui import C, color

# ═══════════════════════════════════════════════════════════════
# ENTROPY & ANALYSIS HELPERS
# ═══════════════════════════════════════════════════════════════

def shannon_entropy(data: bytes | str) -> float:
    if not data:
        return 0.0
    raw = data.encode("utf-8", errors="replace") if isinstance(data, str) else bytes(data)
    freq = Counter(raw)
    n = len(raw)
    ent = -sum((c / n) * math.log2(c / n) for c in freq.values())
    return 0.0 if ent == 0 else ent

def entropy_bar(ent: float, width: int = 24) -> str:
    filled = int(ent / 8 * width)
    clr = C.GREEN if ent < 3 else C.YELLOW if ent < 5.5 else C.RED
    return color("█" * filled, clr) + color("░" * (width - filled), C.DIM)

def crc32(data: bytes) -> str:
    return format(zlib.crc32(data) & 0xFFFFFFFF, "08x")

def adler32(data: bytes) -> str:
    return format(zlib.adler32(data) & 0xFFFFFFFF, "08x")

