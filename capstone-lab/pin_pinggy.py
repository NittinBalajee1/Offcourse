"""Pin Pinggy's documented RSA fingerprint before allowing any forwarding."""
from pathlib import Path
import subprocess

private = Path(r'F:\Capstone-DMZ-Lab\private')
candidate = private / 'pinggy-hostkey-candidate'
known = private / 'pinggy-known_hosts'
expected = 'SHA256:nFd5rfJMGuZXvfeRzJ/BtT3TfksAxTWMajcrHRcI7AM'
# This first connection has no forwarding, session, password or private-key authentication.
# It only records the public host key, which must match the independently published pin.
if not candidate.exists() or not candidate.read_text().strip():
    try:
        subprocess.run(['ssh','-F','NUL','-4','-N','-p','443','-o','ConnectTimeout=5',
            '-o','StrictHostKeyChecking=accept-new','-o','UserKnownHostsFile='+str(candidate),
            '-o','GlobalKnownHostsFile=NUL','-o','HostKeyAlgorithms=rsa-sha2-512,rsa-sha2-256',
            '-o','PreferredAuthentications=none','-o','PubkeyAuthentication=no','-o','BatchMode=yes',
            'tcp@free.pinggy.io'],capture_output=True,timeout=8)
    except subprocess.TimeoutExpired:
        pass
result = subprocess.run(['ssh-keygen','-lf',str(candidate),'-E','sha256'],capture_output=True,text=True)
lines = result.stdout.splitlines()
if result.returncode or not lines or any(expected not in line for line in lines):
    raise SystemExit('Pinggy host key does not match the published fingerprint; relay remains disabled')
known.write_text(candidate.read_text())
print('Verified and pinned Pinggy RSA host key: '+expected)
