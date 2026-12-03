"""RESP2 simulator with namespaced keys, authentication, roles, and bounded JSON state."""
import asyncio
import base64
import hashlib
import hmac
import json
from pathlib import Path
import sys

from common import BoundedServer, exact, save_json

class Error(Exception):
    pass

def bulk(value):
    if value is None:
        return b'$-1\r\n'
    return b'$' + str(len(value)).encode() + b'\r\n' + value + b'\r\n'

class RedisSimulator(BoundedServer):
    def __init__(self, config):
        super().__init__()
        self.config = config
        self.path = Path(config['state'])
        if self.path.exists():
            if self.path.stat().st_size > 4*1024*1024:
                raise ValueError('State too large')
            self.values = {base64.b64decode(k): base64.b64decode(v) for k,v in json.loads(self.path.read_text()).items()}
        else:
            self.values = {b'capstone:welcome': b'synthetic lab data', b'capstone:student:001': b'Student Alpha'}
            self.commit(self.values)

    def commit(self, values):
        if len(values) > 256:
            raise Error('ERR maximum 256 synthetic keys')
        try:
            save_json(self.path, {base64.b64encode(k).decode(): base64.b64encode(v).decode() for k,v in values.items()})
        except ValueError as error:
            raise Error('ERR simulator storage limit reached') from error
        self.values = values

    def auth(self, arguments):
        if len(arguments) != 3:
            raise Error('WRONGPASS named user authentication is required')
        try:
            user = arguments[1].decode('ascii')
        except UnicodeError as error:
            raise Error('WRONGPASS invalid credentials') from error
        account = self.config['users'].get(user, next(iter(self.config['users'].values())))
        verifier = hashlib.pbkdf2_hmac('sha256', arguments[2], base64.b64decode(account['salt']), account['iterations'])
        if not hmac.compare_digest(verifier, base64.b64decode(account['verifier'])) or user not in self.config['users']:
            raise Error('WRONGPASS invalid credentials')
        return user

    async def arguments(self, reader):
        line = await asyncio.wait_for(reader.readline(), timeout=30)
        if not line:
            raise asyncio.IncompleteReadError(b'', 1)
        if len(line) > 4096 or not line.endswith(b'\r\n'):
            raise ValueError('Invalid RESP line')
        if not line.startswith(b'*'):
            arguments = line[:-2].split()
            if not 1 <= len(arguments) <= 34:
                raise ValueError('Invalid argument count')
            return arguments
        count = int(line[1:-2])
        if not 1 <= count <= 34:
            raise ValueError('Invalid argument count')
        arguments = []
        for _ in range(count):
            header = await asyncio.wait_for(reader.readline(), timeout=15)
            if len(header) > 32 or not header.startswith(b'$') or not header.endswith(b'\r\n'):
                raise ValueError('Invalid bulk header')
            size = int(header[1:-2])
            if not 0 <= size <= 16384:
                raise ValueError('Bulk value too large')
            payload = await exact(reader, size+2)
            if payload[-2:] != b'\r\n':
                raise ValueError('Invalid bulk terminator')
            arguments.append(payload[:-2])
        return arguments

    def execute(self, arguments, user):
        name = arguments[0].upper()
        if name == b'PING' and len(arguments) in (1,2):
            return b'+PONG\r\n' if len(arguments) == 1 else bulk(arguments[1])
        if name == b'CLIENT' and len(arguments) == 4 and arguments[1].upper() == b'SETINFO':
            return b'+OK\r\n'
        if name == b'SELECT' and arguments[1:] == [b'0']:
            return b'+OK\r\n'
        if name not in {b'GET', b'SET', b'EXISTS', b'DEL'}:
            raise Error('ERR command is unsupported by this simulator')
        if (name == b'GET' and len(arguments) != 2) or (name == b'SET' and len(arguments) != 3) or (name in {b'EXISTS', b'DEL'} and not 2 <= len(arguments) <= 33):
            raise Error('ERR unsupported argument count or options')
        keys = arguments[1:2] if name in {b'GET',b'SET'} else arguments[1:]
        if any(not key.startswith(b'capstone:') or len(key) > 256 for key in keys):
            raise Error('NOPERM keys must use the capstone: namespace')
        if name in {b'SET',b'DEL'} and self.config['users'][user]['role'] != 'writer':
            raise Error('NOPERM read-only account')
        if name == b'GET':
            return bulk(self.values.get(keys[0]))
        if name == b'EXISTS':
            return b':' + str(sum(key in self.values for key in keys)).encode() + b'\r\n'
        values = self.values.copy()
        if name == b'SET':
            values[keys[0]] = arguments[2]
            self.commit(values)
            return b'+OK\r\n'
        removed = 0
        for key in keys:
            if key in values:
                del values[key]
                removed += 1
        self.commit(values)
        return b':' + str(removed).encode() + b'\r\n'

    async def session(self, reader, writer):
        user, attempts = None, 0
        for _ in range(10000):
            arguments = await self.arguments(reader)
            name = arguments[0].upper()
            try:
                if name == b'QUIT':
                    writer.write(b'+OK\r\n')
                    await writer.drain()
                    return
                if name == b'AUTH':
                    user = None
                    attempts += 1
                    user = self.auth(arguments)
                    answer = b'+OK\r\n'
                elif user is None:
                    raise Error('NOAUTH authentication required')
                else:
                    answer = self.execute(arguments, user)
            except Error as error:
                answer = b'-' + str(error).encode('ascii') + b'\r\n'
            writer.write(answer)
            await asyncio.wait_for(writer.drain(), timeout=15)
            if attempts >= 5 and user is None:
                return

if __name__ == '__main__':
    config = json.loads(Path(sys.argv[1]).read_text())
    asyncio.run(RedisSimulator(config).serve(config['bind'], 6379))
