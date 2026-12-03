"""Real-client integration, authentication, persistence, and isolation checks."""
from datetime import datetime
import argparse
import json
import os
from pathlib import Path
import socket
import struct
import subprocess
import sys
import time
import uuid

sys.path.insert(0, r'F:\Capstone-DMZ-Lab\client-tools')
import pymongo
import redis

HERE = Path(__file__).parent
PRIVATE = Path(r'F:\Capstone-DMZ-Lab\private')
CONFIG = str(PRIVATE / 'ssh-config')
credentials = json.loads((PRIVATE / 'simulator-client.json').read_text())
checks, evidence = [], {}
parser = argparse.ArgumentParser()
parser.add_argument('--tunnel-config', default=CONFIG)
parser.add_argument('--tunnel-host', default='capstone-firewall')
args = parser.parse_args()

def check(name, passed, actual=None):
    checks.append({'test': name, 'passed': bool(passed), 'actual': actual})
    print(('PASS: ' if passed else 'FAIL: ') + name, flush=True)
    if not passed:
        raise AssertionError(name)

def ssh(role, command):
    result = subprocess.run(['ssh', '-F', CONFIG, 'capstone-' + role, command], capture_output=True, text=True, timeout=60)
    if result.returncode:
        raise RuntimeError(role + ': ' + result.stderr.strip())
    return result.stdout

def probe(role, mode):
    return json.loads(ssh(role, 'sudo -n python3 /usr/local/lib/capstone/probe.py ' + mode))

def mongo(role=None, wrong=False):
    options = dict(host='127.0.0.1', port=27018, directConnection=True, retryWrites=False,
                   serverSelectionTimeoutMS=20000, connectTimeoutMS=10000, socketTimeoutMS=15000, maxPoolSize=4)
    if role:
        account = credentials['mongo'][role]
        options.update(username=account['username'], password='invalid-password' if wrong else account['password'],
                       authSource='capstone', authMechanism='SCRAM-SHA-256')
    return pymongo.MongoClient(**options)

def redis_client(role=None, wrong=False):
    options = dict(host='127.0.0.1', port=16379, protocol=2, decode_responses=True,
                   socket_connect_timeout=10, socket_timeout=10)
    if role:
        account = credentials['redis'][role]
        options.update(username=account['username'], password='invalid-password' if wrong else account['password'])
    return redis.Redis(**options)

def denied(name, operation, exceptions):
    try:
        operation()
    except exceptions:
        check(name, True, 'Expected protocol error returned')
    else:
        check(name, False, 'Unexpected success')

def malformed(port, payload):
    try:
        with socket.create_connection(('127.0.0.1', port), timeout=3) as client:
            client.settimeout(3)
            client.sendall(payload)
            return client.recv(1) == b''
    except (ConnectionResetError, BrokenPipeError):
        return True

# Refuse to hijack a local port owned by another process.
for port in [16379, 27018]:
    with socket.socket() as available:
        available.bind(('127.0.0.1', port))

