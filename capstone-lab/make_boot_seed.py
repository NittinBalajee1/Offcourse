"""Create a private NoCloud seed on F:, without storing credentials in OneDrive."""
import io
import json
from pathlib import Path
import secrets
import sys

sys.path.insert(0, r"F:\Capstone-DMZ-Lab\tools")
import pycdlib

root = Path(r"F:\Capstone-DMZ-Lab\private")
if not root.is_dir():
    raise SystemExit("Create and restrict the private directory before running this script.")
name = "Capstone-DMZ"
repair = '--offline-repair' in sys.argv
destination = root / (name + ('-seed-v2.iso' if repair else '-seed.iso'))
login = root / (name + "-login.txt")
if destination.exists() or (login.exists() and not repair):
    raise SystemExit("Seed or login file already exists; inspect rather than overwrite.")
password = (next(line.removeprefix('Password: ') for line in login.read_text().splitlines()
                 if line.startswith('Password: ')) if repair else secrets.token_urlsafe(24))
user_data = f"""#cloud-config
hostname: capstone-dmz
manage_etc_hosts: true
disable_root: true
ssh_pwauth: false
package_update: false
package_upgrade: false
users:
  - name: capstone
    gecos: Capstone Lab Administrator
    groups: [sudo]
    shell: /bin/bash
    lock_passwd: false
    sudo: ['ALL=(ALL) ALL']
chpasswd:
  expire: false
  users:
    - name: capstone
      password: {password}
      type: text
bootcmd:
  - [systemctl, mask, systemd-networkd-wait-online.service]
write_files:
  - path: /etc/cloud/cloud.cfg.d/99-capstone-offline.cfg
    permissions: '0644'
    content: |
      network:
        config: disabled
runcmd:
  - [sh, -c, 'id capstone > /dev/ttyS0; cat /etc/os-release > /dev/ttyS0; echo CAPSTONE_FIRST_BOOT_READY > /dev/ttyS0']
final_message: 'Capstone offline Ubuntu setup completed after $UPTIME seconds'
"""
metadata = 'instance-id: capstone-dmz-20261112-' + ('v2' if repair else 'v1') + '\nlocal-hostname: capstone-dmz\n'
network = '''version: 2
ethernets:
  lab:
    match:
      name: "en*"
    dhcp4: false
    dhcp6: false
    accept-ra: false
    link-local: []
    optional: true
    addresses: [10.20.10.10/24]
'''
iso = pycdlib.PyCdlib()
iso.new(interchange_level=3, joliet=3, rock_ridge='1.09', vol_ident='CIDATA')
buffers = []
for iso_name, real_name, content in [
    ('USERDATA.;1', 'user-data', user_data),
    ('METADATA.;1', 'meta-data', metadata),
    ('NETWORK.;1', 'network-config', network),
]:
    data = content.encode()
    stream = io.BytesIO(data)
    buffers.append(stream)
    iso.add_fp(stream, len(data), iso_path='/' + iso_name,
               rr_name=real_name, joliet_path='/' + real_name)
iso.write(str(destination))
iso.close()
if not repair:
    login.write_text('VM: Capstone-DMZ\nUsername: capstone\nPassword: ' + password +
                 '\nConsole login only. Keep this file out of OneDrive.\n', encoding='utf-8')
print('Created private first-boot ISO and console login file. Password not printed.')
