"""Install a separate forwarding-only SSH listener; do not publish admin SSH."""
from pathlib import Path
import re
import shlex
import subprocess

HERE = Path(__file__).parent
PRIVATE = Path(r'F:\Capstone-DMZ-Lab\private')
CONFIG = PRIVATE / 'ssh-config'
KEY = PRIVATE / 'relay-owner-ed25519'

def ssh(command, data=None):
    result = subprocess.run(['ssh', '-F', str(CONFIG), 'capstone-firewall', 'set -e; ' + command],
                            input=data.encode() if data is not None else None, capture_output=True, timeout=45)
    if result.returncode:
        raise RuntimeError(result.stderr.decode(errors='replace').strip())
    return result.stdout.decode()

def put(path, data):
    ssh('sudo -n tee ' + shlex.quote(path) + ' >/dev/null', data)

if not KEY.exists():
    subprocess.run(['ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-f', str(KEY)], check=True)
public = KEY.with_suffix('.pub').read_text().strip()
ssh("id -u capstone-team >/dev/null 2>&1 || sudo -n useradd --system --no-create-home "
    "--home-dir /var/lib/capstone-team --shell /usr/sbin/nologin --password '*' capstone-team")
ssh('sudo -n install -d -m 0755 /etc/ssh/capstone-team')
authorized = 'restrict,port-forwarding,permitopen="10.20.10.10:6379",permitopen="10.20.10.10:27017" ' + public
existing = ssh('sudo -n cat /etc/ssh/capstone-team/authorized_keys 2>/dev/null || true').replace('\r', '')
if public.split()[1] not in existing:
    put('/etc/ssh/capstone-team/authorized_keys', existing.rstrip() + '\n' + authorized + '\n')
else:
    put('/etc/ssh/capstone-team/authorized_keys', existing)
ssh('sudo -n chown -R root:root /etc/ssh/capstone-team; sudo -n chmod 0644 /etc/ssh/capstone-team/authorized_keys')
daemon = '''Port 2222
ListenAddress 192.168.57.10
AddressFamily inet
HostKey /etc/ssh/ssh_host_ed25519_key
PidFile /run/capstone-team-sshd.pid
AuthorizedKeysFile /etc/ssh/capstone-team/authorized_keys
StrictModes yes
AllowUsers capstone-team
AuthenticationMethods publickey
PubkeyAuthentication yes
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitEmptyPasswords no
PermitRootLogin no
UsePAM yes
AllowTcpForwarding local
AllowStreamLocalForwarding no
PermitOpen 10.20.10.10:6379 10.20.10.10:27017
PermitListen none
GatewayPorts no
MaxSessions 0
PermitTTY no
PermitUserRC no
X11Forwarding no
AllowAgentForwarding no
PermitTunnel no
MaxAuthTries 3
MaxStartups 3:30:6
LoginGraceTime 20
ClientAliveInterval 30
ClientAliveCountMax 2
LogLevel VERBOSE
'''
put('/etc/ssh/sshd_config_capstone_team', daemon)
ssh('sudo -n /usr/sbin/sshd -t -f /etc/ssh/sshd_config_capstone_team')
unit = '''[Unit]
Description=Capstone forwarding-only team SSH
After=network-online.target nftables.service
Requires=nftables.service
Wants=network-online.target
[Service]
Type=simple
ExecStartPre=/usr/bin/install -d -m 0755 /run/sshd
ExecStart=/usr/sbin/sshd -D -e -f /etc/ssh/sshd_config_capstone_team
Restart=on-failure
RestartSec=3
MemoryMax=96M
CPUQuota=15%
TasksMax=32
LimitNOFILE=128
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ProtectKernelTunables=true
ProtectKernelModules=true
ProtectControlGroups=true
RestrictNamespaces=true
RestrictAddressFamilies=AF_INET AF_UNIX AF_NETLINK
NoNewPrivileges=true
ReadWritePaths=/run
[Install]
WantedBy=multi-user.target
'''
put('/etc/systemd/system/capstone-team-ssh.service', unit)
before = ssh('sudo -n cat /etc/nftables.conf')
rule = '  iifname "mgmt0" ip saddr 192.168.57.1 ip daddr 192.168.57.10 tcp dport 2222 ct state new accept\n'
if rule.strip() not in before:
    marker = '  iifname "dmz0" counter name dmz_management_denied drop'
    if before.count(marker) != 1:
        raise RuntimeError('Unexpected firewall policy; refusing changes')
    put('/etc/nftables.team.candidate', before.replace(marker, rule + marker))
    ssh('sudo -n nft -c -f /etc/nftables.team.candidate')
    ssh('sudo -n test -f /etc/nftables.pre-team.conf || sudo -n cp /etc/nftables.conf /etc/nftables.pre-team.conf')
    ssh('sudo -n install -m 0644 /etc/nftables.team.candidate /etc/nftables.conf; sudo -n nft -f /etc/nftables.conf')
ssh('sudo -n systemctl daemon-reload; sudo -n systemctl enable --now capstone-team-ssh; '
    'sudo -n systemctl restart capstone-team-ssh; sudo -n systemctl is-active --quiet capstone-team-ssh')
client = f'''Host capstone-team-local
 HostName 192.168.57.10
 Port 2222
 User capstone-team
 IdentityFile {KEY.as_posix()}
 IdentitiesOnly yes
 BatchMode yes
 StrictHostKeyChecking yes
 HostKeyAlias capstone-firewall
 UserKnownHostsFile {(PRIVATE / 'known_hosts').as_posix()}
 ConnectTimeout 8
 ServerAliveInterval 15
 ServerAliveCountMax 2
'''
(PRIVATE / 'team-ssh-config').write_text(client)
(HERE / 'team-sshd.conf').write_text(daemon)
(HERE / 'firewall-configs' / 'firewall.nft').write_text(ssh('sudo -n cat /etc/nftables.conf'))
print('Forwarding-only SSH ready on management port 2222. Admin port 22 is not a relay target.')
print('Owner test key retained only in the private F: folder. No public relay activated by this script.')
