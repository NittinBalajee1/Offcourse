"""Limited MongoDB wire simulator: OP_MSG, legacy handshake, SCRAM-SHA-256.

This is not MongoDB. Only capstone.records exists; unsupported commands fail.
"""
import asyncio
import base64
import copy
import hashlib
import hmac
import json
import math
from pathlib import Path
import secrets
import struct
import sys

from bson import BSON, Binary, Int64, ObjectId
from bson.errors import BSONError
from common import BoundedServer, exact, save_json

MAX_DOC = 16384
MAX_MESSAGE = 524288

class Failure(Exception):
    def __init__(self, code, message):
        self.code, self.message = code, message

def valid(value, depth=0):
    if depth > 12:
        raise Failure(2, 'Maximum document depth is 12')
    if isinstance(value, dict):
        if any(not isinstance(key, str) or key.startswith('$') or '.' in key or '\x00' in key for key in value):
            raise Failure(2, 'Only literal field names and equality queries are supported')
        for child in value.values():
            valid(child, depth+1)
    elif isinstance(value, list):
        for child in value:
            valid(child, depth+1)
    elif isinstance(value, float) and not math.isfinite(value):
        raise Failure(2, 'Non-finite numbers are unsupported')
    elif not isinstance(value, (str, int, float, bool, type(None), ObjectId)):
        raise Failure(2, 'Unsupported document value type')

def decode_at(data, offset):
    if offset + 4 > len(data):
        raise ValueError('Truncated BSON')
    size = struct.unpack_from('<i', data, offset)[0]
    if not 5 <= size <= MAX_MESSAGE or offset + size > len(data):
        raise ValueError('Invalid BSON length')
    try:
        return BSON(data[offset:offset+size]).decode(), offset+size
    except (BSONError, RecursionError) as error:
        raise ValueError('Invalid BSON') from error

def attributes(message):
    parts = message.split(',')
    result = {}
    for part in parts:
        if len(part) < 3 or part[1] != '=' or part[0] in result:
            raise Failure(18, 'Authentication failed')
        result[part[0]] = part[2:]
    return result

