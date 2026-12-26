"""Post hoc sensitivity analysis only. This is not the author's input manifest."""
import copy
import json
import runpy
import sys
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from replay import HERE, ROOT, READ, DUMP, SHA, coord, pins, replacement_jobs, read_one, need, nodes, invoke, output


def experiment(out):
    pins()
    vectors, jobs = replacement_jobs()
    slots = [(cid, key) for cid,key,kind,_ in jobs if kind==17]
    cases = {c['id']:c for c in vectors['cases']}
    controls = {(v['case'],v['key']):v for v in READ(out/'absence-controls.json')}
    primary = READ(HERE/'replacements.json')['non_object']
    indices = [0,1,2,3,5,6,7,8,10,12,13,15]
    values = [primary[i] for i in indices] + [{},{'intent': None},{'payload': None},{'intent': {}, 'payload': {}}]
    tasks = [[cid,key,i,v] for cid,key in slots for i,v in enumerate(values)]
    need(len({DUMP(v) for v in values})==16 and len(slots)==66, 'composition')
    node = {tag:json.loads(invoke([exe,str(HERE/'node-grid.mjs')],ROOT,DUMP(tasks).encode())) for tag,exe in nodes().items()}
    need(all(len(rows)==len(tasks) for rows in node.values()),'JS lengths')
    programs = {ref:runpy.run_path(str(coord(ref)/'check.py'))['evaluate'] for ref in ['base','head']}
    tally = Counter()
    counts = [0]*len(values)
    transcripts = []
    for index,(cid,key,i,v) in enumerate(tasks):
        trial = copy.deepcopy(cases[cid])
        trial['evidence']['preimages'][key]=v
        b=read_one(programs['base'],trial)
        h=read_one(programs['head'],trial)
        need(h==controls[cid,key]['absent'] and all(rows[index]==h for rows in node.values()),(cid,key,i))
        err=b=={'exception':'AttributeError'}
        need(b==h or err,'unexpected baseline outcome')
        counts[i]+=int(err)
        tally['base_attribute_errors']+=int(err)
        tally['base_completed_equal']+=int(b==h)
        tally['head_matches_js_and_absence']+=1
        transcripts.append([cid,key,i,SHA(DUMP(b).encode()),SHA(DUMP(h).encode())])
    summary=dict(tally,inputs=len(tasks), head_exceptions=0, base_errors_per_variant=counts)
    info=dict(description='Post hoc example of a 12+4 mix. No claim that this is the upstream distribution.',
              primary_indices=indices, substitutions=values, results=summary,rows_sha256=SHA(DUMP(transcripts).encode()),
              format='Rows in input order. Each is [case, key, variant, SHA256(base), SHA256(head)]. Digest the array of rows using ASCII compact JSON with sorted keys.')
    output(out/'composition.json',info)
    print(DUMP(summary))


if __name__=='__main__':
    experiment(Path(sys.argv[1]))
