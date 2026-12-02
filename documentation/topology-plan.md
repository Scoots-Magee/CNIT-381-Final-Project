# CNIT 381 topology and addressing plan

This document is the master reference for the selected physical cabling, management addressing, routed links, project loopbacks, VLANs, trunks, and EIGRP design. The assignment requires three routers, two switches, EIGRP AS 100, three project loopbacks per router, 2–3 VLANs on both switches, a trunk between the switches, and a trunk up to a router.

## Device names and lab credentials

Use these device hostnames consistently in IOS, `inventory.ini`, and the `host_vars/` filenames:

- `Router1`
- `Router2`
- `Router3`
- `Switch1`
- `Switch2`

All five devices use the same classroom-lab SSH login:

- Username: `cisco`
- Password: `meow`
- Privilege level: `15`

These are intentionally simple credentials for an isolated classroom pod only. Do not reuse them outside the lab.

## Physical cabling

| Device A / interface | Device B / interface | Purpose |
|---|---|---|
| Router1 Gi0/0/0 | Router2 Gi0/0/0 | R1–R2 routed link |
| Router2 Gi0/0/1 | Router3 Gi0/0/0 | R2–R3 routed link |
| Router1 Se0/0/0 | Router3 Se0/0/0 | R1–R3 triangle serial link |
| Router1 Gi0/0/1 | Switch1 Gi1/0/1 | Router-on-a-stick trunk |
| Router3 Gi0/0/1 | Switch2 Gi1/0/1 | Router-on-a-stick trunk |
| Switch1 Gi1/0/2 | Switch2 Gi1/0/2 | Inter-switch trunk |
| DEVASC VM NIC | Switch1 or Switch2 Gi1/0/23 | Management access port; connect to one switch at a time |

Verify interface IDs on the real devices before pasting commands. Catalyst 3650 stack/member numbering and serial module slot numbers can differ from the assumed port names above.

## Router roles

- Router1: main-site router and management VLAN gateway (`10.0.99.1`).
- Router2: ISP/transit router (`10.0.99.2/24` on the cheat sheet, or `10.0.99.2/32` via Loopback99 for Ansible management).
- Router3: remote-site router and management VLAN address (`10.0.99.3`).

The assignment's network-diagram requirement specifies a router triangle (`R1-R2-R3-R1`). Router2 is the preferred path between sites R1 & R3, while the direct R1–R3 serial link (`Se0/0/0`) serves as an alternate path (configured with higher EIGRP delay at both ends). EIGRP remains enabled on all three router-to-router links so each router forms two neighbors.

## Management VLAN 99

| Device | Management interface | IP address |
|---|---|---|
| Router1 | Gi0/0/1.99 | 10.0.99.1/24 |
| Router2 | Loopback99 (or routed management) | 10.0.99.2/24 (or 10.0.99.2/32) |
| Router3 | Gi0/0/1.99 | 10.0.99.3/24 |
| Switch1 | VLAN 99 SVI | 10.0.99.4/24 |
| Switch2 | VLAN 99 SVI | 10.0.99.5/24 |
| DEVASC VM | Lab-facing Ethernet adapter | 10.0.99.10/24 |

- **DEVASC Gateway:** `10.0.99.1`

If using a `/32` host address on Router2's Loopback99 rather than a `/24` interface in VLAN 99, DEVASC requires a more-specific host route to reach Router2 through Router1:

```bash
sudo ip route replace 10.0.99.2/32 via 10.0.99.1
```

Static routes required for bootstrap management reachability when using `/32` on Loopback99:

- Router1: `ip route 10.0.99.2 255.255.255.255 10.1.1.2`
- Router2: `ip route 10.0.99.0 255.255.255.0 10.1.1.1`

Router2's management Loopback99 is separate from the three project loopbacks required by the assignment.

## Routed links

All router-to-router links use `/30` masks (`255.255.255.252`).

| Link | Interface A | IP A | Interface B | IP B | Network |
|---|---|---|---|---|---|
| R1–R2 | Router1 Gi0/0/0 | 10.1.1.1/30 | Router2 Gi0/0/0 | 10.1.1.2/30 | 10.1.1.0/30 |
| R2–R3 | Router2 Gi0/0/1 | 10.2.2.1/30 | Router3 Gi0/0/0 | 10.2.2.2/30 | 10.2.2.0/30 |
| R1–R3 | Router1 Se0/0/0 | 10.3.3.1/30 | Router3 Se0/0/0 | 10.3.3.2/30 | 10.3.3.0/30 |

## Project loopbacks (three required on each router)

| Router | Loopback0 | Loopback1 | Loopback2 |
|---|---|---|---|
| Router1 | 10.255.1.1/32 | 10.255.1.2/32 | 10.255.1.3/32 |
| Router2 | 10.255.2.1/32 | 10.255.2.2/32 | 10.255.2.3/32 |
| Router3 | 10.255.3.1/32 | 10.255.3.2/32 | 10.255.3.3/32 |

