"""Prepare a pinned solc input without executing code from either repository."""
from pathlib import Path
import hashlib
import json
import os
import posixpath
import re
import subprocess

HERE = Path(__file__).resolve().parent
LOCK = json.loads((HERE / 'sources.json').read_text(encoding='utf8'))


def build(erc, oz):
    src = {}
    for path, expected in LOCK["files"].items():
        raw = (erc / path).read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected['sha256']:
            raise ValueError('Source mismatch: ' + path)
        if path.endswith('.sol') and '/test/' not in path:
            src[Path(path).name] = {'content': raw.decode('utf8')}
    src['Probe.sol'] = {'content': (HERE / 'Probe.sol').read_text(encoding='utf8')}
    # Inspect only imports in the compiled dependency closure.
    todo = list(src)
    while todo:
        name = todo.pop()
        imports = re.findall(r'^\s*import\s+[^;]*?["\x27]([^"\x27]+)["\x27];', src[name]['content'], re.M)
        for imp in imports:
            target = posixpath.normpath(posixpath.join(posixpath.dirname(name), imp)) if imp.startswith('.') else imp
            if target in src:
                continue
            if not target.startswith('@openzeppelin/contracts/') or '..' in target:
                raise ValueError(target)
            blob = LOCK['openzeppelin'] + ':' + target.removeprefix('@openzeppelin/')
            data = subprocess.check_output(['git', '-C', str(oz), 'cat-file', 'blob', blob])
            src[target] = {'content': data.decode('utf8')}
            todo.append(target)
    inp = {'language': 'Solidity', 'sources': src, 'settings': {
        'optimizer': {'enabled': True, 'runs': 200}, 'viaIR': True,
        'evmVersion': 'cancun', 'metadata': {'bytecodeHash': 'none'},
        'outputSelection': {'*': {'*': ['abi', 'evm.bytecode.object']}}}}
    solc = os.environ.get('SOLC_PATH', 'solc')
    if LOCK['solc'] not in subprocess.check_output([solc, '--version']).decode('utf8'):
        raise ValueError("Expected solc " + LOCK['solc'])
    encoded = json.dumps(inp, sort_keys=True, separators=(',', ':')).encode()
    compiled = json.loads(subprocess.check_output([solc, '--standard-json'], input=encoded, timeout=120))
    for error in compiled.get('errors', []):
        if error.get('severity') == 'error':
            raise ValueError(error['formattedMessage'])
    names = ['InvoiceCommitmentRegistry', 'Probe']
    return ({n: compiled['contracts'][n + '.sol'][n] for n in names},
            hashlib.sha256(encoded).hexdigest())