log = open(PRIVATE / 'simulator-tunnel-test.log', 'wb')
tunnel = subprocess.Popen(['ssh', '-F', args.tunnel_config, '-o', 'ExitOnForwardFailure=yes', '-N',
                           '-L', '127.0.0.1:16379:10.20.10.10:6379',
                           '-L', '127.0.0.1:27018:10.20.10.10:27017', args.tunnel_host],
                          stdout=log, stderr=log,
                          creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
clients = []
error = None
try:
    for _ in range(30):
        if tunnel.poll() is not None:
            raise RuntimeError('SSH tunnel exited; inspect private tunnel log')
        try:
            with socket.create_connection(('127.0.0.1', 27018), timeout=.2):
                break
        except OSError:
            time.sleep(.2)
    writer, reader = mongo('writer'), mongo('reader')
    rw, rr = redis_client('writer'), redis_client('reader')
    clients.extend([writer, reader, rw, rr])
    check('MongoDB: PyMongo SCRAM-SHA-256 writer authentication', writer.capstone.command('ping')['ok'] == 1)
    check('MongoDB: only synthetic database listed', writer.list_database_names() == ['capstone'])
    check('MongoDB: records collection listed', reader.capstone.list_collection_names() == ['records'])
    check('MongoDB: synthetic seed queried', reader.capstone.records.find_one({'_id': 'fictional-001'})['name'] == 'Student Alpha')
    identifier = 'verification-' + uuid.uuid4().hex
    key = 'capstone:' + identifier
    inserted = writer.capstone.records.insert_one({'_id': identifier, 'name': 'Fictional Verification Record', 'score': 41})
    check('MongoDB: acknowledged insert', inserted.acknowledged and inserted.inserted_id == identifier)
    check('MongoDB: reader sees inserted record', reader.capstone.records.find_one({'_id': identifier})['score'] == 41)
    updated = writer.capstone.records.update_one({'_id': identifier}, {'$set': {'score': 42}})
    check('MongoDB: $set update', updated.matched_count == 1 and updated.modified_count == 1)
    check('MongoDB: updated value queried', reader.capstone.records.find_one({'_id': identifier})['score'] == 42)
    denied('MongoDB: read-only writes denied', lambda: reader.capstone.records.insert_one({'_id': identifier+'-denied'}), pymongo.errors.OperationFailure)
    denied('MongoDB: other databases denied', lambda: writer.other.records.find_one({}), pymongo.errors.OperationFailure)
    denied('MongoDB: server-side eval rejected', lambda: writer.capstone.command({'eval': 'return 1'}), pymongo.errors.OperationFailure)
    denied('MongoDB: $where rejected', lambda: writer.capstone.records.find_one({'$where': 'return true'}), pymongo.errors.OperationFailure)
    denied('MongoDB: unsupported aggregation rejected', lambda: writer.capstone.command({'aggregate': 'records', 'pipeline': [], 'cursor': {}}), pymongo.errors.OperationFailure)
    unauth = mongo()
    bad = mongo('writer', wrong=True)
    clients.extend([unauth, bad])
    denied('MongoDB: unauthenticated query denied', lambda: unauth.capstone.records.find_one({}), pymongo.errors.OperationFailure)
    denied('MongoDB: wrong password denied', lambda: bad.capstone.command('ping'), pymongo.errors.OperationFailure)

    check('Redis: redis-py writer authentication and PING', rw.ping() is True)
    check('Redis: synthetic seed queried', rr.get('capstone:student:001') == 'Student Alpha')
    check('Redis: SET acknowledged', rw.set(key, 'synthetic-value') is True)
    check('Redis: reader GET', rr.get(key) == 'synthetic-value')
    check('Redis: EXISTS present and missing keys', rw.exists(key, key+'-missing') == 1)
    denied('Redis: read-only writes denied', lambda: rr.set(key, 'forbidden'), redis.exceptions.ResponseError)
    denied('Redis: other key namespaces denied', lambda: rw.set('outside:namespace', 'forbidden'), redis.exceptions.ResponseError)
    for command in [('CONFIG','SET','dir','/tmp'), ('EVAL','return 1','0'), ('MODULE','LOAD','/tmp/no-module'), ('SHUTDOWN',)]:
        denied('Redis: ' + command[0] + ' rejected', lambda command=command: rw.execute_command(*command), redis.exceptions.ResponseError)
    unauth_r, bad_r = redis_client(), redis_client('writer', wrong=True)
    clients.extend([unauth_r, bad_r])
    denied('Redis: unauthenticated PING denied', unauth_r.ping, redis.exceptions.AuthenticationError)
    denied('Redis: wrong password denied', bad_r.ping, redis.exceptions.AuthenticationError)

    check('MongoDB: oversized frame closed safely', malformed(27018, struct.pack('<iiii', 2147483647, 1, 0, 2013)))
    check('Redis: oversized bulk frame closed safely', malformed(16379, b'*1\r\n$999999999\r\n'))
    check('Services remain available after malformed requests', writer.capstone.command('ping')['ok'] == 1 and rw.ping())

    large_group = identifier + '-size-check'
    writer.capstone.records.insert_many([{'_id': large_group+'-'+str(index), 'group': large_group, 'payload': 'x'*9000} for index in range(70)])
    denied('MongoDB: oversized query response rejected safely', lambda: list(writer.capstone.records.find({'group':large_group})), pymongo.errors.OperationFailure)
    check('MongoDB: bounded query still works for large documents', len(list(reader.capstone.records.find({'group':large_group}).limit(2))) == 2)
    check('MongoDB: size-check records cleaned up', writer.capstone.records.delete_many({'group':large_group}).deleted_count == 70)

    # Exercise durable simulator state, not just a still-running process's memory.
    ssh('dmz', 'sudo -n systemctl restart capstone-mongo capstone-redis')
    writer.close(); reader.close(); rw.close(); rr.close()
    time.sleep(1)
    writer, reader, rw, rr = mongo('writer'), mongo('reader'), redis_client('writer'), redis_client('reader')
    clients.extend([writer, reader, rw, rr])
    check('MongoDB: state survives service restart', reader.capstone.records.find_one({'_id': identifier})['score'] == 42)
    check('Redis: state survives service restart', rr.get(key) == 'synthetic-value')
    check('MongoDB: delete acknowledged', writer.capstone.records.delete_one({'_id': identifier}).deleted_count == 1)
    check('MongoDB: deleted record absent', reader.capstone.records.find_one({'_id': identifier}) is None)
    check('Redis: DEL returns removed count', rw.delete(key) == 1)
    check('Redis: deleted key absent', rr.get(key) is None and rr.exists(key) == 0)

    for role in ['dmz', 'firewall']:
        status = probe(role, 'status')
        evidence[role+'_status'] = status
        policies = {entry['chain']['name']: entry['chain'].get('policy') for entry in status['rules']['nftables'] if 'chain' in entry}
        check(role + ': all firewall policies remain default-drop', all(policies.get(chain) == 'drop' for chain in ['input','output','forward']), policies)
        check(role + ': IPv6 remains disabled', status['ipv6_disabled'] == '1')
    outbound = probe('dmz', 'egress')
    evidence['dmz_outbound'] = outbound
    check('DMZ: five unauthorized outbound paths still blocked', not any(item['connected'] for item in outbound['connections'])
          and outbound['after']['output_denied'] > outbound['before']['output_denied'])
    counters_before = probe('firewall', 'status')['counters']
    vm_info = subprocess.check_output([r'C:\Program Files\Oracle\VirtualBox\VBoxManage.exe', 'showvminfo','Capstone-Firewall','--machinereadable'],text=True)
    import re
    value = re.search(r'^macaddress2="([A-Fa-f0-9]+)"', vm_info, re.M).group(1)
    gateway_mac = ':'.join(value[i:i+2] for i in range(0,12,2))
    evidence['raw_probe'] = probe('dmz', 'raw --gateway-mac ' + gateway_mac)
    counters_after = probe('firewall', 'status')['counters']
    for counter, minimum in [('dmz_private_denied',3),('dmz_host_denied',3),('dmz_management_denied',6)]:
        delta = counters_after[counter]-counters_before[counter]
        check('Perimeter remains effective: '+counter, delta >= minimum, {'drop_counter_increase':delta})
    before = counters_after['input_denied']
    for port in [6379,27017]:
        connected = False
        try:
            with socket.create_connection(('192.168.57.10', port), timeout=1):
                connected = True
        except OSError:
            pass
        check('Database port '+str(port)+' unavailable directly from Windows', not connected)
    after = probe('firewall', 'status')['counters']['input_denied']
    check('Direct database-port denial confirmed by firewall counters', after-before >= 2, {'drop_counter_increase':after-before})
    service_properties = {}
    for engine in ['mongo','redis']:
        text = ssh('dmz', 'sudo -n systemctl show capstone-'+engine+' -p User -p ActiveState -p MemoryMax -p CPUQuotaPerSecUSec -p TasksMax -p NoNewPrivileges -p ProtectSystem -p ProtectHome -p PrivateDevices -p CapabilityBoundingSet')
        values = dict(line.split('=',1) for line in text.splitlines() if '=' in line)
        service_properties[engine] = values
        check(engine+': unprivileged, sandboxed and resource limited',
              values.get('User') == 'capstone-'+engine and values.get('ActiveState') == 'active'
              and values.get('NoNewPrivileges') == 'yes' and values.get('ProtectSystem') == 'strict'
              and values.get('CapabilityBoundingSet') == '' and values.get('TasksMax') == '32'
              and values.get('MemoryMax') not in (None,'infinity'))
    evidence['service_properties'] = service_properties
    evidence['listening_sockets'] = ssh('dmz', 'sudo -n ss -ltnp')
    check('Simulators bind only to the DMZ address', all('10.20.10.10:'+str(port) in evidence['listening_sockets']
          and '0.0.0.0:'+str(port) not in evidence['listening_sockets'] for port in [6379,27017]))
    binaries = ssh('dmz', 'command -v mongod || true; command -v redis-server || true').strip()
    check('No real MongoDB or Redis server binary installed', binaries == '')
except Exception as exception:
    error = type(exception).__name__ + ': ' + str(exception)
    print('Verification stopped: ' + error, flush=True)
finally:
    for client in clients:
        try:
            client.close()
        except Exception:
            pass
    tunnel.terminate()
    try:
        tunnel.wait(timeout=5)
    except subprocess.TimeoutExpired:
        tunnel.kill()
        tunnel.wait()
    log.close()
    report = {'recorded_at':datetime.now().astimezone().isoformat(), 'checks':checks,'evidence':evidence,'error':error,
              'access_path': args.tunnel_host,
              'clients':{'pymongo':pymongo.version,'redis':redis.__version__},
              'limitations':[('Public relay circuit tested from the owner computer; independent remote teammate not yet tested.' if args.tunnel_host == 'capstone-team-public' else 'Local SSH tunnel only; no public Internet or separate remote team-client test.'),
                             'Limited protocol simulators, not production database engines.',
                             'Protected VM stayed powered off for memory conservation; perimeter drops were verified with packet counters.']}
    (HERE/'simulator-results.json').write_text(json.dumps(report,indent=2))
if error or not all(item['passed'] for item in checks):
    raise SystemExit(1)
print(f'{len(checks)}/{len(checks)} simulator and security checks passed.')
