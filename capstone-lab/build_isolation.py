"""Build offline, key-authenticated Ubuntu seeds; credentials stay on F:."""
import base64
import io
import json
from pathlib import Path
import secrets
import subprocess
import sys

sys.path.insert(0, r'F:\Capstone-DMZ-Lab\tools')
import pycdlib

ROOT = Path(r'F:\Capstone-DMZ-Lab')
PRIVATE = ROOT / 'private'
VBOX = r'C:\Program Files\Oracle\VirtualBox\VBoxManage.exe'
KEY = PRIVATE / 'admin-ed25519'
if not KEY.exists():
    subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', str(KEY)], check=True)
public_key = KEY.with_suffix('.pub').read_text().strip()

def info(name):
    text = subprocess.check_output([VBOX, 'showvminfo', name, '--machinereadable'], text=True)
    return dict(line.split('=', 1) for line in text.splitlines() if '=' in line)

def mac(value):
    value = value.strip('"').lower()
    return ':'.join(value[i:i+2] for i in range(0, 12, 2))

def rules(role):
    if role == 'Firewall':
        return '''flush ruleset
table inet capstone {
 counter input_denied {}
 counter output_denied {}
 counter dmz_management_denied {}
 counter dmz_private_denied {}
 counter dmz_host_denied {}
 counter forward_denied {}
 chain input {
  type filter hook input priority 0; policy drop;
  iifname "lo" accept
  ct state invalid counter name input_denied drop
  ct state established,related accept
  iifname "mgmt0" ip saddr 192.168.57.1 ip daddr 192.168.57.10 tcp dport 22 ct state new accept
  iifname "dmz0" counter name dmz_management_denied drop
  counter name input_denied drop
 }
 chain forward {
  type filter hook forward priority 0; policy drop;
  iifname "dmz0" ip daddr 10.20.20.0/24 counter name dmz_private_denied drop
  iifname "dmz0" ip daddr 192.168.57.0/24 counter name dmz_host_denied drop
  counter name forward_denied drop
 }
 chain output {
  type filter hook output priority 0; policy drop;
  oifname "lo" accept
  ct state established,related accept
  oifname "dmz0" ip daddr 10.20.10.10 tcp dport {22,18080} accept
  oifname "protected0" ip daddr 10.20.20.10 tcp dport {22,18080} accept
  counter name output_denied drop
 }
}
'''
    address = '10.20.10.10' if role == 'DMZ' else '10.20.20.10'
    gateway = '10.20.10.1' if role == 'DMZ' else '10.20.20.1'
    return f'''flush ruleset
table inet capstone {{
 counter input_denied {{}}
 counter output_denied {{}}
 chain input {{
  type filter hook input priority 0; policy drop;
  iifname "lo" accept
  ct state invalid counter name input_denied drop
  ct state established,related accept
  iifname "lab0" ip saddr {gateway} ip daddr {address} tcp dport {{22,18080}} ct state new accept
  counter name input_denied drop
 }}
 chain forward {{ type filter hook forward priority 0; policy drop; }}
 chain output {{
  type filter hook output priority 0; policy drop;
  oifname "lo" accept
  ct state established,related accept
  counter name output_denied drop
 }}
}}
'''

def write_entry(path, content, mode='0644'):
    encoded = base64.b64encode(content.encode()).decode()
    return f"  - path: {path}\n    permissions: '{mode}'\n    encoding: b64\n    content: {encoded}\n"

