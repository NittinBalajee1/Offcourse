"""Execute and record local isolation tests. Requires bootstrapped guests and connected lab cables."""
from datetime import datetime
import argparse
import json
from pathlib import Path
import re
import socket
import subprocess
import time

ROOT = Path(r'F:\Capstone-DMZ-Lab')
PRIVATE = ROOT / 'private'
VBOX = r'C:\Program Files\Oracle\VirtualBox\VBoxManage.exe'
CONFIG = PRIVATE / 'ssh-config'
KNOWN = PRIVATE / 'known_hosts'
keyfile = PRIVATE / 'admin-ed25519'
roles = ['Firewall', 'DMZ', 'Protected']
parser = argparse.ArgumentParser()
parser.add_argument('--simulators', action='store_true', help='Use simulator ports instead of the retired DMZ HTTP fixture')
args = parser.parse_args()
known = []
config = f'''Host *
 User capstone
 IdentityFile {keyfile.as_posix()}
 IdentitiesOnly yes
 BatchMode yes
 StrictHostKeyChecking yes
 UserKnownHostsFile {KNOWN.as_posix()}
 ConnectTimeout 20
 ServerAliveInterval 5
 ServerAliveCountMax 2
'''
for role in roles:
    name = 'Capstone-' + role
    alias = name.lower()
    log = (PRIVATE / (name + '-isolation.log')).read_text(errors='replace')
    if log.rfind('CAPSTONE_ISOLATION_READY') <= log.rfind('CAPSTONE_ISOLATION_FAILED'):
        raise SystemExit(name + ': guest setup has not succeeded; do not enable connectivity.')
    hostkey = re.findall(r'CAPSTONE_HOSTKEY (ssh-ed25519 [A-Za-z0-9+/=]+)', log)
    if not hostkey:
        raise SystemExit(name + ': trusted serial host key missing')
    known.append(alias + ' ' + hostkey[-1])
    address = {'Firewall': '192.168.57.10', 'DMZ': '10.20.10.10', 'Protected': '10.20.20.10'}[role]
    config += f'\nHost {alias}\n HostName {address}\n HostKeyAlias {alias}\n'
    if role != 'Firewall':
        config += ' ProxyJump capstone-firewall\n'
KNOWN.write_text('\n'.join(known) + '\n')
CONFIG.write_text(config)

def ssh(role, command):
    result = subprocess.run(['ssh', '-F', str(CONFIG), 'capstone-' + role.lower(), command],
                            text=True, capture_output=True, timeout=45)
    if result.returncode:
        raise RuntimeError(role + ': ' + result.stderr.strip())
    return result.stdout

def probe(role, mode):
    return json.loads(ssh(role, 'sudo -n python3 /usr/local/lib/capstone/probe.py ' + mode))

checks = []
evidence = {}
def record(name, passed, detail):
    checks.append({'test': name, 'passed': bool(passed), 'actual': detail})
    print(('PASS: ' if passed else 'FAIL: ') + name, flush=True)

for role in roles:
    # Keep the installed diagnostic helper in sync with this repeatable test procedure.
    install = subprocess.run(['ssh', '-F', str(CONFIG), 'capstone-' + role.lower(),
                              'sudo -n tee /usr/local/lib/capstone/probe.py >/dev/null'],
                             input=(Path(__file__).parent / 'probe.py').read_text(), text=True,
                             capture_output=True, timeout=30)
    if install.returncode:
        raise RuntimeError(role + ': diagnostic helper update failed: ' + install.stderr)
    status = probe(role, 'status')
    evidence[role] = status
    policies = {entry['chain']['name']: entry['chain'].get('policy')
                for entry in status['rules']['nftables'] if 'chain' in entry}
    record(role + ': default-deny all three chains', all(policies.get(chain) == 'drop' for chain in ['input', 'forward', 'output']), policies)
    inet6 = [addr for interface in status['addresses'] for addr in interface.get('addr_info', []) if addr['family'] == 'inet6']
    record(role + ': IPv6 disabled without IPv6 addresses', status['ipv6_disabled'] == '1' and not inet6, {'disabled': status['ipv6_disabled'], 'addresses': inet6})
    record(role + ': persistent firewall enabled', status['nft_enabled'] == 'enabled', status['nft_enabled'])
    record(role + ': password SSH disabled', status['ssh_password_auth'] == 'no', status['ssh_password_auth'])
    record(role + ': expected routing mode', status['forwarding'] == ('1' if role == 'Firewall' else '0'), status['forwarding'])
    ipv4 = [addr['local'] for interface in status['addresses'] for addr in interface.get('addr_info', []) if addr['family'] == 'inet']
    expected = {'Firewall': ['127.0.0.1', '192.168.57.10', '10.20.10.1', '10.20.20.1'], 'DMZ': ['127.0.0.1', '10.20.10.10'], 'Protected': ['127.0.0.1', '10.20.20.10']}[role]
    record(role + ': only planned IPv4 addresses', sorted(ipv4) == sorted(expected), ipv4)
    defaults = [route for route in status['routes'] if route.get('dst') == 'default']
    expected_gateway = {'DMZ': '10.20.10.1', 'Protected': '10.20.20.1'}.get(role)
    routing_ok = (not defaults) if role == 'Firewall' else len(defaults) == 1 and defaults[0].get('gateway') == expected_gateway
    record(role + ': no alternate default route', routing_ok, defaults)

