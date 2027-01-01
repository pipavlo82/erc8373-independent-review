// Local Verify V2 receipts over available projections. No provider keys or network.
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL,fileURLToPath} from 'node:url';
import {generateKeyPairSync,sign,createHash} from 'node:crypto';
import assert from 'node:assert/strict';
const extended=process.argv.includes('--extension');
const outdir=extended?'results/extra/':'results/';
const root=fileURLToPath(new URL('../',import.meta.url)),home=path.resolve(process.argv[2]);
const load=f=>JSON.parse(fs.readFileSync(path.join(root,f)));
const write=(f,x)=>fs.writeFileSync(path.join(root,f),JSON.stringify(x,null,2)+'\n',{flag:'wx'});
const sha=b=>createHash('sha256').update(b).digest('hex');
const pins=load('data/runtime.json');
for(const f of pins.pinned['pipavlo82/receiptos-verify@'+pins.receiptosVerify].files)
  assert.equal(sha(fs.readFileSync(path.join(home,f.path))),f.sha256,f.path);
const get=n=>import(pathToFileURL(path.join(home,'src',n+'.mjs')).href);
const {verify}=await get('core/verify');
const {canonicalize,digest}=await get('core/common');
const {requestSurface}=await get('core/claim-surface');
const {signingBytesV2}=await get('core/authenticity-v2');
const {recompute}=await get('adapters/rvr');
const {buildCrystalEvidence}=await get('adapters/crystal');
const rows=load(outdir+'numbers.json'),inputs=load(outdir+'rvr-inputs.json');
const reports={},controls={},packets={};
const generate=process.argv.includes('--issue');
const keys=generate?generateKeyPairSync('ed25519'):null;
const id='local-meerise-comparison-ephemeral';
const authority={id,class:'INDEPENDENT_RECOMPUTATION'};
const required=['INTEGRITY','AUTHENTICITY','SUBJECT_BINDING','RECOMPUTATION','EVIDENCE_SUFFICIENCY','SEMANTIC_COMPATIBILITY'];
const packetsPath=outdir+'verify-inputs.json';
if (!generate) Object.assign(packets,load(packetsPath));
const base=extended?'LSO2020R':'L0',other=extended?'BTN2020R':'B0',third=extended?'LSO2019R':'L2';
const pk=generate?keys.publicKey.export({type:'spki',format:'der'}).toString('base64'):packets[base].record.request.policy.trusted_keys[0].spki_base64;
for(const row of rows){
  const i=row.id;
  reports[i]={}; if(generate)packets[i]={};
  for (const [axis,v] of Object.entries(row.views)){
    const adapter=inputs[i][axis];
    const target=sha(canonicalize(v.want)),name=i+'-'+axis;
    assert.equal(target,adapter.candidateCase.claim.expectedDigest);
    if(v.got===null){
      // There are no numeric artifact bytes. Run only the native adapter here.
      const nr=await recompute(adapter);
      assert.equal(nr.status,'INSUFFICIENT_EVIDENCE');
      assert.equal(nr.recomputationStatus,'REPRODUCED');
      assert.equal(nr.semanticOutcome,'UNVERIFIABLE');
      reports[i][axis]={mode:'rvr-adapter-only',overall:nr.status,native:nr.semanticOutcome,replay:nr.recomputationStatus};
      continue;
    }
    const artifact=canonicalize(v.got),observed=sha(artifact);
    assert.equal(adapter.candidateCase.payloadsBase64.artifact,artifact.toString('base64'));
    const request={schema:'receiptos.verify.request.v2',verification_profile:'receiptos.verify.generic.v2',adapter:'rvr',
      claim:{id:'meerise:'+axis,kind:'SHA256_EQUALS',parameters:{expected_digest:target}},
      subject:{kind:'local-projection',id:'meerise:'+name+':'+row.bindings.quickResponse,version:'1',artifact_digest:observed},
      scope:{evidence_member:'artifact'},authority,
      policy:{id:'local-quick-comparison',version:'1',trusted_keys:[{id,spki_base64:pk}],accepted_authorities:[authority],
        required_layers:required,minimum_grade:'LOCAL_RECOMPUTATION',verification_time:1,established_assumptions:[],dependency_results:[]},
      version:'1',time:{not_before:0,not_after:2},assumptions:[],dependencies:[],
      evidence_requirements:['artifact','adapter-input','native-result','execution'],
      evidence:['artifact','adapter-input','native-result'],requested_guarantees:[]};
    if(generate){
      const crystal=await buildCrystalEvidence({session_id:'local-meerise-'+name,
        task:{title:'Public observation comparison '+name},changes:{files_changed:[name+'.json'],diff_sha256:observed},
        metadata:{generated_by:'local-recording',message_count:0,diff_count:0,bindings:row.bindings,view:axis}});
      const entries=[['artifact',artifact],['adapter-input',canonicalize(adapter)],['native-result',canonicalize(adapter.originalBundle.canonicalResult)]];
      const payload={crystal,adapter,guarantees:null,continuity:null};
      const statement={schema:'receiptos.verify.statement.v2',verification_profile:request.verification_profile,
        adapter:'rvr',surface:structuredClone(requestSurface(request)),asserted_result:target===observed?'PASS':'FAIL',
        evidence_manifest:entries.map(([id,b])=>({id,role:id,digest:sha(b),size:b.length})),payload_digest:digest(payload),
        crypto:{provider:'ed25519',key_id:id}};
      const bundle={schema:'receiptos.verify.bundle.v2',canonicalization_profile:'receiptos.verify.canonical-json.v1',
        statement,signature_base64:sign(null,signingBytesV2(statement),keys.privateKey).toString('base64'),
        evidence:entries.map(([id,b])=>({id,bytes_base64:b.toString('base64')})),payload};
      packets[i][axis]={request,bundle};
    }
    const {bundle}=packets[i][axis];
    assert.deepEqual(request,packets[i][axis].request);
    assert.deepEqual(adapter,bundle.payload.adapter);
    assert.deepEqual(Buffer.from(bundle.evidence.find(x=>x.id==='artifact').bytes_base64,'base64'),artifact);
    const report=await verify(request,bundle);
    const l=report.layers;
    const summary={mode:'signed-local-v2',overall:report.overall,reasons:report.reason_codes,
      crystal:l.INTEGRITY?.status,signature:l.AUTHENTICITY?.status,subject:l.SUBJECT_BINDING?.status,
      native:l.RECOMPUTATION?.semanticOutcome,replay:l.RECOMPUTATION?.status,
      compatibility:l.SEMANTIC_COMPATIBILITY?.status,evidence:l.EVIDENCE_SUFFICIENCY?.status,
      packetDigest:digest(bundle)};
    assert.equal(summary.overall,v.expected==='VERIFIED'?'VERIFIED':'CONTRADICTED',name+JSON.stringify(summary));
    for(const key of ['signature','crystal','subject'])assert.equal(summary[key],'VERIFIED');
    assert.equal(summary.evidence,'SUFFICIENT');
    assert.equal(summary.compatibility,'COMPATIBLE');
    assert.equal(summary.replay,'REPRODUCED');
    assert.equal(summary.native,v.expected);
    reports[i][axis]=summary;
  }
}
const original=packets[base].record;
for(const [k,change] of Object.entries({
  'changed-scope':p=>p.request.scope.evidence_member='other-data',
  'unrelated-country':p=>p.request=packets[other].record.request,
  'different-signature':p=>p.bundle.signature_base64=packets[third].record.bundle.signature_base64,
  'different-evidence':p=>p.bundle.evidence[0]=packets[other].record.bundle.evidence[0]
})){
  const p=structuredClone(original); change(p);
  const out=await verify(p.request,p.bundle);
  controls[k]={overall:out.overall,reasons:out.reason_codes};
  assert.notEqual(out.overall,'VERIFIED',k);
}
const result={cases:reports,controls};
if(generate){ write(packetsPath,packets);write(outdir+'verify.json',result); }
else assert.deepEqual(result,load(outdir+'verify.json'));
const vals=Object.values(reports).flatMap(r=>Object.values(r));
console.log('ReceiptOS Verify',vals.filter(x=>x.mode==='signed-local-v2').length,'signed,',vals.filter(x=>x.mode==='rvr-adapter-only').length,'adapter only',controls);
