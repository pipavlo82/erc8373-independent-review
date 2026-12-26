"""Run the unmodified upstream CLIs and exercise the ONE whole-record change."""
import copy
import hashlib
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys
from collections import Counter

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PINS = ROOT / 'pins'
ASSET = Path('assets/eip-8547/coordinations')
VECTORS = 'coordination-vectors.json'
READ = lambda f: json.loads(f.read_bytes())
DUMP = lambda x: json.dumps(x, sort_keys=True, ensure_ascii=True, separators=(',', ':'))
SHA = lambda b: hashlib.sha256(b).hexdigest()


def need(ok, label):
    if not ok:
        raise ValueError(label)


def output(f, v):
    f.parent.mkdir(exist_ok=True, parents=True)
    data = (v if isinstance(v, str) else json.dumps(v, sort_keys=True, ensure_ascii=True, indent=2) + '\n')
    f.write_bytes(data.replace('\r\n','\n').encode())


def coord(side):
    return PINS / side / ASSET


def pins():
    table = READ(PINS / 'pins.json')
    need(table['base'] == '3cef97959411148287cd1e0c48e0318b4953ca01' and
         table['head'] == '08aba5cca8117ce1b8b3c8565f9a4ce40fe957fd', 'pins')
    snaps = table['snapshots']
    need(set(snaps['head']) == set(snaps['base']) and len(snaps['head']) == 8, 'snapshot paths')
    need([path for path in snaps['head'] if snaps['base'][path] != snaps['head'][path]] ==
         [str(ASSET.as_posix()) + '/check.py'], 'unexpected delta')
    for side, files in snaps.items():
        for path, meta in files.items():
            data = (PINS / side / path).read_bytes()
            oid = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
            need(SHA(data) == meta['sha256'] and len(data) == meta['bytes'] and oid == meta['git_blob'], path)
    index = READ(PINS / 'asset-index.json')
    spec = READ(PINS / 'erc8001-pin.json')
    need(index['ref']==spec['ref']==table['head'] and len(index['additional'])==12,'asset index')
    for row in [*index['additional'], spec]:
        b = (PINS / 'additional' / row['path']).read_bytes()
        oid = hashlib.sha1(b'blob ' + str(len(b)).encode() + b'\0' + b).hexdigest()
        need(SHA(b) == row['sha256'] and len(b) == row['bytes'] and oid==row['git_blob'], row['path'])


def invoke(args, cwd, stdin=None):
    env = {k:v for k,v in os.environ.items() if k.upper() in ('WINDIR','SYSTEMROOT','PATH','TEMP','TMP','HOME','LANG')}
    p = subprocess.run(args, cwd=cwd, input=stdin, capture_output=True, timeout=360, env=env)
    need(p.returncode == 0, (Path(args[0]).name, p.returncode, p.stderr[-480:], p.stdout[-210:]))
    return p.stdout.decode('utf8').replace('\r\n','\n')


def nodes():
    return {k:os.environ[k] for k in ('NODE24', 'NODE26') if os.environ.get(k)} or {'NODE':'node'}


def stock(out):
    runs = {}
    for side in ['base','head']:
        tasks = {'py': [sys.executable, '-IB','-X','utf8','check.py'],
                 'py_opt':[sys.executable,'-IBO','-X','utf8','check.py'],
                 'py_minimal':[sys.executable,'-IBS','-X','utf8','check.py']}
        tasks.update({k:[p,'check.mjs'] for k,p in nodes().items()})
        for label, cmd in tasks.items():
            text = invoke(cmd, coord(side))
            lines = text.splitlines()
            counted = {'pass':sum(l.startswith('PASS ') for l in lines),
                       'skip':sum(l.startswith('SKIPPED ') for l in lines),
                       'fail':sum(l.startswith('FAIL ') for l in lines)}
            skipped = int(label == 'py_minimal')
            need(counted == dict(skip=skipped, fail=0, **{'pass':70-skipped}), label)
            need(('SKIPPED' if skipped else 'PASS')+' ML-DSA-65 signature verifies' in lines, 'signature row')
            runs[f'{side}_{label}'] = dict(**counted, sha256_utf8_lf=SHA(text.encode()))
            output(out / 'cli' / (side+'_'+label+'.txt'), text)
    return runs


