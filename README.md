# Network Toolkit

Lightweight Python network utilities (standard library only — no `pip install` needed) plus practical **MikroTik RouterOS** and **Cisco IOS** configuration templates for VLAN-segmented networks.

## 🐍 Python Tools (`scripts/`)

### 1. Subnet Calculator (`subnet_calculator.py`)
Calculates network address, netmask, wildcard mask, broadcast, usable host range, host count, and reverse DNS zone. Also supports **VLSM subnet splitting**.

```bash
python scripts/subnet_calculator.py 192.168.10.0/24
python scripts/subnet_calculator.py 10.0.0.0/16 --split 24
```

Example output:
```
Input CIDR       : 192.168.10.0/24
Network Address  : 192.168.10.0
Subnet Mask      : 255.255.255.0
Wildcard Mask    : 0.0.0.255
Broadcast        : 192.168.10.255
First Usable IP  : 192.168.10.1
Last Usable IP   : 192.168.10.254
Usable Hosts     : 254
IP Class / Type  : Class C / Private
Reverse DNS Zone : 10.168.192.in-addr.arpa
```

### 2. Ping Sweep / Host Discovery (`ping_sweep.py`)
Concurrent ICMP host discovery across a CIDR or IP range using `ThreadPoolExecutor`. Resolves hostnames and prints a live/dead summary, with optional CSV export.

```bash
python scripts/ping_sweep.py 192.168.1.0/24 --workers 64
python scripts/ping_sweep.py 192.168.1.1-192.168.1.50 --csv alive_hosts.csv
```

### 3. TCP Port & Service Checker (`port_checker.py`)
Concurrent TCP connect scanner with common service names and optional banner grabbing. Supports top common ports or custom port lists/ranges.

```bash
python scripts/port_checker.py 192.168.1.10
python scripts/port_checker.py 192.168.1.10 -p 22,80,443,3389,8080-8090 --banner
```

## 🌐 Configuration Templates (`configs/`)

| File | Vendor / Platform | What's Inside |
|---|---|---|
| `mikrotik-vlan-dhcp-firewall.rsc` | MikroTik RouterOS v7 | VLAN-aware bridge, 4 isolated VLANs (Mgmt, Users, Servers, Guest), DHCP servers, DNS, inter-VLAN firewall rules, NAT masquerade, SSH hardening |
| `cisco-switch-vlans.cfg` | Cisco IOS (2960/9200 series) | VLAN database, trunk & access ports, SVI management interface, SSH v2, local AAA, hardening |
| `cisco-router-intervlan.cfg` | Cisco IOS Router (Router-on-a-Stick) | 802.1Q subinterfaces, inter-VLAN routing, DHCP pools, ACL segmentation, NAT overload |

> **Safety:** Always review interface names (`ether1`, `Gi1/0/1`, etc.), gateway IPs, and credentials before applying templates to production gear. On MikroTik, apply via Safe Mode (`Ctrl+O` in terminal) so you can roll back if you lock yourself out.
