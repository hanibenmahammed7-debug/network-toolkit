#!/usr/bin/env python3
"""IPv4 subnet calculator and VLSM splitter (Python standard library only)."""

import argparse
import ipaddress
import sys


def classify_ip(ip: ipaddress.IPv4Address) -> str:
    first = int(str(ip).split(".")[0])
    if first < 128:
        cls = "A"
    elif first < 192:
        cls = "B"
    elif first < 224:
        cls = "C"
    elif first < 240:
        cls = "D (Multicast)"
    else:
        cls = "E (Experimental)"
    scope = "Private" if ip.is_private else ("Loopback" if ip.is_loopback else "Public")
    return f"Class {cls} / {scope}"


def describe_network(net: ipaddress.IPv4Network) -> None:
    hosts = list(net.hosts()) if net.num_addresses <= 4 else None
    if hosts is not None and len(hosts) >= 1:
        first_ip, last_ip = hosts[0], hosts[-1]
        usable = net.num_addresses if net.prefixlen == 32 else max(net.num_addresses - 2, 0)
        if net.prefixlen == 31:
            usable = 2  # RFC 3021 point-to-point
            first_ip, last_ip = net.network_address, net.broadcast_address
    else:
        first_ip = net.network_address + 1
        last_ip = net.broadcast_address - 1
        usable = net.num_addresses - 2

    octets = str(net.network_address).split(".")
    keep = net.prefixlen // 8 if net.prefixlen % 8 == 0 else 3
    reverse_zone = ".".join(reversed(octets[:keep])) + ".in-addr.arpa"

    print(f"Input CIDR       : {net.with_prefixlen}")
    print(f"Network Address  : {net.network_address}")
    print(f"Subnet Mask      : {net.netmask}")
    print(f"Wildcard Mask    : {net.hostmask}")
    print(f"Broadcast        : {net.broadcast_address}")
    if net.prefixlen == 32:
        print("First/Last IP    : /32 host route (single address)")
        print("Usable Hosts     : 1")
    else:
        print(f"First Usable IP  : {first_ip}")
        print(f"Last Usable IP   : {last_ip}")
        print(f"Usable Hosts     : {usable}")
    print(f"IP Class / Type  : {classify_ip(net.network_address)}")
    print(f"Reverse DNS Zone : {reverse_zone}")


def main() -> int:
    parser = argparse.ArgumentParser(description="IPv4 Subnet Calculator & VLSM tool")
    parser.add_argument("cidr", help="IPv4 CIDR block, e.g. 192.168.10.0/24")
    parser.add_argument(
        "--split",
        metavar="PREFIX",
        help="Split the network into equal subnets of this prefix length, e.g. --split /26 or --split 26",
    )
    args = parser.parse_args()

    try:
        net = ipaddress.IPv4Network(args.cidr, strict=False)
    except ValueError as exc:
        print(f"Error: invalid IPv4 CIDR '{args.cidr}' ({exc})", file=sys.stderr)
        return 1

    describe_network(net)

    if args.split:
        raw = args.split.lstrip("/")
        if not raw.isdigit() or not (net.prefixlen <= int(raw) <= 32):
            print(f"Error: split prefix must be between /{net.prefixlen} and /32.", file=sys.stderr)
            return 1
        new_prefix = int(raw)
        subs = list(net.subnets(new_prefix=new_prefix))
        print(f"\nSubnets after splitting into /{new_prefix} ({len(subs)} total, showing up to 32):")
        for s in subs[:32]:
            mask_str = str(s.netmask)
            hosts_str = s.num_addresses - 2 if s.prefixlen < 31 else s.num_addresses
            print(f"  {s.with_prefixlen:<20} mask={mask_str:<15} hosts={hosts_str}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
