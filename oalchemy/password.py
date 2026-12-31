from __future__ import annotations

import getpass
import hashlib
import os
import re
import secrets as _secrets
import string
import time
from typing import List, Tuple

from .ui import C, color, err, info, print_header, section, table
from .config import log_result
from .util import shannon_entropy
from .prompts import offer_clipboard, offer_save

# ═══════════════════════════════════════════════════════════════
# MODULE 7 — PASSWORD TOOLS
# ═══════════════════════════════════════════════════════════════

_COMMON_PATTERNS = [
    r"(?:password|passwd|pass|pwd)",
    r"(?:123456|111111|000000|123123)",
    r"(?:qwerty|azerty|dvorak)",
    r"(?:abc123|letmein|admin|root|iloveyou|welcome|monkey|dragon)",
    r"(?:sunshine|master|superman|batman)",
]

def _pw_strength(pwd: str) -> Tuple[int, str, str, List[str], List[str]]:
    score = 0; issues: list = []; bonuses: list = []
    L = len(pwd)
    thresholds = [(8, 1, "≥ 8 chars"), (12, 1, "≥ 12 chars"), (16, 1, "≥ 16 chars"), (20, 1, "≥ 20 chars")]
    for t, pts, label in thresholds:
        if L >= t:
            score += pts; bonuses.append(label)
    if L < 8:
        issues.append("Too short (< 8 chars)")
    for pat, pts, label, miss in [
        (r"[A-Z]", 1, "Has uppercase", "No uppercase letters"),
        (r"[a-z]", 1, "Has lowercase", "No lowercase letters"),
        (r"\d",    1, "Has digits",    "No digits"),
    ]:
        if re.search(pat, pwd):
            score += pts; bonuses.append(label)
        else:
            issues.append(miss)
    special = r"[!@#$%^&*()_+=\[\]{};:\"\\|,.<>/?`~\-]"
    if re.search(special, pwd):
        score += 2; bonuses.append("Has special characters")
    else:
        issues.append("No special characters")
    if not re.search(r"(.)\1{2,}", pwd):
        score += 1; bonuses.append("No long repeated sequences")
    else:
        issues.append("Has repeated character sequences")
    for pat in _COMMON_PATTERNS:
        if re.search(pat, pwd.lower()):
            score -= 3; issues.append("Contains common/dictionary pattern"); break
    # penalise sequential
    seqs = ["abcdefghijklmnopqrstuvwxyz", "0123456789", "qwertyuiop", "asdfghjkl", "zxcvbnm"]
    for seq in seqs:
        for i in range(len(seq) - 2):
            if seq[i:i+3] in pwd.lower():
                score -= 1; issues.append("Contains keyboard/sequential pattern"); break
    score = max(0, min(score, 12))
    if score >= 10: grade, clr = "EXCELLENT", C.GREEN + C.BOLD
    elif score >= 8: grade, clr = "STRONG",    C.GREEN
    elif score >= 6: grade, clr = "FAIR",      C.YELLOW
    elif score >= 4: grade, clr = "WEAK",      C.ORANGE
    else:            grade, clr = "VERY WEAK", C.RED + C.BOLD
    return score, grade, clr, bonuses, issues

