"""Deploy simulator code and hashed credentials to the offline DMZ over SSH."""
import base64
import hashlib
import hmac
import io
import json
from pathlib import Path
import re
import secrets
import shlex
import subprocess
import tarfile
import zipfile

HERE = Path(__file__).parent
ROOT = Path(r'F:\Capstone-DMZ-Lab')
PRIVATE = ROOT / 'private'
SSH_CONFIG = PRIVATE / 'ssh-config'

def ssh(role, command, data=None, timeout=120):
    result = subprocess.run(['ssh', '-F', str(SSH_CONFIG), 'capstone-' + role, 'set -e; ' + command],
                            input=data, capture_output=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError(role + ': ' + result.stderr.decode(errors='replace'))
    return result.stdout

def put(role, path, data):
    ssh(role, 'sudo -n tee ' + shlex.quote(path) + ' >/dev/null', data.encode())

credential_path = PRIVATE / 'simulator-client.json'
if credential_path.exists():
    credentials = json.loads(credential_path.read_text())
else:
    credentials = {engine: {role: {'username': 'project_' + role, 'password': secrets.token_urlsafe(24)}
                           for role in ['reader', 'writer']} for engine in ['mongo', 'redis']}
    credential_path.write_text(json.dumps(credentials, indent=2))

vendor = ROOT / 'linux-vendor'
vendor.mkdir(exist_ok=True)
wheels = sorted((ROOT / 'wheels').glob('*.whl'))
if not any(path.name.startswith('pymongo-') for path in wheels):
    raise SystemExit('Download Linux PyMongo wheels first')
manifest = []
for wheel in wheels:
    with zipfile.ZipFile(wheel) as archive:
        for member in archive.namelist():
            if member.startswith('/') or '..' in Path(member).parts:
                raise SystemExit('Unsafe dependency archive path')
        archive.extractall(vendor)
    manifest.append({'wheel': wheel.name, 'sha256': hashlib.sha256(wheel.read_bytes()).hexdigest()})
(HERE / 'simulator-dependencies.json').write_text(json.dumps(manifest, indent=2))

ssh('dmz', "sudo -n install -d -m 0755 /opt/capstone-sim /etc/capstone-sim; "
    "for engine in mongo redis; do id -u capstone-$engine >/dev/null 2>&1 || "
    "sudo -n useradd --system --no-create-home --home-dir /var/lib/capstone-$engine "
    "--shell /usr/sbin/nologin capstone-$engine; done")
buffer = io.BytesIO()
with tarfile.open(fileobj=buffer, mode='w:gz') as archive:
    archive.add(vendor, arcname='vendor')
    for source in (HERE / 'simulators').glob('*.py'):
        archive.add(source, arcname=source.name)
ssh('dmz', 'sudo -n tar -xzf - --no-same-owner --no-same-permissions -C /opt/capstone-sim', buffer.getvalue())

for engine in ['mongo', 'redis']:
    accounts = {}
    for role, client in credentials[engine].items():
        salt = secrets.token_bytes(16)
        iterations = 15000
        salted = hashlib.pbkdf2_hmac('sha256', client['password'].encode(), salt, iterations)
        account = {'role': role, 'salt': base64.b64encode(salt).decode(), 'iterations': iterations}
        if engine == 'mongo':
            client_key = hmac.digest(salted, b'Client Key', 'sha256')
            account['stored_key'] = base64.b64encode(hashlib.sha256(client_key).digest()).decode()
            account['server_key'] = base64.b64encode(hmac.digest(salted, b'Server Key', 'sha256')).decode()
        else:
            account['verifier'] = base64.b64encode(salted).decode()
        accounts[client['username']] = account
    config = {'bind': '10.20.10.10', 'state': '/var/lib/capstone-' + engine + '/state.json', 'users': accounts}
    put('dmz', '/etc/capstone-sim/' + engine + '.json', json.dumps(config))
    script = 'mongo.py' if engine == 'mongo' else 'redis_sim.py'
    memory = '160M' if engine == 'mongo' else '96M'
    unit = f'''[Unit]
Description=Capstone {engine} protocol simulator (synthetic data only)
After=network-online.target nftables.service
Requires=nftables.service
Wants=network-online.target
StartLimitIntervalSec=60
StartLimitBurst=3
[Service]
Type=simple
User=capstone-{engine}
Group=capstone-{engine}
WorkingDirectory=/opt/capstone-sim
Environment=PYTHONPATH=/opt/capstone-sim/vendor
Environment=PYTHONDONTWRITEBYTECODE=1
Environment=PYTHONUNBUFFERED=1
ExecStart=/usr/bin/python3 /opt/capstone-sim/{script} /etc/capstone-sim/{engine}.json
StateDirectory=capstone-{engine}
StateDirectoryMode=0700
UMask=0077
Restart=on-failure
RestartSec=3
TimeoutStopSec=10
MemoryMax={memory}
CPUQuota=25%
TasksMax=32
LimitNOFILE=128
LimitCORE=0
NoNewPrivileges=true
PrivateTmp=true
PrivateDevices=true
ProtectSystem=strict
ProtectHome=true
ProtectKernelTunables=true
ProtectKernelModules=true
ProtectControlGroups=true
RestrictSUIDSGID=true
RestrictNamespaces=true
RestrictAddressFamilies=AF_INET AF_UNIX
CapabilityBoundingSet=
AmbientCapabilities=
LockPersonality=true
LogRateLimitIntervalSec=30
LogRateLimitBurst=20
[Install]
WantedBy=multi-user.target
'''
    put('dmz', '/etc/systemd/system/capstone-' + engine + '.service', unit)
    ssh('dmz', f'sudo -n chown root:capstone-{engine} /etc/capstone-sim/{engine}.json; '
        f'sudo -n chmod 0640 /etc/capstone-sim/{engine}.json')

ssh('dmz', 'sudo -n chown -R root:root /opt/capstone-sim; sudo -n chmod -R go-w /opt/capstone-sim; '
    'sudo -n systemctl daemon-reload; sudo -n systemctl enable --now capstone-mongo capstone-redis; '
    'sudo -n systemctl restart capstone-mongo capstone-redis; '
    'sudo -n systemctl is-active --quiet capstone-mongo; sudo -n systemctl is-active --quiet capstone-redis')
print('Both unprivileged simulator services installed.', flush=True)

for role, pattern in [
    ('dmz', r'(iifname "lab0" ip saddr 10\.20\.10\.1 ip daddr 10\.20\.10\.10 tcp dport )\{22,18080\}'),
    ('firewall', r'(oifname "dmz0" ip daddr 10\.20\.10\.10 tcp dport )\{22,18080\}'),
]:
    before = ssh(role, 'sudo -n cat /etc/nftables.conf').decode()
    updated, count = re.subn(pattern, r'\g<1>{22,6379,27017}', before)
    # Idempotent rerun only if this exact reviewed update is already in place.
    if count != 1 and '{22,6379,27017}' not in before:
        raise RuntimeError(role + ': unexpected firewall configuration; refusing to broaden rules')
    put(role, '/etc/nftables.simulators.candidate', updated)
    ssh(role, 'sudo -n nft -c -f /etc/nftables.simulators.candidate')
    ssh(role, 'sudo -n test -f /etc/nftables.pre-simulator.conf || sudo -n cp /etc/nftables.conf /etc/nftables.pre-simulator.conf')
    # Keep dependencies sequential: validation must succeed before any replacement.
    ssh(role, 'sudo -n install -m 0644 /etc/nftables.simulators.candidate /etc/nftables.conf && sudo -n nft -f /etc/nftables.conf')
    (HERE / 'firewall-configs' / (role + '.nft')).write_text(updated)

before = ssh('firewall', 'sudo -n cat /etc/ssh/sshd_config.d/00-capstone.conf').decode()
old = 'PermitOpen 10.20.10.10:22 10.20.20.10:22'
new = old + ' 10.20.10.10:6379 10.20.10.10:27017'
if new not in before:
    if old not in before:
        raise RuntimeError('Unexpected SSH relay configuration')
    put('firewall', '/etc/ssh/sshd_config.d/00-capstone.conf', before.replace(old, new))
ssh('firewall', 'sudo -n /usr/sbin/sshd -t && sudo -n systemctl reload ssh')
for role in ['dmz', 'firewall']:
    ssh(role, 'sudo -n systemctl disable --now capstone-fixture.service')
print('Only authorized firewall-to-DMZ database ports allowed; SSH relay updated; obsolete fixtures retired.', flush=True)
print('Credentials saved only in the private F: folder. No engine or Internet adapter installed.')
