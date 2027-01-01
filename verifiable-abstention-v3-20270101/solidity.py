"""Build isolated offline Forge projects from the exact pinned contracts."""
import argparse
import json
import os
from collections import Counter
from pathlib import Path
import re
import subprocess
import tempfile
from eth_abi import encode as abi
from eth_utils import to_checksum_address

from reader import structural_error
from gatecases import gatecases
from sources import SOURCES, HERE, archive, check, dump, sha
from typed import ATTEST, RECEIPT, digest, encode, signature


def parts(kind, obj):
    fields = [s.split() for s in kind[:-1].split('(')[1].split(',')]
    typ = '(' + ','.join(t for t,k in fields) + ')'
    values = tuple(bytes.fromhex(obj[k][2:]) if t=='bytes32' else obj[k] for t,k in fields)
    return typ, values


def solfixture(doc):
    extra = json.loads((HERE/'support.json').read_bytes())
    v = doc['vectors'][28]
    t,r = parts(RECEIPT,v['receipt'])
    code = ['// SPDX-License-Identifier: CC0-1.0', 'pragma solidity 0.8.24;',
            'import {IVerifiableAbstention as I} from "../contracts/IVerifiableAbstention.sol";',
            'library Fixtures {',
            '    uint64 internal constant NOW = %s;' % extra['now'],
            '    address internal constant TRUST = %s;' % to_checksum_address(extra['trustedAttesters'][0]),
            '    bytes32 internal constant SECOND_CRITERIA = %s;' % doc['vectors'][10]['receipt']['criteriaHash'],
            '    bytes32 internal constant PASS = %s;' % digest(encode(doc['domain'],RECEIPT,v['receipt'])),
            '    function pass() internal pure returns(I.VerdictReceipt memory, bytes memory) {',
            '        return (abi.decode(hex"%s",(I.VerdictReceipt)), hex"%s");' %
            (abi([t],[r]).hex(),v['signature'][2:]), '    }']
    for name in ('good','emptyWindow','otherSubject'):
        candidate = extra[name]
        t,a = parts(ATTEST,candidate['signed'])
        code += ['    function %s() internal pure returns(I.IndependenceAttestation memory, bytes memory, bytes32) {'%name,
                 '        return (abi.decode(hex"%s",(I.IndependenceAttestation)),hex"%s",%s);' %
                 (abi([t],[a]).hex(),candidate['signature'][2:],candidate['digest']), '    }']
    return '\n'.join(code+['}',''])


