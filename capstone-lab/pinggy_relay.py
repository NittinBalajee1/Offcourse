"""Start/stop one temporary, pinned Pinggy relay to forwarding-only SSH."""
from datetime import datetime, timedelta, timezone
import json
import ipaddress
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time

HERE = Path(__file__).parent
PRIVATE = Path(r'F:\Capstone-DMZ-Lab\private')
STATE = PRIVATE / 'pinggy-process.json'
PUBLIC = HERE / 'relay-status.json'

def ticks(pid):
    command = f"$p=Get-Process -Id {int(pid)} -ErrorAction Stop; if($p.ProcessName -ne 'ssh'){{exit 2}}; $p.StartTime.ToUniversalTime().Ticks"
    result = subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',command],capture_output=True,text=True)
    return result.stdout.strip() if result.returncode == 0 else None

def alive(state):
    return bool(state.get('start_ticks')) and ticks(state['pid']) == state['start_ticks']

action = sys.argv[1] if len(sys.argv) > 1 else 'status'
if action in {'status','stop'}:
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    running = bool(state) and alive(state)
    if action == 'stop' and running:
        command = f"$p=Get-Process -Id {int(state['pid'])} -ErrorAction Stop; if($p.ProcessName -eq 'ssh' -and $p.StartTime.ToUniversalTime().Ticks -eq {int(state['start_ticks'])}){{Stop-Process -Id $p.Id}}else{{exit 2}}"
        subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',command],check=True)
        state['stopped_at'] = datetime.now(timezone.utc).isoformat()
        STATE.write_text(json.dumps(state,indent=2))
        if PUBLIC.exists():
            public = json.loads(PUBLIC.read_text()); public['status']='stopped'; PUBLIC.write_text(json.dumps(public,indent=2))
        print('Stopped only the recorded Pinggy relay process. Local simulators remain running.')
    else:
        print('Relay process running: '+str(running))
        if running:
            print('Endpoint: '+state['endpoint'])
    raise SystemExit(0)
if action != 'start':
    raise SystemExit('Usage: python pinggy_relay.py start|status|stop')
if STATE.exists() and alive(json.loads(STATE.read_text())):
    raise SystemExit('This relay is already running; use status or stop first.')
restriction = json.loads((HERE/'team-restriction-results.json').read_text())
clients = json.loads((HERE/'simulator-results.json').read_text())
if not restriction['passed'] or clients['error'] is not None or clients.get('access_path') not in {'capstone-team-local','capstone-team-public'}:
    raise SystemExit('Run the restricted-account and local team-client tests before publishing.')
pin = subprocess.run(['ssh-keygen','-lf',str(PRIVATE/'pinggy-known_hosts'),'-E','sha256'],capture_output=True,text=True)
if pin.returncode or 'SHA256:nFd5rfJMGuZXvfeRzJ/BtT3TfksAxTWMajcrHRcI7AM' not in pin.stdout:
    raise SystemExit('Missing or incorrect published Pinggy host-key pin')
with socket.create_connection(('192.168.57.10',2222),timeout=3) as listener:
    if not listener.recv(128).startswith(b'SSH-2.0-'):
        raise SystemExit('Restricted SSH listener is not ready')
started = datetime.now(timezone.utc)
log_path = PRIVATE/'pinggy-relay.log'
log = open(log_path,'wb')
provider_key = PRIVATE/'pinggy-provider-ed25519'
if not provider_key.exists():
    subprocess.run(['ssh-keygen','-q','-t','ed25519','-N','','-f',str(provider_key)],check=True)
command = ['ssh','-F','NUL','-4','-T','-p','443',
    '-o','StrictHostKeyChecking=yes','-o','UserKnownHostsFile='+str(PRIVATE/'pinggy-known_hosts'),
    '-o','GlobalKnownHostsFile=NUL','-o','HostKeyAlgorithms=rsa-sha2-512,rsa-sha2-256',
    '-o','BatchMode=yes','-o','PreferredAuthentications=publickey','-o','PubkeyAuthentication=yes',
    '-o','IdentitiesOnly=yes','-i',str(provider_key),
    '-o','ConnectTimeout=10','-o','ServerAliveInterval=30','-o','ServerAliveCountMax=2',
    '-o','ExitOnForwardFailure=yes','-R','0:192.168.57.10:2222','tcp@free.pinggy.io']
process = subprocess.Popen(command,stdin=subprocess.DEVNULL,stdout=log,stderr=log,
                           creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
state = {'pid':process.pid,'start_ticks':ticks(process.pid),'started_at':started.isoformat()}
STATE.write_text(json.dumps(state,indent=2))
endpoint = None
for _ in range(40):
    if process.poll() is not None:
        break
    text = log_path.read_text(errors='replace')
    text = re.sub(r'\x1b\[[0-9;?]*[A-Za-z]','',text)
    match = re.search(r'tcp://([A-Za-z0-9.-]+):(\d{1,5})',text)
    if match:
        endpoint = (match.group(1),int(match.group(2)))
        break
    time.sleep(1)
if not endpoint:
    if process.poll() is None:
        process.terminate(); process.wait(timeout=5)
    log.close()
    raise SystemExit('No public endpoint created. Relay stopped; inspect private pinggy-relay.log.')
provider_host,port=endpoint
if not 1<=port<=65535 or not provider_host.endswith(('.pinggy.link','.pinggy-free.link')):
    process.terminate(); process.wait(timeout=5)
    raise SystemExit('Unexpected relay endpoint; stopped for review')
# Use the relay edge IP in client material: provider-generated names can contain
# origin connection metadata. Never publish that generated name in project files.
host = socket.gethostbyname(provider_host)
origin = re.search(r'-(\d{1,3})-(\d{1,3})-(\d{1,3})-(\d{1,3})\.',provider_host)
if not ipaddress.ip_address(host).is_global or (origin and host == '.'.join(origin.groups())):
    process.terminate(); process.wait(timeout=5)
    raise SystemExit('Could not establish a distinct public relay-server address')
client = (PRIVATE/'team-ssh-config').read_text()
client = client.replace('Host capstone-team-local','Host capstone-team-public').replace('HostName 192.168.57.10','HostName '+host).replace('Port 2222','Port '+str(port))
(PRIVATE/'team-public-ssh-config').write_text(client)
state['endpoint']=f'{host}:{port}'
state['provider_hostname_private']=provider_host
STATE.write_text(json.dumps(state,indent=2))
public = {'status':'running','endpoint':state['endpoint'],'host':host,'port':port,'username':'capstone-team',
    'started_at_utc':started.isoformat(),
    'expected_expiry_ist':(started+timedelta(minutes=60)).astimezone(timezone(timedelta(hours=5,minutes=30))).isoformat(),
    'target':'Forwarding-only SSH; database ports are not directly relayed',
    'independent_remote_teammate_tested':False}
PUBLIC.write_text(json.dumps(public,indent=2))
log.close()
print('Temporary public SSH relay: '+state['endpoint'])
print('Private owner client configuration: '+str(PRIVATE/'team-public-ssh-config'))
print('Expected free-session expiry (India): '+public['expected_expiry_ist'])
