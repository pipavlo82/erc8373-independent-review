"""Offline comparison against the pinned public snapshot and individual WDI responses."""
from pathlib import Path
import argparse, hashlib, json, sys, re, copy
from decimal import Decimal as D, ROUND_HALF_UP
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / 'data'
EXTRA = '--extension' in sys.argv
OUT = ROOT/'results' / ('extra' if EXTRA else '')
SNAP = 'ea0bb7c2ca5cfe6ada450f9f7123548f036b031402e241821a153121e72b607f'
def require(ok,reason):
    if not ok: raise ValueError(reason)
def unique(pairs):
    result={}
    for k,v in pairs:
        require(k not in result,'duplicate key '+k)
        result[k]=v
    return result
def read(p):
    return json.loads(p.read_bytes(),parse_float=D,object_pairs_hook=unique)
def sha(b): return hashlib.sha256(b).hexdigest()
def digest(p):return sha(p.read_bytes())
def enc(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def emit(p,x):
    raw=(json.dumps(x,indent=2,ensure_ascii=False)+'\n').encode()
    if p.exists():require(p.read_bytes()==raw,'changed '+str(p.name))
    else:p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
def num(x):return '0' if D(x)==0 else format(D(x).normalize(),'f')
def calc(source,claim):
    n=len(claim.partition('.')[2])
    require(re.fullmatch(r'[0-9]{1,12}(?:\.[0-9]{1,4})?',claim) is not None and D(claim)<=100,'bad claim')
    if source is None:return {'outcome':'unavailable','observed':None,'rounded':None,'decimals':n,'difference':None},None,False
    s=D(source); v=D(claim)
    r=s.quantize(D('1').scaleb(-n),rounding=ROUND_HALF_UP)
    same=r==v
    basis=('exact' if v==s else 'rounded') if same else None
    return {'outcome':'match' if same else 'mismatch','observed':source,'rounded':format(r,'f'),'decimals':n,'difference':format(r-v,'f')},basis,r==100 and s<100
def projection(q):
    return {'country':q['claim']['country'],'year':q['claim']['year'],'metric':q['claim']['metric'],'unit':q['claim']['unit'],
            'snapshot':q['source']['snapshotSha256'],'claim':q['claim']['value'],'row':q['source']['locator'],
            'availability':q['availability'],'result':q['result'],'basis':q['matchBasis'],'warning':bool(q['roundingWarning']),
            'decisionStatus':q['decisionStatus'],'signed':q['signed'],'tracked':q['tracked'],'approved':q['approved']}
def derive():
    snap=read(DATA/'snapshot.json');catalog=read(DATA/'catalog.json');plan=read(DATA/'plan.json')
    require(SNAP==digest(DATA/'snapshot.json')==catalog['snapshotSha256']==plan['snapshotSha256'],'snapshot pin')
    require(digest(DATA/'plan.json')=='62bc33b86190cd69497daa93fbaec00c2b314f0a7f82e7e9e1f0b826475823b0','plan pin')
    for f in ('retrieved.json','retrieved-2022.json'):
        for x in read(DATA/f):require(digest(DATA/x['file'])==x['sha256'],x['file'])
    folder=DATA/'boundary'
    supplement=read(folder/'plan.json')
    require(digest(folder/'plan.json')=='7ffa1cfad5a297f4ba9aa24a70bf95c70a4065c04a386fd5bf323f9e2560fc3b' and supplement['snapshot']==SNAP,'follow-up pin')
    for f in read(folder/'wdi.json'):require(digest(folder/f['file'])==f['sha256'],'WDI batch')
    rows=[]
    articles=([q for q in supplement['rows'] if not q['reuse']] if EXTRA else plan['inputs'])
    for plan_item in articles:
        i=plan_item['id']
        route=folder if EXTRA else DATA/'quick'
        inp=route/(i+'.request.json'); res=route/(i+'.response.json'); m=read(route/(i+'.meta.json'))
        q=read(res); t=read(inp)
        require(m['requestSha256']==digest(inp) and m['responseSha256']==digest(res) and m['httpStatus']==200 and m['method']=='POST' and m['url']=='https://meerise.com/check-a-claim.php',i+' transport')
        require(t==plan_item['request'] and t['action']=='quick',i+' request')
        c,y,ind,s=t['country'],t['year'],t['metric'],t['value']
        metric=snap['metrics'][ind]
        value=metric['values'][c].get(str(y))
        wb=(folder/('wdi-'+ind+'.json')) if EXTRA else DATA/'wb'/f'{c}-{y}.json'
        meta,obs=read(wb)
        available=sorted(map(int,metric['values'][c].keys()))
        require(q['availableYears']==available==catalog['metrics'][ind]['availableYears'][c],i+' coverage')
        require(q['type']=='MEERISE/quick-check/v1' and q['claim']==dict(country=c,countryName=snap['countries'][c],year=y,metric=ind,name=metric['name'],unit=metric['unit'],value=s),i+' scope')
        W=[x for x in obs if x['countryiso3code']==c and x['date']==str(y) and x['indicator']['id']==ind]
        require(len(W)==1 and (W[0]['value']==D(value) if value is not None else W[0]['value'] is None),i+' independent WDI')
        url=f'https://api.worldbank.org/v2/country/{c}/indicator/{ind}?date={y}&format=json'
        require(q['source']['url']==url and q['source']['asOf']==snap['asOf'] and q['source']['definition']==metric['definition'] and q['source']['updated']==metric['updated']==meta['lastupdated'] and q['source']['credit']==metric['credit'],i+' provenance')
        require(q['approvalRequired'] is True and q['approved'] is False and q['signed'] is False and q['tracked'] is False and q['payment']==0 and q['independence']=='not_attested' and 'No human decision' in q['decisionNote'],i+' authority')
        r,b,w=calc(value,s)
        expected={'country':c,'year':y,'metric':ind,'unit':metric['unit'],'snapshot':SNAP,'claim':s,'row':f'{ind} / {c} / {y} / value',
                  'availability':'observed' if value is not None else 'missing_observation','result':r,'basis':b,'warning':w,
                  'decisionStatus':'not_yet_decided','signed':False,'tracked':False,'approved':False}
        require(enc(projection(q))==enc(expected),i+' response fields')
        require((w and 'below 100%' in q['roundingWarning'] and 'rounds to 100' in q['roundingWarning']) or (not w and q['roundingWarning'] is None),i+' warning')
        present=value is not None
        common={'country':c,'metric':ind,'year':y,'unit':metric['unit'],'snapshot':SNAP,'asOf':snap['asOf'],'definition':metric['definition']}
        views={}
        for axis,expectedN,observedN in [('record',expected,projection(q)),('precision',s,q['result']['rounded']),('literal',num(s),num(q['result']['observed']) if present else None)]:
            scope={**common,'predicate':axis}
            if axis=='precision':scope['decimals']=r['decimals']
            want={'scope':scope,'number' if axis!='record' else 'record':expectedN}
            got=None if observedN is None else {'scope':scope,'number' if axis!='record' else 'record':observedN}
            status='UNVERIFIABLE' if got is None else ('VERIFIED' if want==got else 'REFUTED')
            views[axis]={'want':want,'got':got,'expected':status}
        rows.append({'id':i,'request':t,'observed':value,'normalized':expected,'worldbank':url,'bindings':{'snapshot':SNAP,'quickRequest':digest(inp),'quickResponse':digest(res),'worldBankResponse':digest(wb)},'views':views})
    require(len({r['id'] for r in rows})==len(rows)==(32 if EXTRA else 10),'case count')
    return rows
if __name__=='__main__':
    rows=derive()
    emit(OUT/'numbers.json',rows)
    print('WDI and decimal comparison OK:',len(rows))
    for t in rows: print(t['id'],t['normalized']['result']['outcome'],t['normalized']['basis'],t['normalized']['warning'],[v['expected']for v in t['views'].values()])
