"""Bounded storage and connection handling for the synthetic lab services."""
import asyncio
import json
import os
import struct
from pathlib import Path
import tempfile

MAX_STATE = 4 * 1024 * 1024

def save_json(path, value):
    data = json.dumps(value, separators=(',', ':'), allow_nan=False).encode()
    if len(data) > MAX_STATE:
        raise ValueError('Simulator storage limit reached')
    path = Path(path)
    descriptor, temporary = tempfile.mkstemp(prefix='.state-', dir=path.parent)
    try:
        with os.fdopen(descriptor, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)

class BoundedServer:
    def __init__(self):
        self.active = 0

    async def connected(self, reader, writer):
        if self.active >= 32:
            writer.close()
            return
        self.active += 1
        try:
            await self.session(reader, writer)
        except (asyncio.IncompleteReadError, asyncio.TimeoutError, ConnectionError,
                ValueError, UnicodeError, OSError, struct.error, RecursionError):
            pass
        finally:
            self.active -= 1
            writer.close()
            try:
                await writer.wait_closed()
            except (ConnectionError, OSError):
                pass

    async def serve(self, host, port):
        server = await asyncio.start_server(self.connected, host, port, limit=524288, backlog=32)
        print(f'Synthetic protocol simulator listening on {host}:{port}', flush=True)
        async with server:
            await server.serve_forever()

async def exact(reader, size):
    return await asyncio.wait_for(reader.readexactly(size), timeout=15)
