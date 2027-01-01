// Three caller-defined predicates, independently of the signed Verify envelope.
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL,fileURLToPath} from 'node:url';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const extended=process.argv.includes('--extension');
const outdir=extended?'results/extra/':'results/';
const root=fileURLToPath(new URL('../',import.meta.url)), home=path.resolve(process.argv[2]);
const read=f=>JSON.parse(fs.readFileSync(path.join(root,f)));
const sha=x=>createHash('sha256').update(x).digest('hex');
const pins=read('data/runtime.json');
for (const f of pins.pinned['pipavlo82/receiptos-verify@'+pins.receiptosVerify].files)
  assert.equal(sha(fs.readFileSync(path.join(home,f.path))),f.sha256,f.path);
const {evaluateSemanticAbi}=await import(pathToFileURL(path.join(home,'src/adapters/semantic-abi-v2.mjs')).href);
const rows=read(outdir+'numbers.json');
const basis=['quick','snapshot','wdi'];
const ctx={verification_time:1,established_assumptions:[],dependency_results:[],evidence_basis:basis};
function decl(view){
  if (view===null) return null;
  const {scope,...parameters}=view;
  return {claim:{id:'meerise.'+scope.predicate,kind:'EXACT_OBSERVATION',parameters},
    subject:{kind:'public-series',id:[scope.country,scope.metric,scope.year].join('/'),version:'1'},scope,
    authority:{id:'local-meerise-comparison',class:'INDEPENDENT_RECOMPUTATION'},
    policy:{id:'frozen-public-inputs',version:'1'},version:'1',time:{not_before:0,not_after:2},
    assumptions:[],dependencies:[],evidence_requirements:basis};
}
function check(expected,observed,context,goal,id){
  const r=evaluateSemanticAbi({expected,observed,context});
  const m=r.nativeResult.manifest_validation;
  const answer={status:r.status,reasonCodes:r.reasonCodes,edge:r.observedSemanticPair,
    valid:r.nativeResult.link?.valid??null,manifests:m===null?null:[m.producer.valid,m.consumer.valid]};
  assert.equal(answer.status,goal,id+' '+JSON.stringify(answer));
  if (observed) assert.deepEqual(answer.manifests,[true,true]);
  if (goal!=='INSUFFICIENT_EVIDENCE') assert.equal(answer.valid,goal==='COMPATIBLE');
  return answer;
}
const mapping={VERIFIED:'COMPATIBLE',REFUTED:'CONTRADICTED',UNVERIFIABLE:'INSUFFICIENT_EVIDENCE'};
const cases={}, controls={};
for (const row of rows){
  cases[row.id]={};
  for(const [axis,v] of Object.entries(row.views)){
    cases[row.id][axis]=check(decl(v.want),decl(v.got),ctx,mapping[v.expected],row.id+' '+axis);
  }
}
const lesotho=rows.find(x=>x.id===(extended?'LSO2020R':'L0')),bhutan=rows.find(x=>x.id===(extended?'BTN2020R':'B0'));
const full=decl(lesotho.views.record.want);
for (const [name,change] of Object.entries({
  'generation-to-consumption':x=>x.scope.definition='Share of total final energy consumption from renewable sources.',
  'changing-the-year':x=>x.scope.year++,
  'other-snapshot':x=>x.scope.snapshot='0'.repeat(64),
  'suppress-warning':x=>x.claim.parameters.record.warning=false,
  'assert-human-approval':x=>x.claim.parameters.record.approved=true,
  'signed-instead-of-unsigned':x=>x.claim.parameters.record.signed=true,
  'rounded-as-exact':x=>x.claim.parameters.record.basis='exact'
})){
  const altered=structuredClone(full); change(altered);
  controls[name]=check(altered,full,ctx,'CONTRADICTED',name);
}
controls['same-display-different-country']=check(decl(bhutan.views.precision.want),decl(lesotho.views.precision.got),ctx,'CONTRADICTED','country');
controls['same-number-different-predicate']=check(decl(lesotho.views.literal.want),decl(lesotho.views.precision.got),ctx,'CONTRADICTED','predicate');
controls['missing-basis']=check(full,full,{...ctx,evidence_basis:['quick']},'INSUFFICIENT_EVIDENCE','basis');
const output={cases,controls};
const f=path.join(root,outdir+'semantic.json');
if(fs.existsSync(f))assert.deepEqual(output,read(outdir+'semantic.json'));
else fs.writeFileSync(f,JSON.stringify(output,null,2)+'\n',{flag:'wx'});
console.log('Semantic ABI',Object.values(cases).flatMap(x=>Object.values(x)).reduce((o,v)=>({...o,[v.status]:(o[v.status]||0)+1}),{}),'controls',Object.keys(controls).length);
