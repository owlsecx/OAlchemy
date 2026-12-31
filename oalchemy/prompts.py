from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Dict, Optional, Tuple

from .ui import C, color, err, info, ok, section, warn
from .config import CONFIG

# ═══════════════════════════════════════════════════════════════
# INPUT / OUTPUT HELPERS
# ═══════════════════════════════════════════════════════════════

def get_text_input(prompt: str = "  [*] Type/paste text. Blank line to finish.") -> str:
    print(color(prompt, C.DIM))
    lines: list = []
    while True:
        try:
            line = input(color("  │  ", C.DIM))
            if line == "":
                if lines:
                    break
                print(color("  [!] Input required.", C.ORANGE))
            else:
                lines.append(line)
        except EOFError:
            break
    return "\n".join(lines)

def get_file_input() -> Tuple[Optional[str], Optional[bytes]]:
    path_r = input(color("  [»] File path: ", C.CYAN)).strip().strip("'\"")
    p = Path(path_r).expanduser()
    if not p.exists():
        err(f"Not found: {path_r}"); return None, None
    if not p.is_file():
        err(f"Not a file: {path_r}"); return None, None
    try:
        data = p.read_bytes()
        text = data.decode("utf-8", errors="replace")
        ok(f"Loaded {len(data):,} bytes from {color(p.name, C.CYAN)}")
        return text, data
    except Exception as e:
        err(f"Read error: {e}"); return None, None

def choose_input(allow_binary: bool = True) -> Tuple[Optional[str], Optional[bytes]]:
    print()
    print(color("  [1]", C.GREEN) + color("  Type / paste text", C.WHITE))
    print(color("  [2]", C.GREEN) + color("  Load from file", C.WHITE))
    if not sys.stdin.isatty():
        print(color("  [S]", C.BLUE)  + color("  Pipe / stdin", C.WHITE))
    print()
    ch = input(color("  [»] Input source [1/2]: ", C.CYAN)).strip().upper()
    if ch == "S" and not sys.stdin.isatty():
        data = sys.stdin.buffer.read()
        text = data.decode("utf-8", errors="replace")
        ok(f"Read {len(data):,} bytes from stdin")
        return text, data
    if ch == "2":
        return get_file_input()
    text = get_text_input()
    if not text:
        return None, None
    return text, text.encode("utf-8")

def display_result(label: str, result: str, truncate: Optional[int] = None) -> None:
    limit = truncate or int(CONFIG.get("truncate_output", 3000))
    section(f"Result — {label}")
    r = str(result)
    lines = (r[:limit] if len(r) > limit else r).split("\n")
    for line in lines:
        print(color("  │  ", C.DIM) + color(line, C.WHITE))
    if len(r) > limit:
        print(color(f"  │  … [{len(r) - limit:,} more characters]", C.DIM))