def rawprobes(doc):
    counts, code = {}, ['// SPDX-License-Identifier: CC0-1.0','pragma solidity 0.8.24;',
        'import {IVerifiableAbstention as I} from "../contracts/IVerifiableAbstention.sol";',
        'import {RawFixture} from "./Base.sol";']
    for n,v in enumerate(doc['vectors']):
        if n % 6 == 0:
            if n:
                code.append('}')
            code.append('contract RegistryBatch%d is RawFixture {' % (n//6))
        name, r, sig = v['id'], v['receipt'], v.get('signature')
        m = encode(doc['domain'], RECEIPT, r)
        h = digest(m)
        typ,values = parts(RECEIPT,r)
        sigbytes = bytes.fromhex(sig[2:]) if sig else b''
        bad_enum = r['observationFinality'] not in (0,1,2)
        check(bad_enum == (name=='V41'), name+' enum scope')
        error = structural_error(r)
        if not error and signature(m,sig,r['evaluator']) != 'VALID':
            error = 'InvalidSignature'
        sel = 'I.'+error+'.selector' if error else 'bytes4(0)'
        counts[name] = dict(signatureSupplied=bool(sig), structural=structural_error(r),
                            typedDigest=h, registryDigest='ABI_REJECT' if bad_enum else h,
                            record='ABI_REJECT' if bad_enum else (error or 'STORED'))
        # Do not infer a registry revert from an off-chain consumer denial.
        projection = 0
        if v['expected'].get('consumeResult',{}).get('error') == 'VerdictNotActionable':
            clock = v['context']['now']
            ready = r['verdict']==1 and r['independence']==2 and r['observedAt']<=clock<r['validUntil']
            check(not error or error=='InvalidSignature',name+' reader scope')
            counts[name]['registryViewBeforeRecording'] = ready
            projection = 2 if ready else 1
        code.extend(['    function test_raw_%s() public {' % name,
          '        vm.warp(%d);'%v['context']['now'],
          '        probe(hex"%s", %s, %s, %d);'%(abi([typ],[values]).hex(),h,str(bad_enum).lower(),projection),
          '        record(hex"%s", %s, %s, %s, %s, %s);'%(
              abi([typ,'bytes'],[values,sigbytes]).hex(),h,str(bad_enum).lower(),sel,r['requestId'],r['attemptId']),
          '    }'])
    return '\n'.join(code+['}','']), counts


def put(dest, contents):
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(contents if isinstance(contents,bytes) else contents.encode())


def invoke(files, doc, solc, suite):
    public = suite == 'upstream'
    counts = {}
    with tempfile.TemporaryDirectory(prefix='va-') as folder:
        base = Path(folder)
        for k in ('contracts/IVerifiableAbstention.sol','contracts/ReferenceVerdictRegistry.sol'):
            put(base/k,files[k])
        put(base/'foundry.toml',files['tools/foundry.toml'])
        if public:
            put(base/'test/Receipt-v3.t.sol',files['tools/Receipt-v3.t.sol'])
        else:
            put(base/'test/Base.sol',(HERE/'evm/Base.sol').read_bytes())
            generated,counts = rawprobes(doc)
            checks, labels=gatecases(doc, parts)
            put(base/'test/Gate.sol',(HERE/'evm/Gate.sol').read_bytes())
            put(base/'test/Attestations.t.sol',checks)
            put(base/'test/Raw.t.sol',generated)
            put(base/'test/Fixtures.sol',solfixture(doc))
            put(base/'test/Consumer.t.sol',(HERE/'evm/Consumer.t.sol').read_bytes())
        cmd = ['forge','test','--offline','--root',str(base),'--use',solc,'--color','never','-vv']
        run = subprocess.run(cmd,cwd=base,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        result = run.stdout.decode('utf-8',errors='replace')
        if run.returncode:
            print('\n'.join(line[:260] for line in result.splitlines() if 'PASS]' not in line)[:2600])
            raise RuntimeError(suite+' failed')
        names = sorted(re.findall(r'\[PASS\]\s+([A-Za-z0-9_]+)\(',result))
        check(names and len(names)==len(set(names)) and '[SKIP' not in result and '[FAIL' not in result,
              'test output')
        info = dict(passed=len(names), tests=names)
        if counts:
            check({k.split('_')[-1] for k in names if k.startswith('test_raw_')} == counts.keys(),'raw scope')
            check({k.split('_')[-1] for k in names if k.startswith('test_gate_')}==set(labels),'gate scope')
            views = {k:x['registryViewBeforeRecording'] for k,x in counts.items() if 'registryViewBeforeRecording' in x}
            check(len(views)==16 and sum(views.values())==7, 'reference policy view')
            info.update(raw=counts, gates=labels, policyViews=views, records=dict(Counter(v['record'] for v in counts.values())),
                        behavioral=[k for k in names if not k.startswith(('test_raw_','test_gate_'))])
        print(suite,info['passed'],'pass',info.get('records',''),flush=True)
        return info


def main(folder, out, solc):
    parsed = [archive(folder,p) for p in SOURCES['releases']]
    version = subprocess.check_output([solc,'--version']).decode()
    check('0.8.24+commit.e11b9ed9' in version,'local solc version')
    check('1.7.1' in subprocess.check_output(['forge','--version']).decode().splitlines()[0],'forge version')
    controls = ('contracts/IVerifiableAbstention.sol','contracts/ReferenceVerdictRegistry.sol','tools/foundry.toml')
    check(all(parsed[0][0][k]==parsed[1][0][k] for k in controls),'common compiler settings and contracts')
    data = dict(forge='1.7.1',solc='0.8.24+commit.e11b9ed9',evm='shanghai',
                sha256={k:sha(parsed[1][0][k]) for k in controls})
    for (files,doc,_),p,n in zip(parsed, SOURCES['releases'],(18,20)):
        label = p['tag']
        data[label] = invoke(files,doc,solc,'upstream')
        check(data[label]['passed']==n,label+' author suite count')
    data['independent'] = invoke(parsed[1][0],parsed[1][1],solc,'independent')
    check(len(data['independent']['behavioral'])==16,'behavior test count')
    dump(out/'evm.json',data)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('inputs',type=Path)
    p.add_argument('results',type=Path)
    p.add_argument('--solc',default=os.environ.get('SOLC','solc'))
    args=p.parse_args()
    main(args.inputs,args.results,args.solc)