class MongoSimulator(BoundedServer):
    def __init__(self, config):
        super().__init__()
        self.config = config
        self.path = Path(config['state'])
        self.sequence = 0
        if self.path.exists():
            if self.path.stat().st_size > 4*1024*1024:
                raise ValueError('State too large')
            self.documents = [BSON(base64.b64decode(item)).decode() for item in json.loads(self.path.read_text())]
        else:
            self.documents = [
                {'_id': 'fictional-001', 'name': 'Student Alpha', 'course': 'Cybersecurity', 'year': 4},
                {'_id': 'fictional-002', 'name': 'Student Beta', 'course': 'Networking', 'year': 3},
                {'_id': 'fictional-003', 'name': 'Student Gamma', 'course': 'Cybersecurity', 'year': 4},
            ]
            self.commit(self.documents)

    def commit(self, documents):
        if len(documents) > 256:
            raise Failure(2, 'Maximum 256 synthetic documents')
        for document in documents:
            valid(document)
            if len(BSON.encode(document)) > MAX_DOC:
                raise Failure(2, 'Maximum document size is 16 KiB')
        try:
            save_json(self.path, [base64.b64encode(BSON.encode(document)).decode() for document in documents])
        except ValueError as error:
            raise Failure(2, 'Simulator storage limit reached') from error
        self.documents = documents

    def handshake(self):
        return {'ok': 1.0, 'isWritablePrimary': True, 'ismaster': True, 'helloOk': True,
                'minWireVersion': 0, 'maxWireVersion': 17, 'maxBsonObjectSize': MAX_DOC,
                'maxMessageSizeBytes': MAX_MESSAGE, 'maxWriteBatchSize': 16,
                'saslSupportedMechs': ['SCRAM-SHA-256'], 'capstoneSimulator': True}

    def authentication(self, command, state, name):
        if name == 'saslstart':
            state['user'] = None
            state['attempts'] += 1
            if state['attempts'] > 5 or command.get('$db') != 'capstone' or command.get('mechanism') != 'SCRAM-SHA-256':
                raise Failure(18, 'Authentication failed')
            try:
                first = bytes(command['payload']).decode('ascii')
            except (KeyError, TypeError, UnicodeError) as error:
                raise Failure(18, 'Authentication failed') from error
            if not first.startswith('n,,') or len(first) > 1024:
                raise Failure(18, 'Authentication failed')
            bare = first[3:]
            parsed = attributes(bare)
            username = parsed.get('n', '').replace('=2C', ',').replace('=3D', '=')
            nonce = parsed.get('r', '')
            if set(parsed) != {'n', 'r'} or not 16 <= len(nonce) <= 256:
                raise Failure(18, 'Authentication failed')
            account = self.config['users'].get(username, next(iter(self.config['users'].values())))
            combined = nonce + secrets.token_urlsafe(24)
            server_first = f"r={combined},s={account['salt']},i={account['iterations']}"
            state['scram'] = {'username': username, 'account': account, 'bare': bare,
                              'server_first': server_first, 'nonce': combined}
            return {'ok': 1.0, 'conversationId': 1, 'done': False, 'payload': Binary(server_first.encode())}
        conversation = state.pop('scram', None)
        if not conversation or command.get('conversationId') != 1:
            raise Failure(18, 'Authentication failed')
        try:
            final = bytes(command['payload']).decode('ascii')
            parsed = attributes(final)
            proof = base64.b64decode(parsed['p'], validate=True)
        except (KeyError, ValueError, TypeError, UnicodeError) as error:
            raise Failure(18, 'Authentication failed') from error
        if set(parsed) != {'c', 'r', 'p'} or parsed['c'] != 'biws' or parsed['r'] != conversation['nonce'] or len(proof) != 32 or ',p=' not in final:
            raise Failure(18, 'Authentication failed')
        message = (conversation['bare'] + ',' + conversation['server_first'] + ',' + final.rsplit(',p=', 1)[0]).encode()
        stored = base64.b64decode(conversation['account']['stored_key'])
        signature = hmac.digest(stored, message, 'sha256')
        recovered = bytes(left ^ right for left, right in zip(proof, signature))
        good = hmac.compare_digest(hashlib.sha256(recovered).digest(), stored)
        if not good or conversation['username'] not in self.config['users']:
            raise Failure(18, 'Authentication failed')
        state['user'] = conversation['username']
        server_signature = hmac.digest(base64.b64decode(conversation['account']['server_key']), message, 'sha256')
        return {'ok': 1.0, 'conversationId': 1, 'done': True,
                'payload': Binary(b'v=' + base64.b64encode(server_signature))}

    def command(self, command, state):
        if not command:
            raise Failure(59, 'Empty command')
        name = next(iter(command)).lower()
        if name in {'hello', 'ismaster'}:
            return self.handshake()
        if name in {'saslstart', 'saslcontinue'}:
            return self.authentication(command, state, name)
        if state['user'] is None:
            raise Failure(13, 'Authentication required')
        if name == 'ping':
            return {'ok': 1.0}
        if name == 'buildinfo':
            return {'ok': 1.0, 'version': '6.0.0-capstone-simulator', 'versionArray': [6, 0, 0, 0], 'capstoneSimulator': True}
        if name == 'listdatabases':
            return {'ok': 1.0, 'databases': [{'name': 'capstone', 'sizeOnDisk': 0, 'empty': False}], 'totalSize': 0}
        if command.get('$db') != 'capstone':
            raise Failure(13, 'Only the synthetic capstone database is permitted')
        if name == 'listcollections':
            return {'ok': 1.0, 'cursor': {'id': Int64(0), 'ns': 'capstone.$cmd.listCollections',
                    'firstBatch': [{'name': 'records', 'type': 'collection', 'options': {}}]}}
        if name not in {'find', 'insert', 'update', 'delete', 'count'}:
            raise Failure(59, 'Command is not supported by this simulator')
        if command[next(iter(command))] != 'records':
            raise Failure(13, 'Only capstone.records is permitted')
        if name in {'insert', 'update', 'delete'} and self.config['users'][state['user']]['role'] != 'writer':
            raise Failure(13, 'Read-only account')
        def matching(document, query):
            if not isinstance(query, dict):
                raise Failure(2, 'Filter must be a document')
            valid(query)
            return all(key in document and document[key] == value for key, value in query.items())
        if name in {'find', 'count'}:
            query = command.get('filter' if name == 'find' else 'query', {})
            valid(query)
            records = [document for document in self.documents if matching(document, query)]
            if name == 'count':
                return {'ok': 1.0, 'n': len(records)}
            unsupported = set(command) & {'projection', 'sort', 'skip', 'hint', 'min', 'max', 'collation'}
            if unsupported:
                raise Failure(72, 'Projection, sort and advanced query options are unsupported')
            limit = abs(int(command.get('limit', 100))) or 100
            batch_size = int(command.get('batchSize', 100)) or 100
            if not 1 <= batch_size <= 100:
                raise Failure(2, 'Batch size must be between 1 and 100')
            batch = copy.deepcopy(records[:min(limit, batch_size, 100)])
            return {'ok': 1.0, 'cursor': {'id': Int64(0), 'ns': 'capstone.records', 'firstBatch': batch}}
        records = copy.deepcopy(self.documents)
        if name == 'insert':
            documents = command.get('documents')
            if not isinstance(documents, list) or not 1 <= len(documents) <= 16:
                raise Failure(2, 'Insert accepts 1 to 16 documents')
            for document in copy.deepcopy(documents):
                if not isinstance(document, dict):
                    raise Failure(2, 'Insert requires documents')
                document.setdefault('_id', ObjectId())
                if any(item['_id'] == document['_id'] for item in records):
                    raise Failure(11000, 'Duplicate synthetic _id')
                records.append(document)
            self.commit(records)
            return {'ok': 1.0, 'n': len(documents)}
        if name == 'update':
            updates = command.get('updates')
            if not isinstance(updates, list) or not 1 <= len(updates) <= 16:
                raise Failure(2, 'Update accepts 1 to 16 operations')
            matched = modified = 0
            for update in updates:
                if update.get('upsert') or set(update.get('u', {})) != {'$set'}:
                    raise Failure(72, 'Only $set updates without upsert are supported')
                changes = update['u']['$set']
                if not isinstance(changes, dict) or '_id' in changes:
                    raise Failure(66, '_id is immutable')
                valid(changes)
                for document in records:
                    if matching(document, update.get('q', {})):
                        matched += 1
                        previous = copy.deepcopy(document)
                        document.update(changes)
                        modified += document != previous
                        if not update.get('multi', False):
                            break
            self.commit(records)
            return {'ok': 1.0, 'n': matched, 'nModified': modified}
        deletes = command.get('deletes')
        if not isinstance(deletes, list) or not 1 <= len(deletes) <= 16:
            raise Failure(2, 'Delete accepts 1 to 16 operations')
        removed = 0
        for operation in deletes:
            if operation.get('limit') not in (0, 1):
                raise Failure(2, 'Delete limit must be 0 or 1')
            remaining = []
            current = 0
            for document in records:
                if matching(document, operation.get('q', {})) and (operation['limit'] == 0 or current == 0):
                    current += 1
                else:
                    remaining.append(document)
            removed += current
            records = remaining
        self.commit(records)
        return {'ok': 1.0, 'n': removed}

    async def session(self, reader, writer):
        state = {'user': None, 'attempts': 0}
        for _ in range(10000):
            header = await exact(reader, 16)
            length, request, _, opcode = struct.unpack('<iiii', header)
            if not 21 <= length <= MAX_MESSAGE:
                raise ValueError('Invalid frame size')
            body = await exact(reader, length-16)
            if opcode == 2013:
                if len(body) < 5 or struct.unpack_from('<I', body)[0] & 65535:
                    raise ValueError('Unsupported required OP_MSG flags')
                offset, command, sequences = 4, None, {}
                while offset < len(body):
                    kind = body[offset]
                    offset += 1
                    if kind == 0 and command is None:
                        command, offset = decode_at(body, offset)
                    elif kind == 1:
                        start = offset
                        size = struct.unpack_from('<i', body, start)[0]
                        end = start+size
                        if size < 6 or end > len(body):
                            raise ValueError('Invalid sequence length')
                        zero = body.index(b'\0', start+4, end)
                        identifier = body[start+4:zero].decode('ascii')
                        offset, documents = zero+1, []
                        while offset < end:
                            document, offset = decode_at(body, offset)
                            if offset > end or len(documents) >= 16:
                                raise ValueError('Invalid document sequence')
                            documents.append(document)
                        if identifier in sequences:
                            raise ValueError('Duplicate document sequence')
                        sequences[identifier] = documents
                    else:
                        raise ValueError('Unsupported OP_MSG section')
                if command is None or any(key in command for key in sequences):
                    raise ValueError('Invalid command sections')
                command.update(sequences)
            elif opcode == 2004:
                zero = body.index(b'\0', 4)
                namespace = body[4:zero].decode('ascii')
                command, end = decode_at(body, zero+9)
                if end != len(body) or not namespace.endswith('.$cmd') or next(iter(command), '').lower() not in {'hello', 'ismaster'}:
                    raise ValueError('Legacy OP_QUERY is limited to handshake')
                command['$db'] = namespace.split('.')[0]
            else:
                raise ValueError('Unsupported opcode')
            try:
                answer = self.command(command, state)
            except Failure as error:
                answer = {'ok': 0.0, 'code': error.code, 'errmsg': error.message}
            except (TypeError, ValueError, KeyError, OverflowError):
                answer = {'ok': 0.0, 'code': 2, 'errmsg': 'Invalid or unsupported request'}
            encoded = BSON.encode(answer)
            if len(encoded) + 36 > MAX_MESSAGE:
                encoded = BSON.encode({'ok': 0.0, 'code': 2,
                    'errmsg': 'Response exceeds simulator size limit; narrow the filter or lower the limit'})
            self.sequence = self.sequence % 2147483646 + 1
            payload = (struct.pack('<iqii', 0, 0, 0, 1) + encoded) if opcode == 2004 else struct.pack('<I', 0) + b'\0' + encoded
            response_opcode = 1 if opcode == 2004 else 2013
            writer.write(struct.pack('<iiii', len(payload)+16, self.sequence, request, response_opcode) + payload)
            await asyncio.wait_for(writer.drain(), timeout=15)

if __name__ == '__main__':
    config = json.loads(Path(sys.argv[1]).read_text())
    asyncio.run(MongoSimulator(config).serve(config['bind'], 27017))
