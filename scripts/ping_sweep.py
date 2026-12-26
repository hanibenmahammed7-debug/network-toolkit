#!/usr/bin/env python3
"""Concurrent ICMP ping sweep for CIDR networks or IP ranges.

Uses the OS `ping` command so no raw-socket root privileges are required.
"""

import argparse
import csv
import ipaddress
import platform
import socket
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed


def expand_targets(target: str):
    if "/" in target:
        net = ipaddress.IPv4Network(target, strict=False)
        return [str(ip) for ip in net.hosts()] or [str(net.network_address)]
    if "-" in target:
        left, right = target.split("-", 1)
        left = left.strip()
        right = right.strip()
        start = ipaddress.IPv4Address(left)
        if "." not in right:
            # Allow short form: 192.168.1.10-50
            octets = left.split(".")
            right = ".".join(octets[:3] + [right])
        end = ipaddress.IPv4Address(right)
        if end < start:
            raise ValueError("End IP is lower than start IP")
        return [str(ipaddress.IPv4Address(i)) for i in range(int(start), int(end) + 1)]
    return [str(ipaddress.IPv4Address(target))]


def ping_host(ip: str, timeout_ms: int) -> dict:
    system = platform.system().lower()
    if system == "windows":
        cmd = ["ping", "-n", "1", "-w", str(timeout_ms), ip]
    elif system == "darwin":
        cmd = ["ping", "-c", "1", "-W", str(timeout_ms), ip]
    else:
        timeout_s = max(1, timeout_ms // 1000)
        cmd = ["ping", "-c", "1", "-W", str(timeout_s), ip]

    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        alive = proc.returncode == 0
    except FileNotFoundError:
        print("Error: 'ping' command not found on this machine.", file=sys.stderr)
        raise

    hostname = ""
    if alive:
        try:
            hostname = socket.gethostbyaddr(ip)[0]
        except (socket.herror, socket.gaierror):
            hostname = ""

    return {"ip": ip, "alive": alive, "hostname": hostname}


def main() -> int:
    parser = argparse.ArgumentParser(description="Fast concurrent ping sweep")
    parser.add_argument("target", help="CIDR (192.168.1.0/24), range (192.168.1.1-50), or single IP")
    parser.add_argument("--workers", type=int, default=64, help="Concurrent ping threads (default: 64)")
    parser.add_argument("--timeout", type=int, default=1000, help="Timeout per ping in milliseconds (default: 1000)")
    parser.add_argument("--csv", metavar="FILE", help="Save results to a CSV file")
    args = parser.parse_args()

    try:
        targets = expand_targets(args.target)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(f"Scanning {len(targets)} address(es) with {args.workers} workers...")
    results = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(ping_host, ip, args.timeout): ip for ip in targets}
        for fut in as_completed(futures):
            try:
                results.append(fut.result())
            except FileNotFoundError:
                return 1

    results.sort(key=lambda r: tuple(int(o) for o in r["ip"].split(".")))
    up = [r for r in results if r["alive"]]

    print(f"\n{'IP ADDRESS':<18} {'STATUS':<8} HOSTNAME")
    print("-" * 60)
    for r in up:
        print(f"{r['ip']:<18} {'UP':<8} {r['hostname']}")
    print("-" * 60)
    print(f"Total up: {len(up)} / {len(results)}")

    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["ip", "alive", "hostname"])
            writer.writeheader()
            writer.writerows(results)
        print(f"Saved full results to {args.csv}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
