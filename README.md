<h1 align="center">🦉 OAlchemy</h1>

<p align="center"><b>Data Processor</b><br/>
Reveal · Hash · Encode · Analyze · Transform · Cipher · Regex · Diff · Format</p>

<p align="center">
  <img src="https://img.shields.io/badge/Platform-Linux-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/Category-OCore-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/License-GPL--3.0--only-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/Python-3.8%2B-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/OwlSec-Toolkit-0a0a0a?style=flat-square&labelColor=b30000"/>
  <img src="https://img.shields.io/badge/Version-2.0.0-0a0a0a?style=flat-square&labelColor=b30000"/>
</p>

<p align="center">
  <a href="https://github.com/owlsecx/OAlchemy/releases/tag/v2.0.0"><b>⬇️ Download v2.0.0</b></a> ·
  <a href="https://owlsec.org"><b>owlsec.org</b></a>
</p>

---

> ⚠️ **AUTHORISED USE ONLY** — Use only on systems you own or have explicit written permission to test. Unauthorised use is illegal.

---

## 📌 Overview

> 🔓 **OAlchemy is fully open source.** The complete source code is published in this
> repository under the GNU GPL-3.0. Nothing is hidden: read it, build it, audit it.

OAlchemy is a terminal toolkit for the small data jobs that come up all the time
in security work. Paste an unknown string and **Reveal** tells you what it is
(JSON, JWT, URL, hex, Base64, Base32, Morse, binary, escapes …) and unwraps one
layer. From there you can hash it, encode or decode it, analyse it, transform
it, run a classical cipher over it, convert bases or formats, diff it or build
a wordlist from it. It runs as an interactive menu, or non-interactively from
the command line for scripts and pipes.

---

## 💭 Why I built this

I kept reaching for a different website or a throwaway script every time I had
to figure out what a string was, decode it, hash it or compare two outputs. I
wanted those jobs in one tool that runs in the terminal, works offline and
doesn't send my data anywhere. That is OAlchemy.

— Khaled.s.Haddad

---

## ✨ Features

- **Reveal** — identify unknown input and unwrap one layer (JSON, JWT, URL,
  email, CIDR, IPv4, Unicode escapes, URL encoding, binary, Morse, hex,
  Base64, Base32)
- **Hash** — MD5, SHA-1, SHA-2, SHA-3, BLAKE2, CRC-32, Adler-32 and
  HMAC-SHA256, or all at once
- **Encode / Decode** — Base64 / Base64-URL / Base32 / Base85, hex, URL,
  ROT13, binary, HTML entities, Morse, Punycode, Unicode escapes
- **Text analysis** — Shannon entropy, character stats, pattern extraction
  (emails, URLs, IPs), readability
- **Text transform** — case changes, sorting, dedupe, trimming, wrapping,
  find & replace, regex filter, Caesar, Vigenère, XOR
- **File integrity** — hash a file, verify against a known hash, compare two
  files, build and verify a SHA-256 directory manifest
- **JSON tools** — pretty / minify / validate, deep keys, flatten, JSON → CSV,
  diff, merge, sort keys, path query
- **Password tools** — strength analysis, secure generator, passphrases,
  PBKDF2 hashing, batch analysis
- **Cipher tools** — Caesar, Vigenère, Atbash, ROT-N, XOR, Bacon, Rail Fence,
  Base64, and AES-256-CBC when `pycryptodome` is installed
- **Base converter** — any base from 2 to 36
- **Regex playground** — find all, match, replace, split, group extraction
- **Diff & compare** — unified, side-by-side, character-level, stats
- **Format converter** — JSON ↔ CSV, JSON ↔ XML, CSV → XML, JSON → TOML,
  basic JSON ↔ YAML
- **Wordlist generator** — permutations, combinations, char-set products,
  leet and case mutations, prefixes / suffixes, masks
- **Network utilities** — DNS and reverse DNS lookup, CIDR calculator, IP
  classification, URL parser, IP extraction
- Save any result to a file or copy it to the clipboard; operation history
  and settings are kept in your home directory
- **HMAC with every hash** — `--hash sha512 --hmac KEY`; the key is text, `hex:6b6579` gives its bytes
- **Full International Morse** including punctuation

---

## ⚙️ Requirements

