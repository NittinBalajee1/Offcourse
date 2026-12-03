"""Create a readable view of synthetic data alongside lossless state backups."""
import base64
import json
from pathlib import Path
import sys
sys.path.insert(0, r'F:\Capstone-DMZ-Lab\client-tools')
from bson import BSON

folder = Path(__file__).parent / 'synthetic-data'
mongo = json.loads((folder / 'mongo-state.json').read_text(encoding='utf-8-sig'))
redis = json.loads((folder / 'redis-state.json').read_text(encoding='utf-8-sig'))
snapshot = {
    'description': 'Fictional capstone data; readable view. Use raw state files for type-preserving restore.',
    'mongo_capstone_records': [BSON(base64.b64decode(item)).decode() for item in mongo],
    'redis': {base64.b64decode(key).decode('utf-8', errors='replace'): base64.b64decode(value).decode('utf-8', errors='replace')
              for key, value in redis.items()}
}
(folder / 'readable-snapshot.json').write_text(json.dumps(snapshot, indent=2, default=str), encoding='utf-8')
print('Readable synthetic snapshot saved; no credentials included.')
