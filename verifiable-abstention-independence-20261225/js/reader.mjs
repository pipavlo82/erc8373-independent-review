// A second reader for the frozen signed experiment, using ethers only.
// The policy and fixtures here are ASCII JSON with integer times.
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import { TypedDataEncoder as E, verifyTypedData, version, id, ZeroHash, ZeroAddress } from "ethers";

const read = name => JSON.parse(readFileSync(new URL("../"+name, import.meta.url)));
const ordered = value => value && typeof value === "object"
  ? Array.isArray(value) ? value.map(ordered)
    : Object.fromEntries(Object.keys(value).sort().map(k => [k, ordered(value[k])]))
  : value;
const fingerprint = value => createHash("sha256").update(JSON.stringify(ordered(value))).digest("hex");
const p = read("pair/policy.json");
const h = fingerprint(p);
assert.equal(version,"6.16.0");
assert.equal(h, "dcec67a9a0d93b06a5e632bb3ef17ec2f78c46e3a30ccf82b6b66695869c99c2");
const fields = s => s.trim().split(/\s+/).map(f => {
  const [name,type] = f.split(":");
  return {name,type};
});
const receiptType = v => ({VerdictReceipt: fields(
  "requestId:bytes32 attemptId:bytes32 targetContract:address subjectId:bytes32 deliverableHash:bytes32 "+
  (v === "v2" ? "criteriaHash:bytes32 " : "")+
  "verdict:uint8 independence:uint8 reasonCode:uint8 observedAt:uint64 validUntil:uint64 "+
  "evaluator:address client:address provider:address evidenceRoot:bytes32 escalationURI:string reviewDeadline:uint64"
)});
const confirmationType = {ControlAttestation: fields(
  "policySha256:bytes32 receiptDigest:bytes32 subjectId:bytes32 evaluator:address "+
  "clientDoesNotControl:bool providerDoesNotControl:bool validFrom:uint64 validUntil:uint64"
)};
function inspect(domain, types, env) {
  const {message,signature} = env;
  assert.deepEqual(Object.keys(message).sort(), Object.values(types)[0].map(f=>f.name).sort());
  assert.match(signature,/^0x[0-9a-f]{128}1[bc]$/);
  return {digest:E.hash(domain,types,message), signer:verifyTypedData(domain,types,message,signature).toLowerCase()};
}
function classify(v, envelope, extra) {
  const m = envelope.message;
  const {digest,signer} = inspect(p.domain, receiptType(v), envelope);
  const bound = Object.entries(p.binding).every(([k,x]) => m[k]===x)
    && (v==="v1" || m.criteriaHash===p.v2CriteriaHash);
  const distinct = ![ZeroAddress,m.client,m.provider].includes(m.evaluator);
  const valid = m.verdict === 1 && m.reasonCode===1 && m.evidenceRoot!==ZeroHash;
  const confirm = extra ? inspect(p.confirmationDomain,confirmationType,extra) : null;
  function decide() {
    if (signer!==m.evaluator) return "RECEIPT_SIGNATURE";
    if (!bound) return "BINDING";
    if (!valid) return "NOT_FIXED_PASS";
    if (p.now < m.observedAt || p.now >= m.validUntil) return "RECEIPT_WINDOW";
    if (!distinct || m.independence!==2) return "DISCLOSURE";
    if (!confirm) return "NO_ATTESTATION";
    if (confirm.signer !== p.trustedAttester ||
        [m.evaluator,m.client,m.provider].includes(confirm.signer)) return "ATTESTER";
    const x = extra.message;
    if (x.policySha256!=="0x"+h) return "POLICY";
    if (x.receiptDigest!==digest) return "RECEIPT";
    if (x.subjectId!==m.subjectId) return "SUBJECT";
    if (x.evaluator!==m.evaluator) return "EVALUATOR";
    if (p.now < x.validFrom || p.now >= x.validUntil) return "ATTESTATION_WINDOW";
    if (x.clientDoesNotControl!==true || x.providerDoesNotControl!==true) return "CONTROL_CLAIM";
    return "ATTESTED";
  }
  const reason = decide();
  return {digest,signer,confirm,reason,result:reason==="ATTESTED"?"SATISFIED":"NOT_ESTABLISHED"};
}

function checkPair(v) {
  const {receipt,confirmation,controls} = read("pair/"+v+".json");
  const type = E.from(receiptType(v)).encodeType("VerdictReceipt");
  const a = classify(v,receipt,null);
  const b = classify(v,receipt,confirmation);
  const checks = {};
  for (const [name,env] of Object.entries(controls)) {
    const r = "requestId" in env.message ? classify(v,env,confirmation) : classify(v,receipt,env);
    assert.equal(r.result,"NOT_ESTABLISHED");
    checks[name] = {reason:r.reason, receiptSigner:r.signer, confirmationSigner:r.confirm.signer};
  }
  const other = read("pair/"+(v==="v1"?"v2":"v1")+".json");
  const cross = classify(v,receipt,other.confirmation);
  assert.equal(cross.reason,"RECEIPT");
  // Compare to the Python observations after evaluation.
  const expected = read("pair/results.json").pairs[v];
  assert.equal(id(type), expected.type_hash);
  for (const [label,r] of [["A",a],["B",b]]) {
    assert.equal(r.digest, expected[label].receipt_digest);
    assert.equal(r.result,expected[label].result);
    assert.equal(r.reason,expected[label].reason);
    assert.equal(r.signer,p.binding.evaluator);
    assert.equal(fingerprint([type,p.domain,receipt]),expected[label].signed_receipt_sha256);
  }
  assert.equal(b.confirm.signer,p.trustedAttester);
  assert.deepEqual(Object.fromEntries(Object.entries(checks).map(([k,r])=>[k,r.reason])),expected.signed_controls);
  return {a,b,checks,crossVersionConfirmation:cross.reason};
}

if (process.argv.includes("--source")) {
  // A pinned archive's vector JSON, passed by replay.py.
  const data = JSON.parse(readFileSync(0));
  const v = data.vectors.length === 18 ? "v2" : "v1";
  const types = receiptType(v);
  assert.equal(E.hashDomain(data.domain),data.eip712.domainSeparator);
  assert.equal(id(E.from(types).encodeType("VerdictReceipt")),data.eip712.typeHash);
  const digests = Object.fromEntries(data.vectors.map(row=>[row.id,E.hash(data.domain,types,row.receipt)]));
  for (const row of data.vectors) assert.equal(digests[row.id],row.expected.digest);
  console.log(JSON.stringify({v,digests}));
} else {
  const result = {ethers:version, policy:h, v1:checkPair("v1"), v2:checkPair("v2")};
  if (process.argv.includes("--print-only")) console.log(JSON.stringify(result,null,2));
  else {
    assert.deepEqual(result,read("results/ethers.json"));
    console.log("MATCH ethers, both signed pairs, 26 controls and two cross-version checks");
  }
}
