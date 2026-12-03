"""Verify team SSH cannot become a shell, admin connection or subnet tunnel."""
from datetime import datetime
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).parent
PRIVATE = Path(r'F:\Capstone-DMZ-Lab\private')
config = str(PRIVATE / 'team-ssh-config')
checks = []
def rejected(label, arguments, diagnostic):
    try:
        result = subprocess.run(['ssh', '-F', config, *arguments], capture_output=True, text=True, timeout=12)
        passed = result.returncode != 0 and diagnostic.lower() in result.stderr.lower()
        detail = result.stderr.strip()
    except subprocess.TimeoutExpired:
        passed, detail = False, 'Unexpectedly remained connected'
    checks.append({'test':label,'passed':passed,'actual':detail})
    print(('PASS: ' if passed else 'FAIL: ') + label, flush=True)

rejected('Shell/exec sessions denied', ['capstone-team-local','true'], 'open failed')
for destination in ['192.168.57.1:22','127.0.0.1:22','10.20.20.10:22','10.20.10.10:22','10.20.10.10:18080']:
    rejected('Unauthorized forwarding denied: '+destination, ['-W',destination,'capstone-team-local'], 'administratively prohibited')
rejected('Reverse forwarding denied', ['-N','-o','ExitOnForwardFailure=yes','-R','127.0.0.1:0:10.20.10.10:6379','capstone-team-local'], 'remote port forwarding failed')
rejected('Administrator login denied on published listener', ['-l','capstone','capstone-team-local','true'], 'Permission denied')
bad_key = PRIVATE / 'unauthorized-test-ed25519'
result = subprocess.run(['ssh','-F','NUL','-p','2222','-i',str(bad_key),'-o','IdentitiesOnly=yes',
    '-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=capstone-firewall',
    '-o','UserKnownHostsFile='+str(PRIVATE/'known_hosts'),'-o','ConnectTimeout=5',
    'capstone-team@192.168.57.10','true'],capture_output=True,text=True,timeout=12)
checks.append({'test':'Unauthorized key denied','passed':result.returncode == 255 and 'Permission denied' in result.stderr,'actual':result.stderr.strip()})
admin = subprocess.run(['ssh','-F',str(PRIVATE/'ssh-config'),'capstone-firewall','id -nG capstone-team'],capture_output=True,text=True,timeout=15)
checks.append({'test':'Team account has no sudo group','passed':admin.returncode == 0 and 'sudo' not in admin.stdout.split() and 'root' not in admin.stdout.split(),'actual':admin.stdout.strip()})
report = {'recorded_at':datetime.now().astimezone().isoformat(),'checks':checks,'passed':all(item['passed'] for item in checks)}
(HERE/'team-restriction-results.json').write_text(json.dumps(report,indent=2))
print(f'{sum(item["passed"] for item in checks)}/{len(checks)} SSH restrictions passed')
if not report['passed']:
    raise SystemExit(1)
