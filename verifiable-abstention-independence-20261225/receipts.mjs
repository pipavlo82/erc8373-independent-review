// Replay a specific public SHA256_EQUALS claim via two interfaces to one engine.
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { execFileSync } from "node:child_process";
import { dirname, resolve } from "node:path";
import { pathToFileURL, fileURLToPath } from "node:url";
import assert from "node:assert/strict";

const here = dirname(fileURLToPath(import.meta.url));
const pins = {
  receiptosVerify: "6271cbc93fcc2f639f0e6d9b53e55ea6804b4ba1",
  standaloneRvr: "0c3bdc274c3463a8757bbca8bcc192ccc10d1f67",
  adapterSha256: "03505efc8ee993f118fad2c71f706870d25de0da61a393a1f18f7b310bded235",
  profileDigest: "51f79442e96339ca45e9e6cc0c8232833efbee20e7480df00987dbc97da72948",
};
const expected = "9231822f48b937e7ec096e47eb3db2f79dae91c8520efc36d389788b7c06b277";
const hash = bytes => createHash("sha256").update(bytes).digest("hex");
const checkTree = (where, sha, prefix) => {
  const git = (...args) => execFileSync("git", ["-C", where, ...args], {encoding:"utf8"}).trim();
  assert.equal(git("rev-parse","HEAD"), sha);
  assert.equal(git("status","--porcelain","--untracked-files=no"), "");
  const path = resolve(where,prefix,"conformance/rvr-v0/adapter.py");
  assert.equal(hash(readFileSync(path)), pins.adapterSha256);
  return path;
};
if (!process.argv[3]) throw Error("node receipts.mjs RECEIPTOS_VERIFY_DIR RVR_DIR [--print-only]");
const repo = resolve(process.argv[2]);
checkTree(repo, pins.receiptosVerify, "vendor/rvr");
const adapter = checkTree(resolve(process.argv[3]), pins.standaloneRvr, ".");
const { buildRvrEvidence, recompute } = await import(pathToFileURL(resolve(repo,"src/adapters/rvr.mjs")).href);
const raw = readFileSync(resolve(here, "pair/results.json"));
assert.equal(hash(raw),expected);
const ctrl = Buffer.from(raw);
assert.equal(ctrl.at(-1),10);
ctrl[ctrl.length-1] = 32; // One byte difference, still the same parsed JSON.
assert.deepEqual(JSON.parse(ctrl), JSON.parse(raw));
const [original, changed] = [raw,ctrl].map(b => b.toString("base64"));

const py = [
  "import sys,json,importlib.util as imp",
  "spec = imp.spec_from_file_location('study_rvr',sys.argv[1])",
  "a = imp.module_from_spec(spec)",
  "spec.loader.exec_module(a)",
  "x = json.load(sys.stdin)",
  "m = a.PROFILE_MANIFEST_SCHEMA_PATH.read_bytes()",
  "pin,_,_ = a.audit_profile(a.load_json(a.PROFILE_PATH),a.parse_json_bytes(m,'schema'),m)",
  "assert pin == sys.argv[2]",
  "schema = a.load_json(a.PACKAGE / 'rvr.schema.json')",
  "r = a.recompute(x['originalBundle'],x['candidateCase'],pin,schema)",
  "print(json.dumps(r))",
].join("\n");
const output = { pins, file:"pair/results.json", operation:"SHA256_EQUALS", expected, cases:{} };
for (const [label, bytes, options, status, semantic, replay] of [
  ["asPublished",original,{},"VERIFIED","VERIFIED","REPRODUCED"],
  ["changedBytesOwnBundle",changed,{},"CONTRADICTED","REFUTED","REPRODUCED"],
  ["unavailableOwnBundle",original,{unavailable:true},"INSUFFICIENT_EVIDENCE","UNVERIFIABLE","REPRODUCED"],
  ["changedBytesOriginalBundle",changed,{savedArtifactBase64:original},"CONTRADICTED","REFUTED","DIVERGED"],
]) {
  const input = await buildRvrEvidence(bytes,expected,options);
  const report = await recompute(input);
  const direct = JSON.parse(execFileSync(process.env.STUDY_PYTHON || "python",
    ["-IB","-c",py,adapter,pins.profileDigest], {input: JSON.stringify(input),encoding:"utf8"}));
  assert.deepEqual([report.status,report.semanticOutcome,report.recomputationStatus],[status,semantic,replay],label);
  assert.deepEqual(report.nativeResult,direct);
  assert.equal(input.originalBundle.receipt.verificationProfileDigest,pins.profileDigest);
  assert.equal(input.candidateCase.claim.expectedDigest,expected);
  output.cases[label] = {
    originalReceipt: input.originalBundle.receipt,
    status:report.status, nativeResult:direct, observed:report.observedArtifactDigest,
    matchingNativeOutputs:true,
  };
}
const s = JSON.stringify(output,null,2)+"\n";
if (process.argv.includes("--print-only")) process.stdout.write(s);
else {
  assert.deepEqual(output,JSON.parse(readFileSync(resolve(here,"results/receipts.json"))));
  console.log("MATCH ReceiptOS Verify and standalone RVR, four artifact checks");
}