script = '''#!/bin/bash
set -euo pipefail
trap 'echo CAPSTONE_ISOLATION_FAILED > /dev/ttyS0' ERR
command -v nft >/dev/null
command -v sshd >/dev/null
sysctl --system >/var/log/capstone-sysctl.log 2>&1
nft -c -f /etc/nftables.conf
nft -f /etc/nftables.conf
systemctl enable nftables.service
systemctl disable --now ssh.socket || true
install -d -m 0755 /run/sshd
/usr/sbin/sshd -t
systemctl enable --now ssh.service
systemctl restart ssh.service
mkdir -p /var/lib/capstone-fixture
printf 'Synthetic capstone isolation fixture\\n' > /var/lib/capstone-fixture/index.html
systemctl daemon-reload
systemctl enable --now capstone-fixture.service
test -f /etc/netplan/60-capstone.yaml
rm -f /etc/netplan/50-cloud-init.yaml
netplan generate
netplan apply
echo CAPSTONE_ISOLATION_READY > /dev/ttyS0
printf 'CAPSTONE_HOSTKEY ' > /dev/ttyS0
cat /etc/ssh/ssh_host_ed25519_key.pub > /dev/ttyS0
'''
fixture = '''[Unit]
Description=Synthetic capstone isolation test fixture
After=network.target nftables.service
Requires=nftables.service
[Service]
User=nobody
Group=nogroup
WorkingDirectory=/var/lib/capstone-fixture
ExecStart=/usr/bin/python3 -m http.server 18080 --bind 0.0.0.0
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
MemoryMax=64M
TasksMax=16
[Install]
WantedBy=multi-user.target
'''
readme = {}
for role in ('Firewall', 'DMZ', 'Protected'):
    name = 'Capstone-' + role
    vm = info(name)
    if vm['VMState'] != '"poweroff"':
        raise SystemExit(name + ' must be powered off')
    iso_path = PRIVATE / (name + '-isolation-v1.iso')
    if iso_path.exists():
        raise SystemExit('Seed already exists; do not overwrite: ' + str(iso_path))
    if role == 'Firewall':
        interfaces = [('mgmt0', '192.168.57.10/24'), ('dmz0', '10.20.10.1/24'), ('protected0', '10.20.20.1/24')]
    else:
        interfaces = [('lab0', '10.20.10.10/24' if role == 'DMZ' else '10.20.20.10/24')]
    network = 'version: 2\nethernets:\n'
    for index, (device, address) in enumerate(interfaces, 1):
        network += f'''  {device}:
    match:
      macaddress: "{mac(vm['macaddress' + str(index)])}"
    set-name: {device}
    dhcp4: false
    dhcp6: false
    accept-ra: false
    link-local: []
    optional: true
    addresses: [{address}]
'''
        if role != 'Firewall':
            gateway = address.split('/')[0].rsplit('.', 1)[0] + '.1'
            network += f'    routes:\n      - to: default\n        via: {gateway}\n'
    sysctl = f'''net.ipv4.ip_forward={1 if role == 'Firewall' else 0}
net.ipv6.conf.all.disable_ipv6=1
net.ipv6.conf.default.disable_ipv6=1
net.ipv6.conf.lo.disable_ipv6=1
net.ipv4.conf.all.accept_redirects=0
net.ipv4.conf.default.accept_redirects=0
net.ipv4.conf.all.send_redirects=0
net.ipv4.conf.default.send_redirects=0
net.ipv4.conf.all.accept_source_route=0
net.ipv4.conf.default.accept_source_route=0
'''
    ssh = '''PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
PubkeyAuthentication yes
AllowUsers capstone
X11Forwarding no
AllowAgentForwarding no
PermitTunnel no
'''
    if role == 'Firewall':
        ssh += 'AllowTcpForwarding local\nPermitOpen 10.20.10.10:22 10.20.20.10:22\n'
    else:
        ssh += 'AllowTcpForwarding no\n'
    login = PRIVATE / (name + '-login.txt')
    if login.exists():
        password = next(line.removeprefix('Password: ') for line in login.read_text().splitlines() if line.startswith('Password: '))
    else:
        password = secrets.token_urlsafe(24)
        login.write_text(f'VM: {name}\nUsername: capstone\nPassword: {password}\nConsole only; SSH requires the private key.\n')
    files = write_entry('/etc/nftables.conf', rules(role))
    files += write_entry('/etc/sysctl.d/99-capstone-isolation.conf', sysctl)
    files += write_entry('/etc/ssh/sshd_config.d/00-capstone.conf', ssh)
    files += write_entry('/etc/netplan/60-capstone.yaml', 'network:\n' + ''.join('  ' + line + '\n' for line in network.splitlines()), '0600')
    files += write_entry('/etc/systemd/system/capstone-fixture.service', fixture)
    files += write_entry('/usr/local/sbin/capstone-isolation-setup', script, '0700')
    files += write_entry('/usr/local/lib/capstone/probe.py', (Path(__file__).parent / 'probe.py').read_text(), '0700')
    files += write_entry('/etc/cloud/cloud.cfg.d/99-capstone-offline.cfg', 'network:\n  config: disabled\n')
    data = f'''#cloud-config
hostname: capstone-{role.lower()}
manage_etc_hosts: true
disable_root: true
ssh_pwauth: false
package_update: false
package_upgrade: false
users:
  - name: capstone
    groups: [sudo]
    shell: /bin/bash
    lock_passwd: false
    sudo: ['ALL=(ALL) NOPASSWD: ALL']
    ssh_authorized_keys:
      - {public_key}
chpasswd:
  expire: false
  users:
    - name: capstone
      password: {password}
      type: text
write_files:
{files}runcmd:
  - [/usr/local/sbin/capstone-isolation-setup]
'''
    # NoCloud network data must be applied before network.target, even on an already booted image.
    metadata = f'instance-id: capstone-isolation-{role.lower()}-v1\nlocal-hostname: capstone-{role.lower()}\n'
    iso = pycdlib.PyCdlib()
    iso.new(interchange_level=3, joliet=3, rock_ridge='1.09', vol_ident='CIDATA')
    streams = []
    for iso_name, real_name, text in [('USERDATA.;1', 'user-data', data), ('METADATA.;1', 'meta-data', metadata), ('NETWORK.;1', 'network-config', network)]:
        payload = text.encode()
        stream = io.BytesIO(payload)
        streams.append(stream)
        iso.add_fp(stream, len(payload), iso_path='/' + iso_name, rr_name=real_name, joliet_path='/' + real_name)
    iso.write(str(iso_path))
    iso.close()
    readme[name] = {'interfaces': interfaces, 'seed': str(iso_path)}
    (ROOT / (name + '-nftables.conf')).write_text(rules(role))
(ROOT / 'isolation-plan.json').write_text(json.dumps(readme, indent=2))
print('Three isolation seeds created. No credentials printed.')