- **Linux**
- Prebuilt binary: nothing else needed
- From source: Python 3.8+, standard library only
- Optional for AES-256-CBC in Cipher Tools: `pycryptodome`
- Optional for "copy to clipboard": `xclip`, `xsel` or `wl-copy`

---

## 📥 Install / Download

**Prebuilt Linux x86-64 binary** — download `OAlchemy` from the
[v2.0.0 release](https://github.com/owlsecx/OAlchemy/releases/tag/v2.0.0):

```bash
chmod +x OAlchemy
./OAlchemy --help
```

**From source:**

```bash
git clone https://github.com/owlsecx/OAlchemy.git
cd OAlchemy
pip install .          # installs the `OAlchemy` command
# or run it without installing:
python3 -m oalchemy --help
```

---

## 🚀 Usage

```bash
OAlchemy                                      # interactive menu
OAlchemy "aGVsbG8gd29ybGQ=" --reveal          # what is this? unwrap one layer
OAlchemy --reveal --file unknown.txt
echo 'hello' | OAlchemy --hash sha256
OAlchemy --hash sha256 --file /etc/hostname
OAlchemy "hello" --hash all
OAlchemy "hello" --hash sha256 --hmac 6b6579   # HMAC-SHA256, key in hex
OAlchemy "hello" --encode b64
echo 'aGVsbG8=' | OAlchemy --decode b64
OAlchemy --entropy --file data.bin
OAlchemy --analyze --file document.txt
OAlchemy --base --from 10 --to 16 255
OAlchemy "Hello, World" --caesar 3
OAlchemy "hello" --xor 2a
OAlchemy "a1b22c333" --regex '\d+' --replace '#'
OAlchemy --json-pretty --file data.json
OAlchemy --version
```

`--encode` and `--decode` take `b64`, `b32`, `b85`, `hex`, `url`, `bin`,
`rot13` or `morse`.

Settings are stored in `~/.oalchemy.json` and history in
`~/.oalchemy_history.json`.

---

## 🗂️ Project layout

```
oalchemy/
  cli.py             command line
  menu.py            interactive menu
  ui.py              colours and terminal output
  prompts.py         input, save and clipboard helpers
  config.py          settings and history log
  reveal.py          identify and unwrap
  hashing.py         hashes and HMAC
  encode.py          encoders / decoders
  analyze.py         text analysis
  transform.py       text transforms
  file_integrity.py  file hashing and manifests
  json_tools.py      JSON tools
  password.py        password tools
  cipher.py          classical ciphers and AES
  baseconv.py        base converter
  regex.py           regex playground
  diff.py            diff and compare
  formats.py         format converter
  wordlist.py        wordlist generator
  network.py         network utilities
  settings.py        settings screen
  help.py            help screen
```

---

## 🔍 Transparency

OAlchemy is fully open source: the complete code is in this repository, so you can read exactly what it does.
**No telemetry, no analytics, no licence check-in.** The only network calls are
the DNS and reverse DNS lookups in Network Utilities, and only when you run
them. Verify it yourself:

```bash
sudo strace -f -e trace=network ./OAlchemy --help   # watch every network call
firejail --net=none ./OAlchemy --help               # run with no network at all
```

Release signing, GPL compliance and vulnerability reporting:
[**TRUST.md**](https://github.com/owlsecx/owl-os/blob/main/TRUST.md)

---

## 🤝 Feedback and security

Report suspected vulnerabilities privately to **team@owlsec.org**. See the [security policy](https://github.com/owlsecx/owl-os/blob/main/SECURITY.md).

For non-security bugs and suggestions, [open an issue](https://github.com/owlsecx/OAlchemy/issues). Pull requests are welcome.

---

## 📦 Part of OwlSec Toolkit

This tool is part of the [OwlSec collection](https://github.com/owlsecx/owl-os#tools) of 313 open-source tools. [Owl OS 1.0 Security Core](https://owlsec.org) includes 275+ original tools and 100+ industry-standard tools.

🔗 [owlsec.org](https://owlsec.org)

---

## ©️ License

© 2026 Khaled.s.Haddad / Owlsec LLC

Released under the [GNU General Public License v3.0 only](LICENSE) (SPDX: `GPL-3.0-only`).
