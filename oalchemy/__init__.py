# ============================================================
#                    OAlchemy — Data Processor
#       Hash | Encode | Reveal | Analyze | Transform | File
#        Cipher | BaseConv | Regex | Diff | Format | Wordlist
#
#   Author  : khaled.s.haddad
#   Website : owlsec.org
#   Version : 1.2.1  — Professional Edition
#   License : GPL-3.0
#   Python  : 3.8+
#
#   Changelog v1.1.0
#   ─────────────────────────────────────────────────────────
#   [FIX]  All imports moved to top-level (base64, secrets,
#          threading, getpass, subprocess, traceback, re)
#   [FIX]  _NO_COLOR: correct bool type, no silent str→bool
#   [FIX]  table(): ANSI-aware column widths via _strip_ansi
#   [FIX]  show_help(): ANSI-aware box padding (no overflow)
#   [FIX]  _hash_single(): HMAC no longer uses insecure
#          fallback key — warns user if key is empty
#   [FIX]  _to_decimal(): prefix detection (0B/0O) now
#          correctly overrides base before parsing loop;
#          invalid chars raise ValueError with clear message
#   [FIX]  _json_diff(): type comparison uses 'is not'
#   [FIX]  offer_clipboard(): all subprocess calls now have
#          timeout=5 and handle TimeoutExpired
#   [FIX]  module_cipher AES: removed inline 'import hashlib'
#   [FIX]  module_password: removed inline 'import getpass'
#   [FIX]  module_format YAML: removed inline 'import re'
#   [FIX]  module_settings: save_dir now creates directory
#          and shows resolved absolute path
#   [NEW]  offer_save(): full interactive save-location
#          chooser — Default dir / CWD / Home / Custom path
#          with overwrite confirmation and file-size report
#   [NEW]  _strip_ansi() helper for visible-length calculations
#
#   Changelog v1.1.1
#   ─────────────────────────────────────────────────────────
#   [FIX]  Morse period and comma use ITU codes
#   [FIX]  Shannon entropy of a repeated byte is 0, not -0
#   [FIX]  Leet wordlist stops at the entry cap
#   [FIX]  Cipher mode 8 is labelled Base64, not steganography
#   [FIX]  Desktop launcher no longer asks for root
#
#   Changelog v1.2.0
#   ─────────────────────────────────────────────────────────
#   [NEW]  Reveal: identify unknown input and unwrap one layer
#          (JSON, JWT, URL, hex, Base64, Morse, binary, escapes)
#
#   Changelog v1.2.1
#   ─────────────────────────────────────────────────────────
#   [FIX]  CLI: flags with no input on a terminal show help
#          instead of crashing
#   [FIX]  CLI: --hmac with --hash sha256 computes HMAC-SHA256
#   [FIX]  CLI: invalid --regex pattern prints a clean error
#   [FIX]  CLI: non-integer --caesar shift prints a clean error
# ============================================================

__version__ = "1.2.1"
__author__  = "khaled.s.haddad"
__website__ = "owlsec.org"
