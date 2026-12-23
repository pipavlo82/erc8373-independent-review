"""Offline replay of the archived Mode B exercise, including cross-reader comparison."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def require(value, why):
    if not value:
        raise ValueError(why)


def verify_files():
    paths = set()
    for line in (ROOT / 'SHA256SUMS').read_text(encoding='utf8').splitlines():
        digest, name = line.split('  ', 1)
        require(re.fullmatch('[0-9a-f]{64}', digest) and name not in paths, 'manifest row')
        f = (ROOT / name).resolve()
        require(ROOT in f.parents and f.is_file(), 'missing package file')
        require(hashlib.sha256(f.read_bytes()).hexdigest() == digest, 'file mismatch ' + name)
        paths.add(name)
    require({'data/capture.json', 'check.py', 'replay.mjs', 'data/node.json',
             'data/python.json', 'evm/verify.py', 'evm/capture.py', 'plan.json'} <= paths, 'manifest')
    print(f'{len(paths)} package files match SHA-256', flush=True)


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('--signatures', action='store_true', help='requires evm/requirements.txt')
    opt = cli.parse_args()
    verify_files()
    py = [sys.executable, '-B']
    subprocess.run(py + ['test_reader.py'], cwd=ROOT, check=True)
    data = json.loads(subprocess.check_output(py + ['check.py'], cwd=ROOT))
    node = json.loads(subprocess.check_output(['node', 'replay.mjs'], cwd=ROOT))
    require(node == data, 'cross-reader disagreement')
    for result in ('node', 'python'):
        saved = json.loads((ROOT / 'data' / (result + '.json')).read_bytes())
        require(data == saved, 'differs from the published result for ' + result)
    if opt.signatures:
        for script in ['evm/test_capture.py', 'evm/verify.py']:
            subprocess.run(py + [script], cwd=ROOT, check=True)
    else:
        print('Typed signatures require the separate --signatures option.')
    print('trial        matches    recorded   credited                free')
    for label in json.loads((ROOT / 'plan.json').read_bytes()):
        row = data[label]
        credit = ', '.join(f'{k} -> {v}' for k, v in row['credited'].items()) or 'none'
        print(f"{label:12} {str(row['matches']):10} {row['recorded']:<10} {credit:23} {row['free']}")
    print(f"Both readers agree on all {len(data)} trials.")


if __name__ == '__main__':
    main()
