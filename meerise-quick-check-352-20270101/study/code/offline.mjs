// Read-only cross-check with Node standard library. No imports from the producers.
import fs from 'node:fs';
import {createHash,createPublicKey,verify} from 'node:crypto';
import assert from 'node:assert/strict';
const raw=p=>fs.readFileSync(new URL('../'+p,import.meta.url));
const read=p=>JSON.parse(raw(p));
const sha=(...bs)=>{const h=createHash('sha256');for(const b of bs)h.update(b);return h.digest('hex');};
const hex=s=>Buffer.from(s,'hex');
const b64=s=>Buffer.from(s,'base64url');
const eq=assert.deepStrictEqual;
const normalize=x=>Array.isArray(x)?x.map(normalize):x!==null&&typeof x==='object'?
  Object.fromEntries(Object.keys(x).sort().map(k=>[k,normalize(x[k])])):x;
const enc=x=>Buffer.from(JSON.stringify(normalize(x)));
const digest=x=>sha(enc(x));
const size=n=>{const x=Buffer.alloc(4);x.writeUInt32BE(n);return x;};
const join=(...a)=>Buffer.concat(a.map(x=>Buffer.isBuffer(x)?x:Buffer.from(x)));
const context=(name,o)=>join(name,'\0',enc(o));
const signed=(key,msg,sig)=>{
  const pub=createPublicKey({format:'der',type:'spki',key});
  eq(pub.asymmetricKeyType,'ed25519');assert(verify(null,msg,pub,b64(sig)),'signature');
};
const spki=key=>join(hex('302a300506032b6570032100'),hex(key));
// Integer arithmetic on nonnegative base-ten strings. Round halves upward.
function digits(s){assert(/^\d+(\.\d+)?$/.test(s),s);return (s.split('.')[1]||'').length;}
const units=s=>BigInt(s.replace('.',''));
const scale=n=>10n**BigInt(n);
const round=(s,n)=>(2n*units(s)*scale(n)+scale(digits(s)))/(2n*scale(digits(s)));
const same=(s,t)=>units(s)*scale(digits(t))===units(t)*scale(digits(s));
const format=(z,n)=>{
  const s=(z<0n?-z:z).toString().padStart(n+1,'0');
  return (z<0n?'-':'')+(n?s.slice(0,-n)+'.'+s.slice(-n):s);
};
const snap=read('data/snapshot.json');
const pin=sha(raw('data/snapshot.json'));
eq(pin,'ea0bb7c2ca5cfe6ada450f9f7123548f036b031402e241821a153121e72b607f');
eq(sha(raw('data/plan.json')),'62bc33b86190cd69497daa93fbaec00c2b314f0a7f82e7e9e1f0b826475823b0');
eq(sha(raw('data/boundary/plan.json')),'7ffa1cfad5a297f4ba9aa24a70bf95c70a4065c04a386fd5bf323f9e2560fc3b');
const boundary=read('data/boundary/plan.json').rows;
const main=read('data/plan.json').inputs;
const seen=new Set(),found=[],percentages={};
const key=t=>[t.country,t.year,t.metric].join('/');
for(const [k,metric] of Object.entries(snap.metrics)){
  if(!metric.unit.includes('%'))continue;
  const stats=percentages[k]={observations:0,exact:0,warning:[0,0,0,0,0]};
  for(const [c,years] of Object.entries(metric.values))for(const [y,s] of Object.entries(years)){
    const exact=same(s,'100');stats.observations++;
    if (exact)stats.exact++;
    assert(units(s)<=100n*scale(digits(s)));
    for(let n=0;n<=4;n++)if(round(s,n)===100n*scale(n)){
      if(n===0)found.push([c,y,k].join('/'));
      if(!exact)stats.warning[n]++;
    }
  }
}
eq(found.sort(),boundary.map(x=>key(x.request)).sort());eq(found.length,35);
for(const q of boundary){
  eq(q.request.value,'100');eq(q.reuse,main.some(x=>x.id===q.id));
  if(q.reuse)eq(q.request,main.find(x=>x.id===q.id).request);
}
function checkView(v,expected,source,axis){
  const {candidateCase:c,originalBundle:b}=source;
  const a=b.canonicalResult,t=b.receipt;
  eq(v.expected,expected);eq(a.outcome,expected);eq(t.outcome,expected);eq(t.reasonCode,a.reasonCode);
  eq(b.evidenceSet,c.evidenceSet);eq(b.claim,c.claim);eq(b.payloadsBase64,c.payloadsBase64);
  eq(t.claimDigest,digest(c.claim));eq(t.evidenceSetDigest,digest(c.evidenceSet));
  eq(t.resultDigest,digest(a));eq(t.verificationProfileDigest,digest(b.verificationProfile));
  eq(t.verificationProfileDigest,'51f79442e96339ca45e9e6cc0c8232833efbee20e7480df00987dbc97da72948');
  eq(c.claim.expectedDigest,digest(v.want));eq(v.want.scope.predicate,axis);
  eq(a.evaluation.expectedDigest,c.claim.expectedDigest);
  if(expected==='UNVERIFIABLE'){
    eq(c.payloadsBase64,{});eq(v.got,null);eq(a.evaluation.observedDigest,null);
    eq(c.evidenceSet.members[0].status,'UNAVAILABLE');
  }else{
    eq(b64(c.payloadsBase64.artifact),enc(v.got));
    eq(v.got.scope,v.want.scope);
    eq(a.evaluation.observedDigest,digest(v.got));eq(c.evidenceSet.members[0].digest,digest(v.got));
  }
  return t.resultDigest;
}
function checkLocal(signedCase,input,local,row){
  const {request:q,bundle:b}=signedCase, st=b.statement;
  eq(q.policy.trusted_keys.length,1);eq(st.crypto.key_id,q.policy.trusted_keys[0].id);
  signed(b64(q.policy.trusted_keys[0].spki_base64),join('receiptos.verify.statement.v2\0',hex(digest(st))),b.signature_base64);
  eq(b.payload.crystal.metadata.bindings,row.bindings);
  eq(q.subject,st.surface.subject);eq(st.surface.claim,q.claim);
  eq(q.subject.artifact_digest,input.originalBundle.canonicalResult.evaluation.observedDigest);
  eq(q.claim.parameters.expected_digest,input.candidateCase.claim.expectedDigest);
  eq(st.payload_digest,digest(b.payload));eq(digest(b),local.packetDigest);
  eq(b.payload.adapter,input);eq(st.asserted_result,local.native==='VERIFIED'?'PASS':'FAIL');
  const entries={'adapter-input':enc(input),'native-result':enc(input.originalBundle.canonicalResult),
                 artifact:b64(input.candidateCase.payloadsBase64.artifact)};
  eq(b.evidence.map(x=>x.id).sort(),Object.keys(entries).sort());
  eq(st.evidence_manifest.map(x=>x.id).sort(),Object.keys(entries).sort());
  for(const m of st.evidence_manifest){
    const bytes=b64(b.evidence.find(x=>x.id===m.id).bytes_base64);
    eq(bytes,entries[m.id]);eq(m.size,bytes.length);eq(sha(bytes),m.digest);
  }
}
function checkSystem(s,info,recomputed,row){
  const d=s.capsule,p=d.packet,w=p.witness,r=d.guardian_receipt,g=p.guardian,e=p.effect;
  const rec=w.checkpoint.record,c=w.commit,op=g.operation_id;
  eq(s.binding,recomputed);
  eq(digest(recomputed),info.bindingDigest);eq(digest(d),info.capsuleDigest);
  eq(s.intent.session_id,'local-meerise-'+row.id);
  eq(s.intent.input_digest,sha(s.intent.payload));
  eq(JSON.parse(s.intent.payload),{case:row.id,claim:row.request.value,source:row.observed,
    outcome:row.normalized.result.outcome,binding:info.bindingDigest});
  const content='resonance-intent-v23:'+digest(s.intent)+':'+s.intent.payload;
  eq(rec.session_id,content);
  const bytes=join('guardian-v3-effect\0',content),resource=Buffer.from(g.resource);
  eq(bytes,b64(e.bytes_b64));eq(sha(bytes),info.effectBytesDigest);
  const ed=sha('guardian.v3.effect.v1\0',size(resource.length),resource,size(bytes.length),bytes);
  const rd=sha(context('guardian.v3.result.v1',{operation_id:op,status:e.status,effect_digest:ed}));
  eq(e.effect_digest,ed);eq(r.effect_digest,ed);eq(info.rvr.effect_digest,ed);
  eq(e.result_digest,rd);eq(r.result_digest,rd);eq(info.rvr.result_digest,rd);
  eq(rec.effect_lineage_commitment,sha(context('guardian.receiptos.effect-lineage.v1',{effect_digest:ed,result_digest:rd})));
  eq(rec.agent_state_commitment,sha(context('guardian.receiptos.agent-state.v1',{operation_id:op,session_id:content})));
  eq(rec.receipt_log_head,r.witness_head);eq(rec.authorization_registry_commitment,r.consumption_commitment);
  eq(r.signature,g.receipt_signature);eq(r.operation_id,op);eq(rec.operation_id,op);
  eq(r.action_digest,g.action_digest);eq(r.authorization_request_digest,g.request_digest);
  eq(g.authorization_identity,rec.authorization_identity);eq(g.authorization_identity,r.authorization_identity_digest);
  eq(rec.freshness_challenge_digest,sha(d.challenge));
  const {signature,...body}=r;
  signed(spki(d.receipt_public_key),context('guardian.receipt-lineage.v2',body),signature);
  const ck=context('guardian.external-checkpoint.v2',rec);
  signed(spki(d.guardian_signer_public_key),ck,w.checkpoint.signature);
  eq(sha(ck),w.checkpoint_digest);eq(c.checkpoint_digest,w.checkpoint_digest);
  eq(c.guardian_signer_key_id,sha(hex(d.guardian_signer_public_key)));eq(c.witness_key_id,sha(hex(d.witness_public_key)));
  eq(rec.guardian_signer_key_id,c.guardian_signer_key_id);eq(rec.witness_key_id,c.witness_key_id);
  const {schema,commit_digest,...cb}=c;
  const dom='guardian.external-witness.commit.role-separated.v2';
  eq(sha(context(dom,cb)),commit_digest);
  signed(spki(d.witness_public_key),context(dom,c),w.commit_signature);
  eq(c.sequence,1);eq(c.epoch,d.epoch);eq(rec.epoch,d.epoch);
  eq(p.lineage.commit_digest,c.commit_digest);eq(p.lineage.checkpoint_digest,w.checkpoint_digest);
  eq(w.trust_class,'LOCAL_MODEL');eq(p.execution_authorized,false);eq(w.execution_authorized,false);
  eq(p.grant_issued,false);eq(w.grant_issued,false);eq(p.authority,'NONE');eq(c.authority,'NONE');eq(rec.authority,'NONE');
  eq(info.veca.status,'VERIFIED_SCOPED');eq(info.veca.execution_authority,'NONE');eq(info.rvr.status,'VERIFIED');
  eq(info.oracle.status,'VERIFIED_SCOPED');eq(info.wrongEffect.rvr,'REFUTED');eq(info.wrongEffect.veca,'UNKNOWN');
}
const table=[],counts={},all=[];
const abistatus={VERIFIED:'COMPATIBLE',REFUTED:'CONTRADICTED',UNVERIFIABLE:'INSUFFICIENT_EVIDENCE'};
for(const [type,prefix,folder,plan] of [
    ['initial','results/','data/quick/',main],['additional','results/extra/','data/boundary/',boundary.filter(x=>!x.reuse)]]){
  const files=f=>read(prefix+f+'.json');
  const rows=files('numbers'), abi=files('semantic'), rv=files('rvr'),inputs=files('rvr-inputs');
  const ts=files('cross-bun').exactBundleAndReplayDigests,local=files('verify'),packets=files('verify-inputs'),sys=files('system');
  eq(plan.map(z=>z.id),rows.map(z=>z.id));
  eq(Object.values(abi.controls).filter(x=>x.status==='CONTRADICTED').length,9);
  eq(abi.controls['missing-basis'].status,'INSUFFICIENT_EVIDENCE');
  eq(rv.controls['missing-committed-bytes'].recomputationStatus,'CANNOT_RECOMPUTE');
  eq(local.controls['different-evidence'].overall,'REJECTED_MALFORMED');
  for(const k of ['changed-scope','unrelated-country','different-signature'])eq(local.controls[k].overall,'CONTRADICTED');
  for(const x of Object.values(sys.controls))eq(x.status,'REFUTED');
  for(const row of rows){
    const i=row.id,req=row.request,{country,year,metric,value}=req;
    const unique=key(req)+'/'+value;assert(!seen.has(unique));seen.add(unique);
    const q=read(folder+i+'.response.json'),x=snap.metrics[metric].values[country][String(year)]??null;
    const orig=read(folder+i+'.request.json'),n=digits(value);
    eq(orig,req);eq(orig,plan.find(t=>t.id===i).request);
    eq(q.claim.value,value);eq(q.claim.country,country);eq(q.claim.metric,metric);eq(q.claim.year,year);
    eq(q.source.snapshotSha256,pin);eq(q.result.observed,x);eq(q.result.decimals,n);eq(row.observed,x);
    eq(q.approved,false);eq(q.tracked,false);eq(q.signed,false);eq(q.independence,'not_attested');
    const wdi=type==='initial'?'data/wb/'+country+'-'+year+'.json':folder+'wdi-'+metric+'.json';
    eq(row.bindings,{quickRequest:sha(raw(folder+i+'.request.json')),quickResponse:sha(raw(folder+i+'.response.json')),
       worldBankResponse:sha(raw(wdi)),snapshot:pin});
    const claim=x===null?null:units(value),z=x===null?null:round(x,n);
    const exact=x!==null&&same(x,value),match=x!==null&&claim===z;
    const warning=x!==null&&!same(x,'100')&&z===100n*scale(n);
    eq(q.result.rounded,x===null?null:format(z,n));eq(q.result.difference,x===null?null:format(z-claim,n));
    eq(q.result.outcome,x===null?'unavailable':match?'match':'mismatch');
    eq(q.matchBasis,match?(exact?'exact':'rounded'):null);eq(Boolean(q.roundingWarning),warning);
    eq(row.normalized.result,q.result);eq(row.normalized.basis,q.matchBasis);eq(row.normalized.warning,warning);
    const verdict=yes=>x===null?'UNVERIFIABLE':yes?'VERIFIED':'REFUTED';
    const states={record:'VERIFIED',precision:verdict(match),literal:verdict(exact)};
    const report={case:i,series:metric,country,year,claim:value,observed:x,rounded:q.result.rounded,warning,basis:q.matchBasis,states};
    for (const [axis,status] of Object.entries(states)){
      const v=row.views[axis],k=rv.cases[i][axis],b=local.cases[i][axis];
      eq(v.want.scope.snapshot,pin);eq(v.want.scope.country,country);eq(v.want.scope.year,year);eq(v.want.scope.metric,metric);
      eq(v.want.scope.definition,snap.metrics[metric].definition);eq(v.want.scope.unit,q.claim.unit);
      if(axis==='record'){eq(v.want.record,row.normalized);eq(v.got.record,row.normalized);}
      if(axis==='precision'){eq(v.want.number,value);eq(v.want.scope.decimals,n);if(x!==null)eq(v.got.number,q.result.rounded);}
      if(axis==='literal'){assert(same(v.want.number,value));if(x!==null)assert(same(v.got.number,x));}
      eq(k.canonicalResultDigest,checkView(v,status,inputs[i][axis],axis));
      eq(ts[i][axis],k.canonicalResultDigest);
      eq(abi.cases[i][axis].status,abistatus[status]);eq(k.verificationOutcome,status);eq(k.recomputationStatus,'REPRODUCED');
      eq(b.native,status);eq(b.replay,'REPRODUCED');
      if (status!=='UNVERIFIABLE'){
        checkLocal(packets[i][axis],inputs[i][axis],b,row);
        eq(b.overall,status==='VERIFIED'?'VERIFIED':'CONTRADICTED');
      }else{eq(b.mode,'rvr-adapter-only');eq(b.overall,'INSUFFICIENT_EVIDENCE');}
      counts[status]=(counts[status]||0)+1;
    }
    const bindings={case:i,schema:'local.meerise.review.v1',source:row.bindings,typedRow:digest(row),
      results:{semantic:digest(abi.cases[i]),rvr:digest(rv.cases[i]),verify:digest(local.cases[i])},
      rvrBundles:digest(inputs[i]),signedLocalPackets:digest(packets[i])};
    checkSystem(files('system/'+i),sys.cases[i],bindings,row);
    all.push(report);
  }
}
const group=boundary.map(x=>all.find(q=>q.case===x.id));
eq(group.every(x=>x.claim==='100'&&x.states.precision==='VERIFIED'),true);
eq(group.filter(x=>x.warning&&x.basis==='rounded').length,17);
eq(group.filter(x=>!x.warning&&x.basis==='exact').length,18);
eq(counts,{VERIFIED:100,REFUTED:24,UNVERIFIABLE:2});
eq(seen.size,42);
// Derive the adjacent years without reading the Python pairing rule.
const study=read('results/pairs.json'),computed=new Map(),distribution={UP:0,DOWN:0,EQUAL:0};
for(const left of group)for(const right of group){
  if(left.country!==right.country || left.series!==right.series || right.year-left.year!==1)continue;
  const a=left.observed,b=right.observed,den=Math.max(digits(a),digits(b));
  const diff=units(b)*scale(den-digits(b))-units(a)*scale(den-digits(a));
  const sign=diff>0n?'UP':diff<0n?'DOWN':'EQUAL';
  distribution[sign]++;
  const ids=[left.case,right.case];
  const paths=ids.map(id=>(main.some(x=>x.id===id)?'data/quick/':'data/boundary/')+id+'.response.json');
  const projection=q=>[q.result.outcome,q.result.rounded,q.matchBasis,q.roundingWarning];
  const [first,last]=paths.map(p=>projection(read(p)));
  computed.set(ids.join('/'),{country:left.country,metric:left.series,years:[left.year,right.year],ids,paths,
    responseSha256:paths.map(p=>sha(raw(p))),observed:[a,b],
    sameMatchRoundedBasisAndWarning:JSON.stringify(first)===JSON.stringify(last),
    direction:sign,changePercentagePoints:format(diff,den)});
}
eq(computed.size,25);eq(distribution,{UP:8,DOWN:4,EQUAL:13});
eq(study.counts,distribution);eq(study.adjacentPairs,computed.size);eq(study.pairs.length,computed.size);
for(const row of study.pairs){
  const ix=row.ids.join('/');eq(computed.get(ix),row);computed.delete(ix);
}
eq(computed.size,0);
console.log(JSON.stringify({percentages,wholePercent100:group.length,seen:seen.size,views:counts,
  verifyPackets:counts.VERIFIED+counts.REFUTED,system:all.length,signaturesChecked:3*all.length+counts.VERIFIED+counts.REFUTED},null,2));
