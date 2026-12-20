// Second implementation for the pinned, ASCII-only NOSAI corpus.
// No KVRM or Python calls. Never opens the upstream answer file or vector oracle.
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { strict as assert } from 'node:assert';

const read = name => readFileSync(new URL(name, import.meta.url));
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const decode = bytes => JSON.parse(new TextDecoder('utf-8', {fatal:true}).decode(bytes));
const pin = (bytes, expected) => { assert.equal(sha(bytes), expected); return bytes };
const strings = (value, rvr = true) => {
  if (value === null || typeof value === 'boolean') return JSON.stringify(value);
  if (typeof value === 'number') {
    assert.ok(!rvr && Number.isFinite(value)); return JSON.stringify(value);
  }
  if (typeof value === 'string') {
    assert.match(value, /^[\x20-\x7e]*$/); return JSON.stringify(value);
  }
  if (Array.isArray(value)) return '[' + value.map(v => strings(v, rvr)).join(',') + ']';
  return '{' + Object.keys(value).sort().map(k =>
    strings(k, rvr) + ':' + strings(value[k], rvr)).join(',') + '}';
};
const hash = x => sha(strings(x));
const kv = x => sha(strings(x, false));
const only = (a, names) => Object.fromEntries(names.split(' ').map(k => [k, a[k]]));
const profileSha = 'afea8854c1b46577f7870cb69e1c0545dec14bc080fd7779aba3071a7243faa1';
const profileBytes = read('profile/verification-profile.json');
const p = decode(profileBytes);
assert.equal(hash(p),profileSha);
assert.equal(profileBytes.toString(), JSON.stringify(p, null, 2) + '\n');
for (const dep of [...Object.values(p.profileSchemaContract), ...p.schemaContracts,
                   p.verificationSpecification]) pin(read('profile/'+dep.path), dep.sha256);
const spec = decode(read('profile/specification.json'));
const claim = decode(read('claim.json'));
assert.deepEqual(claim, spec.claim);
assert.equal(read('claim.json').toString(),strings(claim));
const provenance = decode(pin(read('reference/MANIFEST.json'),
  '27a6e09d7c9263841e5af411b9eb2786b8455a80cf90eb79e6d2f94865b23b32'));
function payload(file) {
  const item = provenance.files.find(x => x.path === file);
  const data = read('evidence/' + file + (file === 'runtime.py' ? '.txt' : ''));
  assert.equal(data.length, item.bytes);
  return pin(data,item.sha256);
}
let scoresCalled = 0;
function predict(state, input) {
  scoresCalled++;
  const high = state.refundable && input.account_verified && input.amount <= 500;
  const scores = high ? {issue_refund:920000,request_human_review:450000}
                      : {request_human_review:850000,issue_refund:150000};
  return Object.entries(scores);
}
function conditions(reg,inputs,state) {
  const env = {...inputs, st_order_state:state.order_state, st_refundable:state.refundable};
  return reg.actions.map(({action_id, support_spec: rule}) => ({
    action_id, passed: (rule.all ?? []).every(({feature,op,value}) => {
      assert.ok(['eq','lte'].includes(op));
      assert.equal(typeof value, typeof env[feature]);
      return op === 'eq' ? env[feature] === value : env[feature] <= value;
    })
  }));
}
function calculate(raw) {
  const receipt = decode(raw.receipt), reg = decode(raw.registry), cfg = decode(raw.config);
  const core = only(receipt, 'receipt_version decision state_snapshot registry runtime_config candidates gate_trace verdict execution');
  const rid = 'kvrx-' + kv(core);
  assert.equal(receipt.receipt_version, '0.1');
  assert.equal(rid, receipt.receipt_id);
  assert.equal(rid, claim.receiptId);
  assert.equal(sha(raw.config),spec.configSha256);
  assert.deepEqual(receipt.runtime_config, {...cfg,config_digest:kv(cfg)});
  if (raw.runtime) assert.equal(sha(raw.runtime),spec.runtimeSha256);
  const registryId = kv(only(reg,'registry_name version required_features context_schema actions'));
  const checks = {receipt_digest:'passed',registry_binding:'failed',
                  gate_trace:'never_ran',selector_scores:'never_ran'};
  const result = {schema:'nosai.kvrm.result.v1',proposition:claim.proposition,receiptId:rid,
    computedReceiptId:rid,computedRegistryDigest:registryId,checks,selectorInvoked:false,
    outcome:'REFUTED',reasonCode:'REGISTRY_MISMATCH'};
  if (registryId !== receipt.registry.digest) return result;
  checks.registry_binding='passed';
  const state = receipt.state_snapshot.state, inputs = receipt.decision.input_features;
  assert.deepEqual(conditions(reg,inputs,state),receipt.gate_trace.evaluated);
  checks.gate_trace='passed';
  if (!raw.runtime) return {...result,outcome:'UNVERIFIABLE',reasonCode:'RUNTIME_WITHHELD'};
  const scores = predict(state,inputs);
  assert.equal(receipt.candidates.length,scores.length);
  scores.forEach(([action,q6],i) => {
    assert.equal(action,receipt.candidates[i].action_id);
    assert.ok(Math.abs(q6-receipt.candidates[i].confidence_q6)<=1);
  });
  assert.equal(receipt.verdict.final_status,'executed');
  assert.equal(receipt.verdict.selected_action_id,scores[0][0]);
  checks.selector_scores='passed';
  return {...result,selectorInvoked:true,outcome:'VERIFIED',reasonCode:'ALL_FOUR_PASSED'};
}
for (const run of ['01','02','03']) {
  const blobs = {config:payload('runtime_config.json'),receipt:payload('receipt.json'),
    registry:payload(run === '03' ? 'registry_drifted.json' : 'registry_match.json')};
  if (run !== '02') blobs.runtime = payload('runtime.py');
  const members = Object.keys(blobs).sort().map(id=>({id,byteLength:String(blobs[id].length),
    digest:sha(blobs[id]),mediaType:id==='runtime'?'text/plain':'application/json',status:'PRESENT'}));
  if (!blobs.runtime) members.push({id:'runtime', status:'UNAVAILABLE',reasonCode:'WITHHELD_BY_DESIGN'});
  const evidence = {schema:'nosai.kvrm.evidence.v1',members};
  const result = calculate(blobs);
  const receipt = {claimDigest:hash(claim), evidenceSetDigest:hash(evidence),
    verificationProfileDigest:profileSha, outcome:result.outcome, reasonCode:result.reasonCode,
    resultDigest:hash(result)};
  for (const [key,value] of Object.entries({result,receipt,evidence})) {
    assert.equal(read('records/'+run+'/'+key+'.json').toString(),strings(value),run+'/'+key);
  }
  console.log(run,result.outcome,receipt.resultDigest);
}
assert.equal(scoresCalled,1);
console.log('9/9 canonical files match. Selector invoked once.');
