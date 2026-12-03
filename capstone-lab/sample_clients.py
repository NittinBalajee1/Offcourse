"""Read synthetic records through an already open local SSH tunnel."""
import json
from pathlib import Path
import sys
sys.path.insert(0, r'F:\Capstone-DMZ-Lab\client-tools')
import pymongo
import redis

credentials = json.loads(Path(r'F:\Capstone-DMZ-Lab\private\simulator-client.json').read_text())
account = credentials['mongo']['reader']
with pymongo.MongoClient('127.0.0.1', 27018, username=account['username'], password=account['password'],
        authSource='capstone', authMechanism='SCRAM-SHA-256', directConnection=True, retryWrites=False,
        serverSelectionTimeoutMS=5000) as client:
    print('MongoDB synthetic sample:')
    print(json.dumps(list(client.capstone.records.find({}).limit(3)), indent=2, default=str))
account = credentials['redis']['reader']
with redis.Redis(host='127.0.0.1', port=16379, username=account['username'], password=account['password'],
                 protocol=2, decode_responses=True, socket_timeout=5) as client:
    print('Redis synthetic sample:', client.get('capstone:welcome'))
