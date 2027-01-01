"""Verify package integrity, then recompute the small example or the complete suite."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent


def integrity():
    seen = set()
    for row in (HERE/'SHA256SUMS').read_text('ascii').splitlines():
        digest,filename = row.split('  ',1)
        path = (HERE/filename).resolve()
        if not path.is_relative_to(HERE) or filename in seen or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError('manifest mismatch '+filename)
        seen.add(filename)
    print('File checksums OK:',len(seen),flush=True)


def main():
    p=argparse.ArgumentParser()
    p.add_argument('--full',type=Path,metavar='INPUT_DIR')
    p.add_argument('--solc',default=os.environ.get('SOLC','solc'))
    args=p.parse_args()
    integrity()
    import portable
    expected=HERE/'results'
    portable.verify(json.loads((expected/'signed-ABCD.json').read_bytes()))
    if not args.full:
        print('Small standalone check complete. Use --full for both releases and EVM replay.')
        return
    import replay
    import solidity
    import upstream
    import sources
    with tempfile.TemporaryDirectory(prefix='va-out-') as path:
        dest=Path(path)
        replay.main(args.full,dest)
        sources.dump(dest/'signed-ABCD.json',portable.build(args.full))
        solidity.main(args.full,dest,args.solc)
        upstream.main(args.full,dest)
        names=sorted(f.name for f in dest.glob('*.json'))
        if len(names)!=5 or names!=sorted(f.name for f in expected.glob('*.json')):
            raise ValueError('result set')
        for name in names:
            if (dest/name).read_bytes()!=(expected/name).read_bytes():
                raise ValueError('different result '+name)
        print('Reproduced all five result files byte for byte.')


if __name__=='__main__':
    main()
