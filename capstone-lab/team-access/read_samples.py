"""Reader demo. Passwords are prompted locally and never saved."""
from getpass import getpass
import json
import pymongo
import redis

mongo_password=getpass('MongoDB project_reader password: ')
with pymongo.MongoClient('127.0.0.1',27018,username='project_reader',password=mongo_password,
        authSource='capstone',authMechanism='SCRAM-SHA-256',directConnection=True,retryWrites=False,
        serverSelectionTimeoutMS=20000,connectTimeoutMS=10000,socketTimeoutMS=15000) as client:
    print('MongoDB synthetic records:')
    print(json.dumps(list(client.capstone.records.find({}).limit(3)),indent=2,default=str))
redis_password=getpass('Redis project_reader password: ')
with redis.Redis(host='127.0.0.1',port=16379,username='project_reader',password=redis_password,
        protocol=2,decode_responses=True,socket_connect_timeout=10,socket_timeout=10) as client:
    print('Redis PING:',client.ping())
    print('Redis sample:',client.get('capstone:welcome'))