def replacement_jobs():
    v = READ(coord('head') / VECTORS)
    rep = READ(HERE / 'replacements.json')
    non = rep['non_object']
    need(len(non)==16 and not any(isinstance(x,dict) for x in non) and rep['empty_object']=={},'matrix')
    jobs = []
    for c in v['cases']:
        for key in c['evidence']['preimages']:
            for i, val in enumerate(non+[rep['empty_object'],None]):
                jobs.append([c['id'],key,i,val])
    need(len(jobs)==66*18,'count')
    return v,jobs


def read_one(fn,c):
    try:
        return fn(c['day'],c['entries'],c['signedWallets'],c['source'],c['evidence'])
    except Exception as e:
        return {'exception':type(e).__name__}


def sample(out):
    v,jobs = replacement_jobs()
    byid = {c['id']:c for c in v['cases']}
    need(len(byid)==65, 'case count')
    program = {s:runpy.run_path(str(coord(s) / 'check.py'))['evaluate'] for s in ('base','head')}
    # JavaScript's source is identical at base and head.
    wire = json.dumps(jobs,ensure_ascii=True,separators=(',',':')).encode()
    node_results = {}
    for ver,exe in nodes().items():
        raw = invoke([exe,str(HERE/'node-grid.mjs')],ROOT,wire)
        node_results[ver]=json.loads(raw)
    js=next(iter(node_results.values()))
    need(len(js)==len(jobs) and all(j==js for j in node_results.values()), 'Node runtime agreement')
    logs,patterns,instances={},[],[]
    for n,(cid,key,k,val) in enumerate(jobs):
        c=copy.deepcopy(byid[cid])
        if k==17:
            del c['evidence']['preimages'][key]
        else:
            c['evidence']['preimages'][key]=val
        actual={s:read_one(func,c) for s,func in program.items()}
        actual['js']=js[n]
        # Retain a content-addressed table of full output objects, including earlier reasons.
        row={}
        for side,value in actual.items():
            digest=SHA(DUMP(value).encode())
            logs[digest]=value
            row[side]=digest
        row.update(case=cid,key=key,variant=k)
        instances.append(row)
    absence={(r['case'],r['key']):r for r in instances if r['variant']==17}
    need(len(absence)==66, 'missing-key controls')
    for r in instances:
        ctrl=absence[r['case'],r['key']]
        need(ctrl['head']==ctrl['base']==ctrl['js'] and isinstance(logs[ctrl['head']],list), 'absence control')
        need(r['head']==r['js']==ctrl['head'],('head-delta',r))
        need(r['base']==r['head'] or logs[r['base']]=={'exception':'AttributeError'},('base other',r))
    def count(selected):
        seq=[r for r in instances if r['variant'] in selected]
        errors=[r for r in seq if r['base']!=r['head']]
        return {'inputs':len(seq),'base_attribute_errors':len(errors),
                'base_completed_equal':len(seq)-len(errors),
                'head_exceptions':sum(isinstance(logs[r['head']],dict) for r in seq),
                'head_matches_js':sum(r['js']==r['head'] for r in seq),
                'head_matches_absence':sum(r['head']==absence[r['case'],r['key']]['head'] for r in seq)}
    for r in absence.values():
        t=next(z for z in instances if z['case']==r['case'] and z['key']==r['key'] and z['variant']==0)
        patterns.append({'case':r['case'],'key':r['key'],'base_error_on_null':t['base']!=t['head'],
                         'changed_vs_intact':logs[r['head']]!=byid[r['case']]['expected'],
                         'absent':logs[r['head']]})
    counts={'primary_16_nonobjects':count(range(16)), 'sensitivity_15_nonobjects_and_empty_object':count([*range(15),16]),
            'empty_object':count([16]),'absent':count([17]),'all_unique_substitutions':count(range(17)),
            'record_slots':len(patterns),'changed_slots':sum(p['changed_vs_intact'] for p in patterns),
            'per_replacement':[count([i])for i in range(17)]}
    output(out/'matrix.json',{'variants':'0-15 non_object, 16 empty object, 17 omitted key','runs':instances,'responses':logs})
    output(out/'absence-controls.json',patterns)
    output(out/'counts.json',counts)
    return {k:v for k,v in counts.items() if k!='per_replacement'}


if __name__=='__main__':
    pins()
    dest=Path(sys.argv[1])
    output(dest/'cli.json',stock(dest))
    print(DUMP(sample(dest)))
