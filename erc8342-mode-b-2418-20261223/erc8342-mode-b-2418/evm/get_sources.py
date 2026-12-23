"""Optional network step. Fetch only the seven checked files into a new directory."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess

PIN = '019499d61c558404c0251a00b7c1901a9b8e5ff6'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    dest = parser.parse_args().output.resolve()
    lock = json.loads(Path(__file__).with_name('sources.json').read_bytes())
    if lock['commit'] != PIN or len(lock['files']) != 7:
        raise ValueError('unexpected source lock')
    sources = {}
    for name, meta in lock['files'].items():
        path = (dest / name).resolve()
        if dest not in path.parents or not name.startswith(('assets/erc-8342/', 'ERCS/erc-8342.md')):
            raise ValueError('invalid path')
        api_path = f'repos/ethereum/ERCs/contents/{name}?ref={PIN}'
        row = json.loads(subprocess.check_output(['gh', 'api', api_path], timeout=60))
        blob = base64.b64decode(row['content'])
        if hashlib.sha256(blob).hexdigest() != meta['sha256'] or row['sha'] != meta['blob']:
            raise ValueError('source mismatch ' + name)
        sources[path] = blob
    dest.mkdir(parents=True, exist_ok=False)
    for path, data in sources.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as f:
            f.write(data)
    print('Verified', len(sources), 'files at', PIN)


if __name__ == '__main__':
    main()
