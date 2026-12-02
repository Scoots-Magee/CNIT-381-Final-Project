#!/usr/bin/env python3
"""Validate an IOS-XE addressing intent and render device configuration snippets.

Rejects duplicate or invalid interface IPs, duplicate device/interface names,
unsupported VLAN policies, and network/broadcast interface addresses.
"""
from __future__ import annotations

import argparse
import ipaddress
from pathlib import Path
import sys

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

BASE = Path(__file__).resolve().parent


class IntentError(ValueError):
    pass


def parse_interface(cidr: str, label: str):
    if not isinstance(cidr, str) or '/' not in cidr:
        raise IntentError(f'{label}: expected an IP/prefix string, got {cidr!r}')
    try:
        parsed = ipaddress.ip_interface(cidr)
    except ValueError as exc:
        raise IntentError(f'{label}: invalid IP address {cidr!r}: {exc}') from exc
    if not isinstance(parsed, ipaddress.IPv4Interface):
        raise IntentError(f'{label}: IPv6 is not supported by this IPv4 project')
    if parsed.network.prefixlen <= 30:
        if parsed.ip == parsed.network.network_address or parsed.ip == parsed.network.broadcast_address:
            raise IntentError(f'{label}: network/broadcast address not allowed: {cidr}')
    return parsed


def validate_and_prepare(intent: dict):
    if not isinstance(intent, dict) or not isinstance(intent.get('devices'), list):
        raise IntentError('devices.yml must define a devices list')
    devices = intent['devices']
    if {d.get('name') for d in devices if isinstance(d,dict)} != {'Router1','Router2','Router3','Switch1','Switch2'} or len(devices) != 5:
        raise IntentError('Project requires exactly Router1, Router2, Router3, Switch1 and Switch2')
    seen_ip = {}
    for d in devices:
        if d.get('kind') not in {'router','switch'}:
            raise IntentError(f'{d.get("name")}: kind must be router or switch')
        interfaces = d.get('interfaces')
        if not isinstance(interfaces,list) or not interfaces:
            raise IntentError(f'{d["name"]}: missing interfaces')
        local_names = set()
        for iface in interfaces:
            name = iface.get('name')
            if not isinstance(name,str) or not name:
                raise IntentError(f'{d["name"]}: interface without a name')
            if name in local_names:
                raise IntentError(f'{d["name"]}: duplicate interface name {name}')
            local_names.add(name)
            if 'address' in iface:
                label = f'{d["name"]} {name}'
                parsed = parse_interface(iface['address'],label)
                ip = str(parsed.ip)
                if ip in seen_ip:
                    raise IntentError(f'Duplicate IP {ip}: {seen_ip[ip]} and {label}')
                seen_ip[ip] = label
                iface['ip'] = ip
                iface['mask'] = str(parsed.network.netmask)
            if iface.get('mode') == 'trunk':
                vlans=iface.get('allowed_vlans')
                if not isinstance(vlans,list) or not vlans:
                    raise IntentError(f'{d["name"]} {name}: trunk needs allowed_vlans')
                if len(vlans)!=len(set(vlans)) or not all(isinstance(v,int) and 1<=v<=4094 for v in vlans):
                    raise IntentError(f'{d["name"]} {name}: invalid/repeated VLANs')
        if d['kind']=='switch':
            expected={'GigabitEthernet1/0/1':[10,20,99], 'GigabitEthernet1/0/2':[99]}
            for ifname,allowed in expected.items():
                p=next((x for x in interfaces if x['name']==ifname),None)
                if not p or p.get('mode')!='trunk' or p.get('allowed_vlans')!=allowed:
                    raise IntentError(f'{d["name"]} {ifname}: allowed VLANs must be {allowed}')
            vlans={v['id'] for v in d.get('vlans',[])}
            if vlans!={10,20,99}:
                raise IntentError(f'{d["name"]}: required VLANs 10, 20, 99 missing')
        else:
            lo={x['name'] for x in interfaces if x['name'] in ('Loopback0','Loopback1','Loopback2')}
            if lo!={'Loopback0','Loopback1','Loopback2'}:
                raise IntentError(f'{d["name"]}: three project loopbacks required')
    for endpoint in intent.get('endpoints',[]):
        parsed=parse_interface(endpoint['address'],endpoint['name'])
        ip=str(parsed.ip)
        if ip in seen_ip:
            raise IntentError(f'Duplicate IP {ip}: {seen_ip[ip]} and endpoint {endpoint["name"]}')
        seen_ip[ip]=endpoint['name']
    return devices


def generate(intent_path:Path, output_dir:Path):
    try:
        intent=yaml.safe_load(intent_path.read_text(encoding='utf-8'))
    except (OSError, yaml.YAMLError) as exc:
        raise IntentError(f'Failed to read intent: {exc}') from exc
    devices=validate_and_prepare(intent)
    env=Environment(loader=FileSystemLoader(str(BASE)),undefined=StrictUndefined,
                    keep_trailing_newline=True,trim_blocks=True,lstrip_blocks=True)
    template=env.get_template('template.j2')
    output_dir.mkdir(parents=True,exist_ok=True)
    for stale in output_dir.glob('*.cfg'):
        stale.unlink()
    for device in devices:
        path=output_dir/f'{device["name"]}.cfg'
        path.write_text(template.render(device=device),encoding='utf-8')
        print(f'Generated {path.name}')
    print(f'PASS: validated {len(devices)} devices and all unique IPv4 addresses')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--intent',type=Path,default=BASE/'devices.yml')
    parser.add_argument('--output',type=Path,default=BASE/'configs')
    args=parser.parse_args()
    try:
        generate(args.intent,args.output)
    except (IntentError, yaml.YAMLError) as exc:
        sys.exit(f'FAIL: {exc}')


if __name__=='__main__':
    main()
