from __future__ import annotations

import re
import socket
import struct
import urllib.parse
from typing import Dict

from .ui import C, color, err, info, print_header, section, table, warn
from .config import log_result
from .prompts import choose_input

# ═══════════════════════════════════════════════════════════════
# MODULE 14 — NETWORK UTILITIES
# ═══════════════════════════════════════════════════════════════

def _is_private_ip(ip: str) -> bool:
    try:
        parts = list(map(int, ip.split(".")))
        if len(parts) != 4 or any(p < 0 or p > 255 for p in parts):
            return False
        # RFC 1918
        if parts[0] == 10:
            return True
        if parts[0] == 172 and 16 <= parts[1] <= 31:
            return True
        if parts[0] == 192 and parts[1] == 168:
            return True
        if parts[0] == 127:
            return True  # loopback
        if parts[0] == 169 and parts[1] == 254:
            return True  # link-local
        return False
    except Exception:
        return False

def _cidr_info(cidr: str) -> Dict[str, str]:
    ip_part, prefix_r = cidr.split("/")
    prefix = int(prefix_r)
    if not (0 <= prefix <= 32):
        raise ValueError("Prefix must be 0-32")
    parts = list(map(int, ip_part.split(".")))
    ip_int = struct.unpack("!I", bytes(parts))[0]
    mask_int = (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF
    net_int  = ip_int & mask_int
    bcast_int = net_int | (~mask_int & 0xFFFFFFFF)
    def int_to_ip(n: int) -> str:
        return ".".join(str((n >> (24 - i*8)) & 0xFF) for i in range(4))
    return {
        "Network":    int_to_ip(net_int),
        "Broadcast":  int_to_ip(bcast_int),
        "Netmask":    int_to_ip(mask_int),
        "First Host": int_to_ip(net_int + 1) if prefix < 31 else int_to_ip(net_int),
        "Last Host":  int_to_ip(bcast_int - 1) if prefix < 31 else int_to_ip(bcast_int),
        "Hosts":      str(max(2 ** (32 - prefix) - 2, 0)),
        "Prefix":     f"/{prefix}",
    }

def module_network() -> None:
    print_header("Network Utilities — Offline Analysis")
    section("Mode")
    NMODES: Dict[str, str] = {
        "1": "DNS Resolve hostname",
        "2": "Reverse DNS (PTR lookup)",
        "3": "CIDR / Subnet calculator",
        "4": "IP classification (private/public/loopback)",
        "5": "URL parser & analyzer",
        "6": "Extract IPs from text",
    }
    for k, v in NMODES.items():
        print(f"  {color('['+k+']', C.GREEN)}  {color(v, C.WHITE)}")
    print()
    ch = input(color("  [»] Choose: ", C.CYAN)).strip()

    if ch == "1":
        host = input(color("  [»] Hostname: ", C.CYAN)).strip()
        try:
            results = socket.getaddrinfo(host, None)
            ips = list(dict.fromkeys(r[4][0] for r in results))
            section(f"DNS Resolution — {host}")
            for ip in ips:
                priv = color(" (private)", C.YELLOW) if _is_private_ip(ip) else ""
                print(f"    {color('»', C.DIM)} {color(ip, C.WHITE)}{priv}")
            log_result("DNS Resolve", host, ", ".join(ips))
        except socket.gaierror as e:
            err(f"Resolution failed: {e}")

    elif ch == "2":
        ip = input(color("  [»] IP address: ", C.CYAN)).strip()
        try:
            host_ = socket.gethostbyaddr(ip)
            section(f"Reverse DNS — {ip}")
            print(f"    {color('Hostname :', C.CYAN)} {color(host_[0], C.WHITE)}")
            if host_[1]:
                print(f"    {color('Aliases  :', C.CYAN)} {color(', '.join(host_[1]), C.DIM)}")
            log_result("Reverse DNS", ip, host_[0])
        except socket.herror as e:
            err(f"Reverse lookup failed: {e}")

    elif ch == "3":
        cidr_r = input(color("  [»] CIDR notation (e.g. 192.168.1.0/24): ", C.CYAN)).strip()
        try:
            info_ = _cidr_info(cidr_r)
            section(f"Subnet Info — {cidr_r}")
            table(["Property", "Value"], list(info_.items()), [C.CYAN, C.WHITE])
            log_result("CIDR Calc", cidr_r, info_["Network"])
        except Exception as e:
            err(f"Invalid CIDR: {e}")

    elif ch == "4":
        ips_r = input(color("  [»] IP addresses (space or comma separated): ", C.CYAN)).strip()
        ips   = re.findall(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", ips_r)
        if not ips:
            err("No valid IPs found."); return
        section("IP Classification")
        rows_ = []
        for ip in ips:
            parts = ip.split(".")
            try:
                vals = [int(p) for p in parts]
                valid = all(0 <= v <= 255 for v in vals)
            except ValueError:
                valid = False
            if not valid:
                rows_.append([ip, "Invalid", "-", "-"])
                continue
            first = int(parts[0])
            if ip.startswith("127."): cls_ = "Loopback"
            elif ip.startswith("169.254."): cls_ = "Link-Local"
            elif _is_private_ip(ip): cls_ = "Private"
            elif ip.startswith("224.") or (224 <= first <= 239): cls_ = "Multicast"
            elif ip == "255.255.255.255": cls_ = "Broadcast"
            else: cls_ = "Public"
            scope = "Private" if cls_ in ("Private","Loopback","Link-Local") else "Public"
            rows_.append([ip, cls_, scope, "✔" if valid else "✘"])
        table(["IP", "Type", "Scope", "Valid"], rows_, [C.WHITE, C.CYAN, C.YELLOW, C.GREEN])
        log_result("IP Classify", ips_r, f"{len(ips)} IPs")

    elif ch == "5":
        url_r = input(color("  [»] URL: ", C.CYAN)).strip()
        parsed = urllib.parse.urlparse(url_r)
        qs     = urllib.parse.parse_qs(parsed.query)
        section("URL Analysis")
        table(
            ["Component", "Value"],
            [["Scheme",   parsed.scheme or "-"],
             ["Host",     parsed.hostname or "-"],
             ["Port",     str(parsed.port) if parsed.port else "default"],
             ["Path",     parsed.path or "/"],
             ["Query",    parsed.query or "-"],
             ["Fragment", parsed.fragment or "-"],
             ["Username", parsed.username or "-"],
             ],
            [C.CYAN, C.WHITE]
        )
        if qs:
            section("Query Parameters")
            for k_, vs in qs.items():
                print(f"    {color(k_, C.CYAN)} = {color(', '.join(vs), C.WHITE)}")
        # Detect potential issues
        if parsed.scheme not in ("http", "https", "ftp", ""):
            warn(f"Unusual scheme: {parsed.scheme}")
        if re.search(r"[<>\"']", url_r):
            warn("URL contains characters that may indicate XSS injection")
        encoded_parts = re.findall(r"%[0-9a-fA-F]{2}", url_r)
        if encoded_parts:
            decoded_url = urllib.parse.unquote(url_r)
            info(f"URL-decoded: {decoded_url}")
        log_result("URL Parse", url_r, parsed.hostname or "")

    elif ch == "6":
        text, _ = choose_input()
        if text is None:
            return
        ips4 = re.findall(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", text)
        ips6 = re.findall(
            r"\b(?:[0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}\b|"
            r"\b(?:[0-9a-fA-F]{1,4}:)*::[0-9a-fA-F:]*\b",
            text
        )
        section(f"IPv4 Addresses ({len(ips4)})")
        for ip in set(ips4):
            priv = color(" [private]", C.YELLOW) if _is_private_ip(ip) else color(" [public]", C.GREEN)
            print(f"    {color(ip, C.WHITE)}{priv}")
        if ips6:
            section(f"IPv6 Addresses ({len(ips6)})")
            for ip in set(ips6):
                print(f"    {color(ip, C.WHITE)}")
        if not ips4 and not ips6:
            warn("No IP addresses found.")
        log_result("IP Extract", text[:80], f"IPv4={len(ips4)} IPv6={len(ips6)}")
    else:
        err("Invalid choice.")