def offer_save(result: str | bytes, default_name: str) -> None:
    """Ask user where to save the result with full path control."""
    print()
    save_r = input(color("  [»] Save to file? [y/N]: ", C.YELLOW)).strip().lower()
    if save_r != "y":
        return

    # Show save options
    print()
    print(color("  ┌─ Save Location", C.YELLOW + C.BOLD))
    _sd = CONFIG.get("save_dir", str(Path.home()))
    _cwd = str(Path.cwd())
    _home = str(Path.home())
    print(f"  {color('[1]', C.GREEN)} {color('Default directory', C.WHITE)}  "
          + color(f"({_sd})", C.DIM))
    print(f"  {color('[2]', C.GREEN)} {color('Current directory', C.WHITE)}  "
          + color(f"({_cwd})", C.DIM))
    print(f"  {color('[3]', C.GREEN)} {color('Home directory', C.WHITE)}     "
          + color(f"({_home})", C.DIM))
    print(f"  {color('[4]', C.GREEN)} {color('Custom path', C.WHITE)}        "
          + color("(enter full path)", C.DIM))
    print()

    loc_ch = input(color("  [»] Choose location [1]: ", C.CYAN)).strip() or "1"

    if loc_ch == "1":
        base_dir = Path(CONFIG.get("save_dir", str(Path.home())))
    elif loc_ch == "2":
        base_dir = Path.cwd()
    elif loc_ch == "3":
        base_dir = Path.home()
    elif loc_ch == "4":
        custom = input(color("  [»] Full save path (file or directory): ", C.CYAN)).strip().strip("'\"")
        if not custom:
            err("No path entered."); return
        custom_p = Path(custom).expanduser()
        # If they gave a directory, we'll put default_name inside it
        if custom_p.suffix == "" and not custom_p.exists():
            # Ambiguous — treat as directory
            base_dir = custom_p
        elif custom_p.suffix:
            # They gave a full filename — use it directly
            target = custom_p
            try:
                target.parent.mkdir(parents=True, exist_ok=True)
                if isinstance(result, (bytes, bytearray)):
                    target.write_bytes(result)
                else:
                    target.write_text(str(result), encoding="utf-8")
                ok(f"Saved → {color(str(target), C.CYAN)}")
                info(f"Size: {target.stat().st_size:,} bytes")
            except PermissionError:
                err(f"Permission denied: {target}")
            except Exception as e:
                err(f"Save failed: {e}")
            return
        else:
            base_dir = custom_p
    else:
        warn("Invalid choice — using default directory.")
        base_dir = Path(CONFIG.get("save_dir", str(Path.home())))

    # Ask for filename
    fname_r = input(color(f"  [»] Filename [{default_name}]: ", C.CYAN)).strip()
    fname   = fname_r if fname_r else default_name
    target  = base_dir / fname

    # Warn if file exists
    if target.exists():
        ow = input(color(f"  [!] File exists: {target}. Overwrite? [y/N]: ", C.ORANGE)).strip().lower()
        if ow != "y":
            info("Save cancelled.")
            return

    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(result, (bytes, bytearray)):
            target.write_bytes(result)
        else:
            target.write_text(str(result), encoding="utf-8")
        ok(f"Saved → {color(str(target.resolve()), C.CYAN)}")
        info(f"Size: {target.stat().st_size:,} bytes")
    except PermissionError:
        err(f"Permission denied: {target}")
    except OSError as e:
        err(f"OS error saving file: {e}")
    except Exception as e:
        err(f"Save failed: {e}")

def offer_clipboard(result: str | bytes) -> None:
    if not CONFIG.get("clipboard", True):
        return
    cp = input(color("  [»] Copy to clipboard? [y/N]: ", C.YELLOW)).strip().lower()
    if cp != "y":
        return
    text = result if isinstance(result, str) else result.decode("utf-8", errors="replace")
    try:
        if sys.platform == "darwin":
            subprocess.run("pbcopy", input=text.encode(), check=True,
                           capture_output=True, timeout=5)
        elif sys.platform.startswith("linux"):
            try:
                subprocess.run(
                    ["xclip", "-selection", "clipboard"],
                    input=text.encode(), check=True, capture_output=True, timeout=5
                )
            except (FileNotFoundError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
                try:
                    subprocess.run(
                        ["xsel", "--clipboard", "--input"],
                        input=text.encode(), check=True, capture_output=True, timeout=5
                    )
                except (FileNotFoundError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
                    subprocess.run(
                        ["wl-copy"],
                        input=text.encode(), check=True, capture_output=True, timeout=5
                    )
        elif sys.platform == "win32":
            subprocess.run("clip", input=text.encode("utf-16-le"),
                           check=True, shell=True, capture_output=True, timeout=5)
        ok("Copied to clipboard.")
    except subprocess.TimeoutExpired:
        err("Clipboard timed out.")
    except Exception as e:
        err(f"Clipboard unavailable: {e}")

def menu_choice(options: Dict[str, str], prompt: str = "Choose") -> Optional[str]:
    """Display a numbered menu and return the key chosen."""
    for k, v in options.items():
        print(f"  {color('['+k+']', C.GREEN)}  {color(v, C.WHITE)}")
    print()
    ch = input(color(f"  [»] {prompt}: ", C.CYAN)).strip().upper()
    if ch not in options:
        err("Invalid choice."); return None
    return ch