All nine project loopbacks are advertised into EIGRP. Router2's separate management Loopback99 is not part of the three project loopbacks and is not advertised by EIGRP.

## VLANs and gateways

| VLAN | Name | Subnet | Gateway | Site/use |
|---|---|---|---|---|
| 10 | DATA | 10.0.10.0/24 | 10.0.10.1 (Router1 Gi0/0/1.10) | Main site |
| 20 | VOICE | 10.0.20.0/24 | 10.0.20.1 (Router3 Gi0/0/1.20) | Remote site |
| 99 | MANAGEMENT | 10.0.99.0/24 | 10.0.99.1 (Router1 Gi0/0/1.99) | Device and Ansible management |

Both switches contain VLANs 10, 20, and 99. The two router-facing trunks both allow VLANs 10, 20, and 99. Router1 provides the configured VLAN 10 and VLAN 99 subinterfaces; Router3 provides the configured VLAN 20 and VLAN 99 subinterfaces. The inter-switch trunk carries VLAN 99 only. This keeps the main-site DATA VLAN and remote-site VOICE VLAN from being bridged between sites while still extending the management VLAN between switches. Site-to-site user traffic is routed by the routers.

The switch ports `Gi1/0/23` on both switches are access ports in VLAN 99 for the DEVASC VM. DEVASC connects through `Gi1/0/23` on either switch (one at a time).

## Trunk allowed VLANs and switch port assignments

| Trunk connection | Switch interface | Allowed VLANs |
|---|---|---|
| Switch1 ↔ Router1 | Switch1 Gi1/0/1 | 10, 20, 99 |
| Switch2 ↔ Router3 | Switch2 Gi1/0/1 | 10, 20, 99 |
| Switch1 ↔ Switch2 | Switch1 Gi1/0/2 and Switch2 Gi1/0/2 | 99 ONLY |

| Switch | Interface | Connection / mode |
|---|---|---|
| Switch1 | Gi1/0/1 | Router1 — Trunk (Allowed VLANs: 10, 20, 99) |
| Switch1 | Gi1/0/2 | Switch2 — Trunk (Allowed VLANs: 99 ONLY) |
| Switch1 | Gi1/0/23 | DEVASC VM — Access VLAN 99 |
| Switch2 | Gi1/0/1 | Router3 — Trunk (Allowed VLANs: 10, 20, 99) |
| Switch2 | Gi1/0/2 | Switch1 — Trunk (Allowed VLANs: 99 ONLY) |
| Switch2 | Gi1/0/23 | DEVASC VM — Access VLAN 99 |

During manual bootstrap, the switch trunks initially allow only VLAN 99 so management access can be established. Playbook 04 then creates VLANs 10 and 20 and expands both router-facing trunks to allow VLANs 10, 20, and 99. The inter-switch trunk remains VLAN 99 only.

## EIGRP

- **Routing Protocol:** EIGRP
- **Autonomous System:** `100` on all three routers
- **Router IDs:**
  - Router1: `1.1.1.1`
  - Router2: `2.2.2.2`
  - Router3: `3.3.3.3`
- **Neighbor Expectations:** Two EIGRP neighbors expected per router, forming on the three router-to-router links (`Gi0/0/0`, `Gi0/0/1`, and `Se0/0/0`). `passive-interface default` is used, with the routed router links explicitly made non-passive to avoid an extra adjacency over shared management VLAN 99.
- **Advertised Networks:**
  - Router1 advertises R1–R2, R1–R3, VLAN 10, and its three project loopbacks.
  - Router2 advertises R1–R2, R2–R3, and its three project loopbacks.
  - Router3 advertises R2–R3, R1–R3, VLAN 20, and its three project loopbacks.

## NTP and logging

- **NTP Hostname:** `://google.com`
- **NTP IP Address:** `216.239.35.0`
- **Logging Buffer:** `16384` bytes on all five devices

## Important assumptions to verify

1. The physical port map above matches the actual patch cables.
2. Router Ethernet interface identifiers are `GigabitEthernet0/0/0` and `/0/1`, the R1–R3 link is `Serial0/0/0`, switch uplinks are `GigabitEthernet1/0/1` and `/1/0/2`, and DEVASC endpoint ports are `/1/0/23`.
3. The DEVASC VM's lab-facing adapter can be bridged to one switch's `Gi1/0/23` and assigned `10.0.99.10/24` with gateway `10.0.99.1`.
4. The inter-switch trunk is VLAN 99 only; both router-facing trunks allow VLANs 10, 20, and 99.
5. EIGRP metrics should prefer the R1–R2–R3 path because the direct R1–R3 serial link (`Se0/0/0`) has naturally lower bandwidth / increased delay. Verify actual routes and metrics on the devices with `show ip route` and `show ip eigrp topology`. The direct link remains an alternate path rather than a disabled link.
6. Confirm whether Router2 management uses `10.0.99.2/32` on `Loopback99` (requiring static routes for bootstrap reachability) or `10.0.99.2/24` as listed on the cheat sheet.
