#!/usr/bin/env python3
"""Concurrent TCP port & service checker with optional banner grabbing."""

import argparse
import socket
from concurrent.futures import ThreadPoolExecutor, as_completed

COMMON_PORTS = [
    21, 22, 23, 25, 53, 67, 69, 80, 110, 119, 123, 135, 139, 143, 161, 389,
    443, 445, 465, 514, 515, 587, 631, 636, 993, 995, 1433, 1521, 1723, 2049,
    2082, 2083, 2086, 2087, 2375, 2376, 3000, 3306, 3389, 4443, 5000, 5432,
    5601, 5672, 5900, 5985, 5986, 6379, 6443, 8000, 8008, 8080, 8081, 8443,
    8888, 9090, 9091, 9200, 9300, 9418, 10000, 11211, 15672, 27017, 51820,
]

PORT_NAMES = {
    21: "FTP", 22: "SSH", 23: "Telnet", 25: "SMTP", 53: "DNS", 67: "DHCP",
    80: "HTTP", 110: "POP3", 123: "NTP", 143: "IMAP", 161: "SNMP", 389: "LDAP",
    443: "HTTPS", 445: "SMB", 465: "SMTPS", 587: "SMTP Submission", 993: "IMAPS",
    995: "POP3S", 1433: "MSSQL", 1521: "Oracle DB", 1723: "PPTP VPN", 3306: "MySQL",
    3389: "RDP", 5432: "PostgreSQL", 5900: "VNC", 5985: "WinRM HTTP",
    5986: "WinRM HTTPS", 6379: "Redis", 8080: "HTTP-Proxy/Alt", 8443: "HTTPS-Alt",
    9090: "Prometheus", 9200: "Elasticsearch", 27017: "MongoDB", 51820: "WireGuard",
}


def parse_ports(spec: str):
    ports = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            start, end = int(a), int(b)
            if not (1 <= start <= end <= 65535):
                raise ValueError(f"Invalid port range: {part}")
            ports.update(range(start, end + 1))
        else:
            p = int(part)
            if not (1 <= p <= 65535):
                raise ValueError(f"Invalid port: {p}")
            ports.add(p)
    return sorted(ports)


def check_port(host: str, port: int, timeout: float, grab_banner: bool) -> dict:
    banner = ""
    try:
        with socket.create_connection((host, port), timeout=timeout) as sock:
            if grab_banner:
                sock.settimeout(timeout)
                if port in (80, 8080, 8000, 8888):
                    try:
                        sock.sendall(b"HEAD / HTTP/1.0\r\nHost: " + host.encode() + b"\r\n\r\n")
                    except OSError:
                        pass
                try:
                    raw = sock.recv(128)
                    banner = raw.decode("utf-8", errors="replace").strip().splitlines()[0] if raw else ""
                except (socket.timeout, OSError):
                    banner = ""
            return {"port": port, "open": True, "service": PORT_NAMES.get(port, "unknown"), "banner": banner}
    except (socket.timeout, OSError):
        return {"port": port, "open": False, "service": PORT_NAMES.get(port, "unknown"), "banner": ""}


def main() -> int:
    parser = argparse.ArgumentParser(description="Concurrent TCP port & service checker")
    parser.add_argument("host", help="Target IP address or hostname")
    parser.add_argument("-p", "--ports", help="Ports or ranges: 22,80,443,8000-8100 (default: common ports)")
    parser.add_argument("--timeout", type=float, default=1.0, help="Socket timeout in seconds (default: 1.0)")
    parser.add_argument("--workers", type=int, default=100, help="Concurrent threads (default: 100)")
    parser.add_argument("--banner", action="store_true", help="Attempt to read service banners")
    args = parser.parse_args()

    try:
        ports = parse_ports(args.ports) if args.ports else COMMON_PORTS
        ip = socket.gethostbyname(args.host)
    except ValueError as exc:
        parser.error(str(exc))
    except socket.gaierror:
        parser.error(f"Could not resolve host '{args.host}'")

    print(f"Scanning {len(ports)} TCP ports on {args.host} ({ip})...")
    open_results = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [pool.submit(check_port, ip, p, args.timeout, args.banner) for p in ports]
        for fut in as_completed(futures):
            res = fut.result()
            if res["open"]:
                open_results.append(res)

    open_results.sort(key=lambda r: r["port"])
    print(f"\n{'PORT':<8} {'SERVICE':<20} BANNER")
    print("-" * 70)
    for r in open_results:
        label = f"{r['port']}/tcp"
        print(f"{label:<8} {r['service']:<20} {r['banner'][:40]}")
    print("-" * 70)
    print(f"Open ports: {len(open_results)} / {len(ports)} scanned")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