fixture = probe('Firewall', 'services' if args.simulators else 'http')
evidence['authorized_fixtures'] = fixture
if args.simulators:
    record('Simulator ports and protected fixture reachable from authorized firewall', fixture.get('6379') is True and fixture.get('27017') is True and fixture.get('protected') == 'Synthetic capstone isolation fixture', fixture)
else:
    record('Both internal test services reachable from authorized firewall', all(fixture.get(ip) == 'Synthetic capstone isolation fixture' for ip in ['10.20.10.10', '10.20.20.10']), fixture)

for role in ['DMZ', 'Protected']:
    result = probe(role, 'egress' + (' --role protected' if role == 'Protected' else ''))
    evidence[role + '_egress'] = result
    delta = result['after']['output_denied'] - result['before']['output_denied']
    record(role + ': guest firewall blocks five unauthorized paths', not any(item['connected'] for item in result['connections']) and delta >= 5,
           {'drop_counter_increase': delta, 'connections': result['connections']})

before = probe('Firewall', 'status')['counters']
info = subprocess.check_output([VBOX, 'showvminfo', 'Capstone-Firewall', '--machinereadable'], text=True)
value = re.search(r'^macaddress2="([A-Fa-f0-9]+)"', info, re.M).group(1)
gateway_mac = ':'.join(value[i:i+2] for i in range(0, 12, 2))
evidence['raw_probe'] = probe('DMZ', 'raw --gateway-mac ' + gateway_mac)
time.sleep(1)
after = probe('Firewall', 'status')['counters']
for counter, minimum, description in [
    ('dmz_private_denied', 3, 'Perimeter blocks DMZ to protected subnet even when guest OUTPUT is bypassed'),
    ('dmz_host_denied', 3, 'Perimeter blocks DMZ to Windows management network'),
    ('dmz_management_denied', 6, 'Perimeter blocks DMZ to firewall management on both interfaces'),
]:
    delta = after[counter] - before[counter]
    record(description, delta >= minimum, {'counter': counter, 'increase': delta, 'expected_minimum': minimum})
evidence['perimeter_counters_before'] = before
evidence['perimeter_counters_after'] = after

before = probe('Firewall', 'status')['counters']['input_denied']
connected = False
try:
    with socket.create_connection(('192.168.57.10', 18080), timeout=2):
        connected = True
except OSError:
    pass
after = probe('Firewall', 'status')['counters']['input_denied']
record('Windows cannot connect to unapproved firewall service port', not connected and after > before, {'connected': connected, 'drop_counter_increase': after-before})

unauthorized = PRIVATE / 'unauthorized-test-ed25519'
if not unauthorized.exists():
    subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', str(unauthorized)], check=True)
bad_auth = subprocess.run(['ssh', '-F', 'NUL', '-i', str(unauthorized), '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes',
                          '-o', 'StrictHostKeyChecking=yes', '-o', 'UserKnownHostsFile=' + str(KNOWN),
                          '-o', 'HostKeyAlias=capstone-firewall', '-o', 'ConnectTimeout=5', 'capstone@192.168.57.10', 'true'],
                         capture_output=True, text=True, timeout=15)
record('Unauthorized SSH key is rejected', bad_auth.returncode == 255 and 'Permission denied' in bad_auth.stderr,
       {'exit_code': bad_auth.returncode, 'stderr': bad_auth.stderr.strip()})

for role in roles:
    info = subprocess.check_output([VBOX, 'showvminfo', 'Capstone-' + role, '--machinereadable'], text=True)
    modes = dict(re.findall(r'^nic(\d+)="([^"]+)"', info, re.M))
    expected = {'1': 'hostonly', '2': 'intnet', '3': 'intnet'} if role == 'Firewall' else {'1': 'intnet'}
    active = {key: value for key, value in modes.items() if value != 'none'}
    record(role + ': no NAT, bridge, or extra adapter', active == expected, active)

report = {'recorded_at': datetime.now().astimezone().isoformat(), 'checks': checks, 'evidence': evidence,
          'limitations': ['Local lab only; no public Internet or OCI test.', 'Database simulators are not installed.',
                          'Three distinct remote network clients have not been tested.', 'Reboot persistence is configured but has not been exercised by this test run.']}
destination = Path(__file__).parent / 'isolation-results.json'
destination.write_text(json.dumps(report, indent=2))
print(f'{sum(item["passed"] for item in checks)}/{len(checks)} checks passed. Report: {destination}')
if not all(item['passed'] for item in checks):
    raise SystemExit(1)
