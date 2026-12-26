# MikroTik RouterOS v7 — VLAN-segmented branch router template
# WAN on ether1 (DHCP client), trunk to managed switch on ether2
# VLANs:
#   10  MGMT     192.168.10.0/24  (192.168.10.1 gateway)
#   20  USERS    192.168.20.0/24  (192.168.20.1 gateway)
#   30  SERVERS  192.168.30.0/24  (192.168.30.1 gateway)
#   99  GUEST    192.168.99.0/24  (192.168.99.1 gateway, internet-only)
#
# TIP: Apply in Safe Mode (Ctrl+O in WinBox terminal).

/interface bridge
add name=bridge-vlans vlan-filtering=no comment="Main VLAN-aware bridge"

/interface bridge port
add bridge=bridge-vlans interface=ether2 comment="Trunk to switch"

/interface vlan
add interface=bridge-vlans name=vlan10-mgmt vlan-id=10
add interface=bridge-vlans name=vlan20-users vlan-id=20
add interface=bridge-vlans name=vlan30-servers vlan-id=30
add interface=bridge-vlans name=vlan99-guest vlan-id=99

# Allow VLANs on trunk port and tagged on bridge itself
/interface bridge vlan
add bridge=bridge-vlans tagged=bridge-vlans,ether2 vlan-ids=10,20,30,99

/interface bridge
set bridge-vlans vlan-filtering=yes

/ip address
add address=192.168.10.1/24 interface=vlan10-mgmt comment="MGMT gateway"
add address=192.168.20.1/24 interface=vlan20-users comment="USERS gateway"
add address=192.168.30.1/24 interface=vlan30-servers comment="SERVERS gateway"
add address=192.168.99.1/24 interface=vlan99-guest comment="GUEST gateway"

# WAN via DHCP (change to static if ISP provides fixed IP)
/ip dhcp-client
add interface=ether1 disabled=no add-default-route=yes use-peer-dns=no comment="ISP WAN DHCP"

# DHCP pools & servers
/ip pool
add name=pool-mgmt ranges=192.168.10.50-192.168.10.200
add name=pool-users ranges=192.168.20.50-192.168.20.200
add name=pool-servers ranges=192.168.30.50-192.168.30.200
add name=pool-guest ranges=192.168.99.50-192.168.99.200

/ip dhcp-server
add name=dhcp-mgmt interface=vlan10-mgmt address-pool=pool-mgmt lease-time=8h disabled=no
add name=dhcp-users interface=vlan20-users address-pool=pool-users lease-time=8h disabled=no
add name=dhcp-servers interface=vlan30-servers address-pool=pool-servers lease-time=4h disabled=no
add name=dhcp-guest interface=vlan99-guest address-pool=pool-guest lease-time=4h disabled=no

/ip dhcp-server network
add address=192.168.10.0/24 gateway=192.168.10.1 dns-server=192.168.10.1 comment="MGMT"
add address=192.168.20.0/24 gateway=192.168.20.1 dns-server=192.168.20.1 comment="USERS"
add address=192.168.30.0/24 gateway=192.168.30.1 dns-server=192.168.30.1 comment="SERVERS"
add address=192.168.99.0/24 gateway=192.168.99.1 dns-server=192.168.99.1 comment="GUEST"

/ip dns
set allow-remote-requests=yes servers=1.1.1.1,9.9.9.9

/interface list
add name=WAN
add name=LAN
/interface list member
add interface=ether1 list=WAN
add interface=bridge-vlans list=LAN
add interface=vlan10-mgmt list=LAN
add interface=vlan20-users list=LAN
add interface=vlan30-servers list=LAN
add interface=vlan99-guest list=LAN

# Firewall: default-deny forwarding, explicit inter-VLAN policy
/ip firewall filter
add chain=input connection-state=established,related action=accept comment="Accept established"
add chain=input connection-state=invalid action=drop comment="Drop invalid"
add chain=input in-interface-list=LAN action=accept comment="Allow LAN input (tighten to mgmt VLAN for production)"
add chain=input protocol=icmp action=accept comment="Allow ICMP"
add chain=input action=drop comment="Drop all other WAN input"

add chain=forward connection-state=established,related action=accept comment="Forward established"
add chain=forward connection-state=invalid action=drop comment="Forward drop invalid"
add chain=forward in-interface=vlan99-guest out-interface=vlan10-mgmt action=drop comment="Block Guest -> MGMT"
add chain=forward in-interface=vlan99-guest out-interface=vlan20-users action=drop comment="Block Guest -> USERS"
add chain=forward in-interface=vlan99-guest out-interface=vlan30-servers action=drop comment="Block Guest -> SERVERS"
add chain=forward in-interface=vlan20-users out-interface=vlan10-mgmt action=drop comment="Block USERS -> MGMT (admin only from MGMT)"
add chain=forward out-interface-list=WAN action=accept comment="Allow outbound internet"
add chain=forward in-interface-list=LAN out-interface=vlan99-guest action=drop comment="Guard against LAN->Guest initiated traffic"
add chain=forward in-interface-list=LAN action=accept comment="Allow internal LAN forwarding (customize per policy)"
add chain=forward action=drop comment="Default drop forward"

/ip firewall nat
add chain=srcnat out-interface-list=WAN action=masquerade comment="NAT internal subnets"

# Management hardening: restrict SSH/WinBox to MGMT VLAN only
/ip service
set ssh address=192.168.10.0/24
set winbox address=192.168.10.0/24
set www disabled=yes
set telnet disabled=yes
set ftp disabled=yes
set api disabled=yes
set api-ssl disabled=yes

/user set admin password="CHANGE_ME_STRONG_PASSWORD"
