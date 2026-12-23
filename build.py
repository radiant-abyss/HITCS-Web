"""Build a standalone directory from the public Git tree, without downloading course files."""
from pathlib import Path
from datetime import datetime, timezone
import json, os, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor

base = Path(__file__).resolve().parent
api = 'https://api.github.com/repos/radiant-abyss/HITCS/'
def read(path):
    request = urllib.request.Request(api + path)
    token = os.getenv('HITCS_INDEX_TOKEN')
    if token:
        request.add_header('Authorization', 'Bearer ' + token)
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)

rev = read('commits/main')['sha']
tree = read('git/trees/' + rev + '?recursive=1')
if tree['truncated']:
    raise RuntimeError('Incomplete Git tree')
files = {item['path']: item.get('size') for item in tree['tree'] if item['type'] == 'blob'}
assert files and 'README.md' in files
# Keep the directory usable even if an individual README cannot be downloaded.
def read_note(path):
    url = f'https://raw.githubusercontent.com/radiant-abyss/HITCS/{rev}/' + urllib.parse.quote(path)
    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            return path, response.read().decode('utf-8-sig', errors='replace')
    except OSError as error:
        print('README unavailable:', path, error)
        return path, None

paths = [name for name, size in files.items()
         if name.count('/') <= 2 and name.lower().split('/')[-1] == 'readme.md'
         and size is not None and size <= 256 * 1024]
with ThreadPoolExecutor(max_workers=6) as pool:
    notes = {name: text for name, text in pool.map(read_note, paths) if text is not None}
print('Embedded README files:', len(notes), '/', len(paths))
data = json.dumps([rev, files, datetime.now(timezone.utc).isoformat(timespec="seconds"), notes], ensure_ascii=False).replace('<', r'\u003c')
# Self-contained browser bundle: markdown-it 15.2.1 (MIT).
renderer = '/*' + (base/'markdown-it.LICENSE').read_text('utf8') + '*/\n' + (base/'markdown-it.min.js').read_text('utf8')
page = (base/'template.html').read_text('utf-8-sig').replace('/*STYLE*/', (base/'styles.css').read_text('utf-8-sig')).replace('/*MARKDOWN*/', renderer).replace('/*DATA*/', data)
assert '../../HITCS/' not in page and 'file:///' not in page
out = base/'dist'
out.mkdir(exist_ok=True)
(out/'index.html').write_text(page, encoding='utf8')
print(rev, len(files))
