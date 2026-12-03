"""Enroll only a supplied teammate PUBLIC key; never generates or copies their private key."""
import base64
from pathlib import Path
import re
import struct
import subprocess
import sys

if len(sys.argv) != 2:
    raise SystemExit('Usage: python enroll_team_key.py path-to-teammate.pub')
path = Path(sys.argv[1])
parts = path.read_text().strip().split()
if len(parts) < 2 or parts[0] != 'ssh-ed25519':
    raise SystemExit('Expected an Ed25519 public key, never a private-key file')
try:
    blob = base64.b64decode(parts[1], validate=True)
except ValueError:
    raise SystemExit('Invalid public-key encoding')
if len(blob) != 51 or blob[:15] != struct.pack('>I',11)+b'ssh-ed25519' or blob[15:19] != struct.pack('>I',32):
    raise SystemExit('Invalid Ed25519 public-key structure')
config = r'F:\Capstone-DMZ-Lab\private\ssh-config'
def run(command, data=None):
    result = subprocess.run(['ssh','-F',config,'capstone-firewall',command],input=data,capture_output=True,timeout=45)
    if result.returncode:
        raise SystemExit(result.stderr.decode(errors='replace'))
    return result.stdout.decode()
existing = run('sudo -n cat /etc/ssh/capstone-team/authorized_keys')
if parts[1] in existing:
    print('Public key is already authorized.')
else:
    label = re.sub(r'[^A-Za-z0-9_-]','_',path.stem)[:50]
    line = 'restrict,port-forwarding,permitopen="10.20.10.10:6379",permitopen="10.20.10.10:27017" ssh-ed25519 '+parts[1]+' '+label+'\n'
    run('sudo -n tee /etc/ssh/capstone-team/authorized_keys >/dev/null',(existing.rstrip()+'\n'+line).encode())
    print('Enrolled one public key for database forwarding only. No shell, sudo or private key was granted.')