def module_password() -> None:
    print_header("Password Tools")
    section("Mode")
    print(color("  [1]", C.GREEN) + color("  Strength Analyzer     ", C.WHITE) + color("─ score and grade", C.DIM))
    print(color("  [2]", C.GREEN) + color("  Password Generator    ", C.WHITE) + color("─ cryptographically secure", C.DIM))
    print(color("  [3]", C.GREEN) + color("  Passphrase Generator  ", C.WHITE) + color("─ diceware-style words", C.DIM))
    print(color("  [4]", C.GREEN) + color("  PBKDF2 Hash           ", C.WHITE) + color("─ salted password hash", C.DIM))
    print(color("  [5]", C.GREEN) + color("  Batch Analyze         ", C.WHITE) + color("─ score many passwords", C.DIM))
    print()
    ch = input(color("  [»] Choose: ", C.CYAN)).strip()

    if ch == "1":
        try:
            pwd = getpass.getpass(color("  [»] Password (hidden input): ", C.CYAN))
        except Exception:
            pwd = input(color("  [»] Password: ", C.CYAN))
        if not pwd:
            err("No password entered."); return
        score, grade, clr, bonuses, issues = _pw_strength(pwd)
        ent = shannon_entropy(pwd.encode())
        # crack time estimate (very rough)
        keyspace = (
            (26 if re.search(r"[a-z]", pwd) else 0) +
            (26 if re.search(r"[A-Z]", pwd) else 0) +
            (10 if re.search(r"\d", pwd) else 0) +
            (32 if re.search(r"[!@#$%^&*]", pwd) else 0)
        )
        combos = keyspace ** len(pwd) if keyspace > 0 else 1
        rate   = 1e12  # 1 trillion guesses/sec (GPU cracking)
        secs   = combos / rate
        if secs < 60:
            crack_est = f"< {secs:.1f} seconds"
        elif secs < 3600:
            crack_est = f"~ {secs/60:.1f} minutes"
        elif secs < 86400:
            crack_est = f"~ {secs/3600:.1f} hours"
        elif secs < 3.15e7:
            crack_est = f"~ {secs/86400:.1f} days"
        elif secs < 3.15e9:
            crack_est = f"~ {secs/3.15e7:.1f} years"
        else:
            crack_est = f"~ {secs/3.15e9:.2e} centuries"
        section("Strength Result")
        filled = int(score / 12 * 20)
        bar = color("█" * filled, clr) + color("░" * (20 - filled), C.DIM)
        print(f"    {color('Score  :', C.CYAN)} {color(f'{score}/12', clr+C.BOLD)}  {bar}")
        print(f"    {color('Grade  :', C.CYAN)} {color(grade, clr+C.BOLD)}")
        print(f"    {color('Length :', C.CYAN)} {color(str(len(pwd)), C.WHITE)} chars")
        print(f"    {color('Entropy:', C.CYAN)} {color(f'{ent:.2f} bpb', C.WHITE)}")
        print(f"    {color('Crack  :', C.CYAN)} {color(crack_est, C.YELLOW)} @ 1T guesses/s")
        if bonuses:
            section("Strengths")
            for b in bonuses:
                print(f"    {color('[✔]', C.GREEN)} {color(b, C.WHITE)}")
        if issues:
            section("Issues")
            for i_ in issues:
                print(f"    {color('[✘]', C.RED)} {color(i_, C.WHITE)}")
        log_result("Password Strength", f"len={len(pwd)}", f"score={score}/12 {grade}")

    elif ch == "2":
        L_r = input(color("  [»] Length [default 20]: ", C.CYAN)).strip()
        L   = int(L_r) if L_r.isdigit() else 20
        L   = max(4, min(L, 512))
        N_r = input(color("  [»] Count  [default  5]: ", C.CYAN)).strip()
        N   = int(N_r) if N_r.isdigit() else 5
        N   = max(1, min(N, 200))
        print()
        u_up = input(color("  [»] Uppercase? [Y/n]: ", C.CYAN)).strip().lower() != "n"
        u_lo = input(color("  [»] Lowercase? [Y/n]: ", C.CYAN)).strip().lower() != "n"
        u_di = input(color("  [»] Digits?    [Y/n]: ", C.CYAN)).strip().lower() != "n"
        u_sp = input(color("  [»] Symbols?   [Y/n]: ", C.CYAN)).strip().lower() != "n"
        charset = ""
        if u_up: charset += string.ascii_uppercase
        if u_lo: charset += string.ascii_lowercase
        if u_di: charset += string.digits
        if u_sp: charset += "!@#$%^&*()_+-=[]{}|;:,.<>?"
        if not charset:
            err("No character set selected."); return
        section(f"Generated Passwords ({N})")
        passwords = []
        for i in range(N):
            required = []
            if u_up: required.append(_secrets.choice(string.ascii_uppercase))
            if u_lo: required.append(_secrets.choice(string.ascii_lowercase))
            if u_di: required.append(_secrets.choice(string.digits))
            if u_sp: required.append(_secrets.choice("!@#$%^&*()_+-=[]{}|;:,.<>?"))
            rest = [_secrets.choice(charset) for _ in range(L - len(required))]
            combined = required + rest
            for j in range(len(combined) - 1, 0, -1):
                k_ = _secrets.randbelow(j + 1)
                combined[j], combined[k_] = combined[k_], combined[j]
            p = "".join(combined)
            passwords.append(p)
            ent = shannon_entropy(p.encode())
            e_clr = C.GREEN if ent > 4 else C.YELLOW
            sc, gr, gc, _, _ = _pw_strength(p)
            print(f"  {color(str(i+1)+'.', C.DIM):<4} {color(p, C.WHITE+C.BOLD)}  "
                  f"{color(f'H={ent:.2f}', e_clr)}  {color(gr, gc)}")
        log_result("Password Generate", f"len={L}", f"{N} passwords")
        print(); offer_save("\n".join(passwords), "passwords.txt"); offer_clipboard(passwords[0])

    elif ch == "3":
        # Built-in EFF-style short wordlist (first 200 words for offline use)
        _WORDS = [
            "apple","brave","cable","dance","eagle","flame","grape","haven","ivory","joker",
            "kneel","lunar","maple","noble","ocean","proud","quiet","river","stone","tiger",
            "ultra","vapor","wheel","xenon","yacht","zebra","amber","bloom","cloud","delta",
            "ember","frost","gleam","honey","inlet","jewel","karma","lemon","mouse","night",
            "olive","pearl","quest","raven","solar","trust","unity","vivid","waltz","xerox",
            "yield","zonal","arena","blaze","creek","dunes","elfin","fjord","gleam","haste",
            "icing","jelly","knack","lapis","mango","nymph","ozone","plaza","quake","relay",
            "sigma","thorn","umbra","vista","windy","xylem","yearn","zephyr","acorn","birch",
            "cedar","daisy","elder","feral","guava","hazel","indigo","junco","kelp","lilac",
            "myrrh","nettle","onyx","poplar","quail","resin","sedge","talon","umber","vetch",
            "willow","xeric","yarrow","zinnia","agate","basil","cobalt","dingo","elbow","finch",
            "garnet","hyena","iris","jackal","kiwi","llama","moose","newt","otter","panda",
            "quartz","robin","snail","tapir","urial","viper","weasel","xenops","yak","zorilla",
            "aloft","brine","crisp","dross","epoch","frisk","glint","heist","irony","jiffy",
            "knave","lusty","mirth","notch","orbit","plumb","quirk","relic","stiff","tryst",
            "ulcer","verge","wrath","xylem","yowl","zesty","allay","brash","clasp","debut",
            "eclat","flash","gloom","harsh","ingot","joust","kudos","latch","maxim","naive",
            "optic","prism","quota","redux","scrub","thane","unwed","vivid","whisk","xmas",
        ]
        n_r = input(color("  [»] Words per passphrase [default 5]: ", C.CYAN)).strip()
        n_w = int(n_r) if n_r.isdigit() else 5
        n_w = max(3, min(n_w, 12))
        sep_r = input(color("  [»] Separator [default -]: ", C.CYAN)).strip() or "-"
        count_r = input(color("  [»] Count [default 5]: ", C.CYAN)).strip()
        count   = int(count_r) if count_r.isdigit() else 5
        section(f"Passphrases ({count})")
        pps = []
        for i in range(count):
            words = [_secrets.choice(_WORDS) for _ in range(n_w)]
            pp = sep_r.join(words)
            pps.append(pp)
            ent = shannon_entropy(pp.encode())
            print(f"  {color(str(i+1)+'.', C.DIM):<4} {color(pp, C.WHITE+C.BOLD)}  {color(f'H={ent:.2f}', C.GREEN)}")
        log_result("Passphrase Generate", f"words={n_w}", f"{count} passphrases")
        print(); offer_save("\n".join(pps), "passphrases.txt"); offer_clipboard(pps[0])

    elif ch == "4":
        try:
            pwd = getpass.getpass(color("  [»] Password (hidden): ", C.CYAN))
        except Exception:
            pwd = input(color("  [»] Password: ", C.CYAN))
        if not pwd:
            err("No password entered."); return
        alg_r = input(color("  [»] Algorithm [sha256/sha512, default sha256]: ", C.CYAN)).strip().lower()
        alg   = "sha512" if "512" in alg_r else "sha256"
        iter_r = input(color("  [»] Iterations [default 600000]: ", C.CYAN)).strip()
        iters  = int(iter_r) if iter_r.isdigit() else 600_000
        iters  = max(10_000, min(iters, 2_000_000))
        salt   = os.urandom(32)
        info(f"PBKDF2-{alg.upper()}, {iters:,} iterations…")
        t0  = time.time()
        key = hashlib.pbkdf2_hmac(alg, pwd.encode("utf-8"), salt, iters)
        elapsed = time.time() - t0
        salt_hex = salt.hex(); key_hex = key.hex()
        full = f"pbkdf2:{alg}:{iters}${salt_hex}${key_hex}"
        section("Result")
        print(f"    {color('Salt  :', C.CYAN)} {color(salt_hex, C.DIM)}")
        print(f"    {color('Key   :', C.CYAN)} {color(key_hex, C.WHITE)}")
        print(f"    {color('Full  :', C.CYAN)} {color(full, C.YELLOW)}")
        print(f"    {color('Time  :', C.CYAN)} {color(f'{elapsed*1000:.1f}ms', C.DIM)}")
        log_result("Password Hash", "***", full[:40])
        print(); offer_save(full, "password_hash.txt"); offer_clipboard(full)

    elif ch == "5":
        print(color("  [*] Enter passwords (one per line, blank to finish):", C.DIM))
        pwds = []
        while True:
            p_r = input(color("  │  ", C.DIM))
            if not p_r:
                break
            pwds.append(p_r)
        if not pwds:
            return
        section("Batch Analysis")
        rows_ = []
        for p in pwds:
            sc, gr, _, _, _ = _pw_strength(p)
            ent = shannon_entropy(p.encode())
            rows_.append([p[:30] + ("…" if len(p) > 30 else ""), f"{len(p)}", f"{sc}/12", gr, f"{ent:.2f}"])
        table(["Password", "Len", "Score", "Grade", "Entropy"],
              rows_, [C.WHITE, C.DIM, C.YELLOW, C.CYAN, C.DIM])
        log_result("Password Batch", f"{len(pwds)} passwords", "")
    else:
        err("Invalid choice.")

