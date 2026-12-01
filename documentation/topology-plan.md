## Physical cabling 

| Device A / interface | Device B / interface | Purpose |
|---|---|---|
| Router1 Gi0/0/0 | Router2 Gi0/0/0 | R1–R2 routed link |
| Router2 Gi0/0/1 | Router3 Gi0/0/0 | R2–R3 routed link |
| Router1 Gi0/0/2 | Router3 Gi0/0/2 | R1–R3 triangle link |
| Router1 Gi0/0/1 | Switch1 Gi1/0/1 | Router-on-a-stick trunk |
| Router3 Gi0/0/1 | Switch2 Gi1/0/1 | Router-on-a-stick trunk |
| Switch1 Gi1/0/2 | Switch2 Gi1/0/2 | Inter-switch trunk |



## Router roles

- Router1: main-site router and management VLAN gateway (`10.0.99.1`).
- Router2: ISP/transit router. Its Ansible management IP is Loopback99 (`10.0.99.2`).
- Router3: remote-site router and second management VLAN address (`10.0.99.3`).

The assignment's diagram requires a router triangle. The direct R1–R3 link is configured with a higher EIGRP delay at both ends so the route through Router2 should be preferred. EIGRP remains enabled on all three router-to-router links so each router can form two neighbors. The direct link remains an alternate route, so traffic is not physically forced through Router2 if EIGRP chooses otherwise after a topology or metric change.

## Management VLAN 99

| Device | Management interface | IP address |
|---|---|---|
| Router1 | Gi0/0/1.99 | 10.0.99.1/24 |
| Router2 | Loopback99 | 10.0.99.2/32 |
| Router3 | Gi0/0/1.99 | 10.0.99.3/24 |
| Switch1 | VLAN 99 SVI | 10.0.99.4/24 |
| Switch2 | VLAN 99 SVI | 10.0.99.5/24 |
| DEVASC VM | Lab-facing Ethernet adapter | 10.0.99.10/24 |

## Routed links

| Link | Interface A | IP A | Interface B | IP B | Network |
|---|---|---|---|---|---|
| R1–R2 | R1 Gi0/0/0 | 10.1.1.1/30 | R2 Gi0/0/0 | 10.1.1.2/30 | 10.1.1.0/30 |
| R2–R3 | R2 Gi0/0/1 | 10.2.2.1/30 | R3 Gi0/0/0 | 10.2.2.2/30 | 10.2.2.0/30 |
| R1–R3 | R1 Gi0/0/2 | 10.3.3.1/30 | R3 Gi0/0/2 | 10.3.3.2/30 | 10.3.3.0/30 |

## Project loopbacks (the three required on each router)

| Router | Loopback0 | Loopback1 | Loopback2 |
|---|---|---|---|
| Router1 | 10.255.1.1/32 | 10.255.1.2/32 | 10.255.1.3/32 |
| Router2 | 10.255.2.1/32 | 10.255.2.2/32 | 10.255.2.3/32 |
| Router3 | 10.255.3.1/32 | 10.255.3.2/32 | 10.255.3.3/32 |

All nine project loopbacks are advertised into EIGRP. Router2's separate management Loopback99 is not part of the three project loopbacks and is not advertised by EIGRP.

## VLANs and gateways

| VLAN | Name | Subnet | Gateway | Site/use |
|---|---|---|---|---|
| 10 | DATA | 10.0.10.0/24 | Router1 Gi0/0/1.10 — 10.0.10.1 | Main site |
| 20 | VOICE | 10.0.20.0/24 | Router3 Gi0/0/1.20 — 10.0.20.1 | Remote site |
| 99 | MANAGEMENT | 10.0.99.0/24 (Router2 loopback is /32) | Router1 — 10.0.99.1 | Device and Ansible management |

Both switches create VLANs 10, 20, and 99. Router-facing trunks allow VLANs 10,99 on Switch1 and 20,99 on Switch2. The inter-switch trunk carries VLAN 99 only. This is intentional: it satisfies the required inter-switch trunk while keeping the main-site DATA VLAN and remote-site VOICE VLAN from being bridged between sites. Site-to-site user traffic is routed by the routers. Management VLAN 99 is the only Layer 2 VLAN extended between the switches.

The switch ports `Gi1/0/23` on both switches are access ports in VLAN 99 for the DEVASC VM. Connect the VM to one of these two ports at a time.

## EIGRP

- Autonomous system: 100 on all three routers.
- Router IDs: R1 `1.1.1.1`, R2 `2.2.2.2`, R3 `3.3.3.3`.
- EIGRP neighbors form only on the three router-to-router links. `passive-interface default` is used, with the routed router links explicitly made non-passive. This avoids an extra EIGRP adjacency over the shared management VLAN 99.
- R1 advertises R1–R2, R1–R3, VLAN 10, and its three project loopbacks.
- R2 advertises R1–R2, R2–R3, and its three project loopbacks.
- R3 advertises R2–R3, R1–R3, VLAN 20, and its three project loopbacks.
