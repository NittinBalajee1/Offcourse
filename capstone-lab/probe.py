"""Diagnostic probes for the private lab only; never invokes arbitrary commands."""
import argparse
import json
import socket
import struct
import subprocess
import time
import urllib.request

def counters():
    data = json.loads(subprocess.check_output(['nft', '-j', 'list', 'table', 'inet', 'capstone'], text=True))
    return {item['counter']['name']: item['counter']['packets'] for item in data['nftables'] if 'counter' in item}

def checksum(data):
    if len(data) % 2:
        data += b'\0'
    total = sum(struct.unpack('!' + 'H' * (len(data) // 2), data))
    while total >> 16:
        total = (total & 65535) + (total >> 16)
    return (~total) & 65535

def syn(interface, gateway_mac, source, destination, port):
    source_mac = bytes.fromhex(open('/sys/class/net/' + interface + '/address').read().strip().replace(':', ''))
    ethernet = bytes.fromhex(gateway_mac.replace(':', '')) + source_mac + b'\x08\x00'
    source_ip, dest_ip = socket.inet_aton(source), socket.inet_aton(destination)
    tcp = struct.pack('!HHLLBBHHH', 41000 + port % 1000, port, 12345, 0, 80, 2, 64240, 0, 0)
    pseudo = source_ip + dest_ip + struct.pack('!BBH', 0, 6, len(tcp))
    tcp = tcp[:16] + struct.pack('!H', checksum(pseudo + tcp)) + tcp[18:]
    ip = struct.pack('!BBHHHBBH4s4s', 69, 0, 40, 100, 0, 64, 6, 0, source_ip, dest_ip)
    ip = ip[:10] + struct.pack('!H', checksum(ip)) + ip[12:]
    with socket.socket(socket.AF_PACKET, socket.SOCK_RAW) as sock:
        sock.bind((interface, 0))
        sock.send(ethernet + ip + tcp)

parser = argparse.ArgumentParser()
parser.add_argument('mode', choices=['status', 'http', 'services', 'egress', 'raw'])
parser.add_argument('--gateway-mac')
parser.add_argument('--role', choices=['dmz', 'protected'], default='dmz')
args = parser.parse_args()
if args.mode == 'status':
    print(json.dumps({'counters': counters(), 'addresses': json.loads(subprocess.check_output(['ip', '-j', 'addr'], text=True)),
                      'routes': json.loads(subprocess.check_output(['ip', '-j', 'route'], text=True)),
                      'ipv6_disabled': open('/proc/sys/net/ipv6/conf/all/disable_ipv6').read().strip(),
                      'forwarding': open('/proc/sys/net/ipv4/ip_forward').read().strip(),
                      'rules': json.loads(subprocess.check_output(['nft', '-j', 'list', 'ruleset'], text=True)),
                      'nft_enabled': subprocess.check_output(['systemctl', 'is-enabled', 'nftables'], text=True).strip(),
                      'ssh_password_auth': subprocess.check_output(['sshd', '-T'], text=True).split('passwordauthentication ')[1].splitlines()[0]}))
elif args.mode == 'http':
    output = {}
    for ip in ['10.20.10.10', '10.20.20.10']:
        try:
            with urllib.request.urlopen('http://' + ip + ':18080', timeout=4) as response:
                output[ip] = response.read(128).decode().strip()
        except Exception as exc:
            output[ip] = {'error': str(exc)}
    print(json.dumps(output))
elif args.mode == 'services':
    output = {}
    for port in [6379, 27017]:
        try:
            with socket.create_connection(('10.20.10.10', port), timeout=3):
                output[str(port)] = True
        except OSError:
            output[str(port)] = False
    try:
        with urllib.request.urlopen('http://10.20.20.10:18080', timeout=4) as response:
            output['protected'] = response.read(128).decode().strip()
    except Exception as exc:
        output['protected'] = {'error': str(exc)}
    print(json.dumps(output))
elif args.mode == 'egress':
    targets = [('10.20.20.10', 18080), ('192.168.57.1', 18081), ('10.20.10.1', 22), ('192.168.57.10', 22), ('192.168.0.1', 80)]
    if args.role == 'protected':
        targets[0] = ('10.20.10.10', 18080)
        targets[2] = ('10.20.20.1', 22)
    before = counters()
    results = []
    for ip, port in targets:
        try:
            with socket.create_connection((ip, port), timeout=1):
                results.append({'target': f'{ip}:{port}', 'connected': True})
        except OSError as exc:
            results.append({'target': f'{ip}:{port}', 'connected': False, 'error': type(exc).__name__})
    print(json.dumps({'before': before, 'after': counters(), 'connections': results}))
elif args.mode == 'raw':
    # AF_PACKET bypasses this guest's OUTPUT chain, modelling a compromised root guest.
    # Firewall counter increases, checked externally, must establish actual perimeter denial.
    if not args.gateway_mac:
        parser.error('--gateway-mac is required')
    targets = [('10.20.20.10', 18080), ('192.168.57.1', 18081), ('10.20.10.1', 22), ('192.168.57.10', 22)]
    for ip, port in targets:
        for _ in range(3):
            syn('lab0', args.gateway_mac, '10.20.10.10', ip, port)
            time.sleep(.05)
    print(json.dumps({'raw_syns_sent': len(targets) * 3, 'targets': targets}))
