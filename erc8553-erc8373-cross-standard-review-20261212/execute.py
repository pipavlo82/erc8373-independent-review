"""Observation only. No expectation or external fixture verdict is loaded here."""
from pathlib import Path
import hashlib,json,subprocess,sys
import model
H=lambda b:hashlib.sha256(b).hexdigest()
raw=lambda obj:json.dumps(obj,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode()
def main():
    data=json.loads(Path('CASES.json').read_bytes())
    output=[];serial=0
    engine=subprocess.Popen(['node','verify.mjs'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    def check(e,k):
        nonlocal serial
        event=e['id'];b=raw(e['statement'])
        engine.stdin.write(json.dumps(dict(key=k,id=e['signature'],body=b.hex(),event=event))+'\n')
        engine.stdin.flush()
        v=json.loads(engine.stdout.readline());serial+=1
        if v['ordinal']!=serial or v['digest']!=H(b) or v['event']!=event or v['key']!=k:raise RuntimeError('verification transcript')
        trace.append(v)
        calls.append({k:v[k] for k in ('event','key','public_key_sha256','valid')})
        return v['valid']
    try:
        for case in data:
            calls=[];trace=[];path=[]
            x=case['input']
            before=H(raw(x))
            if 'events' in x:
                got=model.announcement(x,check,path,'skip' if '--skip' in sys.argv else 'hold')
                got['calls']=calls
            else:got=model.signing(x,path)
            if before!=H(raw(x)):raise ValueError('input mutated')
            output.append(dict(id=case['id'],input_sha256=before,actual=got,steps=path,crypto=trace))
    except Exception:
        print(json.dumps(dict(module_sha256=H(Path(model.__file__).read_bytes()),case=case['id'],completed=len(output))),file=sys.stderr)
        raise
    finally:
        engine.stdin.close()
        if engine.wait()!=0:raise RuntimeError('backend')
    print(json.dumps(dict(module_sha256=H(Path(model.__file__).read_bytes()),call_count=serial,rows=output),separators=(',',':')))
if __name__=='__main__':main()
