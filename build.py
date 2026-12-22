"""Build a standalone directory from the public Git tree, without downloading course files."""
from pathlib import Path
from datetime import datetime, timezone
import json, urllib.request

base = Path(__file__).resolve().parent
api = 'https://api.github.com/repos/radiant-abyss/HITCS/'
def read(path):
    with urllib.request.urlopen(api + path, timeout=60) as response:
        return json.load(response)

rev = read('commits/main')['sha']
tree = read('git/trees/' + rev + '?recursive=1')
if tree['truncated']:
    raise RuntimeError('Incomplete Git tree')
files = {item['path']: item.get('size') for item in tree['tree'] if item['type'] == 'blob'}
assert files and 'README.md' in files
data = json.dumps([rev, files, datetime.now(timezone.utc).isoformat(timespec="seconds")], ensure_ascii=False).replace('<', r'\u003c')
page = (base/'template.html').read_text('utf-8-sig').replace('/*STYLE*/', (base/'styles.css').read_text('utf-8-sig')).replace('/*DATA*/', data)
assert '../../HITCS/' not in page and 'file:///' not in page
out = base/'dist'
out.mkdir(exist_ok=True)
(out/'index.html').write_text(page, encoding='utf8')
print(rev, len(files))
