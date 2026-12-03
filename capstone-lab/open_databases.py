"""Open an authenticated, read-only Python console for both local simulators."""
import atexit
import json
from pathlib import Path
from pprint import pprint
import socket
import subprocess
import sys
import time

sys.path.insert(0, r'F:\Capstone-DMZ-Lab\client-tools')
import pymongo
import redis

private=Path(r'F:\Capstone-DMZ-Lab\private')
for port in [16379,27018]:
    with socket.socket() as available:
        available.bind(('127.0.0.1',port))
log=open(private/'database-console-tunnel.log','wb')
tunnel=subprocess.Popen(['ssh','-F',str(private/'ssh-config'),'-o','ExitOnForwardFailure=yes','-N',
    '-L','127.0.0.1:16379:10.20.10.10:6379','-L','127.0.0.1:27018:10.20.10.10:27017',
    'capstone-firewall'],stdin=subprocess.DEVNULL,stdout=log,stderr=log)
clients=[]
def cleanup():
    for client in clients:
        client.close()
    if tunnel.poll() is None:
        tunnel.terminate()
        try: tunnel.wait(timeout=5)
        except subprocess.TimeoutExpired:
            tunnel.kill();tunnel.wait()
    log.close()
atexit.register(cleanup)
for _ in range(100):
    if tunnel.poll() is not None:
        raise RuntimeError('Local SSH tunnel failed; see the private console tunnel log')
    try:
        with socket.create_connection(('127.0.0.1',27018),timeout=.2):
            break
    except OSError:
        time.sleep(.2)
credentials=json.loads((private/'simulator-client.json').read_text())
account=credentials['mongo']['reader']
mongo=pymongo.MongoClient('127.0.0.1',27018,username=account['username'],password=account['password'],
    authSource='capstone',authMechanism='SCRAM-SHA-256',directConnection=True,retryWrites=False,
    serverSelectionTimeoutMS=20000,connectTimeoutMS=10000,socketTimeoutMS=15000)
clients.append(mongo)
records=mongo.capstone.records
account=credentials['redis']['reader']
cache=redis.Redis(host='127.0.0.1',port=16379,username=account['username'],password=account['password'],
    protocol=2,decode_responses=True,socket_connect_timeout=10,socket_timeout=10)
clients.append(cache)
del credentials, account
def show_mongo():
    pprint(list(records.find({}).limit(3)))
def show_redis():
    pprint({'capstone:welcome':cache.get('capstone:welcome'),
            'capstone:student:001':cache.get('capstone:student:001')})
print('\nCAPSTONE DATABASE SIMULATORS - READ ONLY\n')
print('MongoDB: capstone.records')
show_mongo()
print('\nRedis: synthetic sample keys')
show_redis()
print('''
Connected to both simulators. No passwords are displayed.

At the >>> prompt, try:
  show_mongo()
  records.find_one({'_id': 'fictional-001'})
  show_redis()
  cache.ping()
  cache.get('capstone:welcome')

These are reader accounts. Type exit() to close this console and its SSH tunnel.
''')
