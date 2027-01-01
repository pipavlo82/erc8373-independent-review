// Second EIP-712 implementation. Receives signed inputs without expected labels or Python digests.
import { readFileSync } from "node:fs";
import { TypedDataEncoder, verifyTypedData, getAddress, getBytes, version } from "ethers";

function fields(source) {
  return source.split(",").map(part => {
    const [name, type] = part.split(":");
    return { name, type };
  });
}

const receipt = { VerdictReceipt: fields(
  "requestId:bytes32,attemptId:bytes32,targetContract:address,subjectId:bytes32," +
  "deliverableHash:bytes32,criteriaHash:bytes32,verdict:uint8,independence:uint8,reasonCode:uint8," +
  "observedAt:uint64,validUntil:uint64,evaluator:address,client:address,provider:address," +
  "evidenceRoot:bytes32,escalationURI:string,reviewDeadline:uint64,evidenceRuleHash:bytes32,observationFinality:uint8"
) };
const attestation = { IndependenceAttestation: fields(
  "requestId:bytes32,targetContract:address,subjectId:bytes32,evaluator:address," +
  "client:address,provider:address,attester:address,attestedAt:uint64,validUntil:uint64"
) };

function checkSignature(domain, types, body, sig, signer) {
  if (sig == null) return "ABSENT";
  const bytes = getBytes(sig);
  if (bytes.length !== 65) return "LENGTH";
  const s = BigInt("0x" + sig.slice(66, 130));
  if (s > 0x7fffffffffffffffffffffffffffffff5d576e7357a4501ddfe92f46681b20a0n) return "HIGH_S";
  if (![0, 1, 27, 28].includes(bytes[64])) return "INVALID";
  try {
    const actual = verifyTypedData(domain, types, body, sig);
    return actual === getAddress(signer) ? "VALID" : "OTHER_SIGNER";
  } catch {
    return "INVALID";
  }
}

const inputs = JSON.parse(readFileSync(0, "utf8"));
const results = inputs.map(({domain, body, signature, kind}) => {
  const isReceipt = kind === "receipt";
  if (!isReceipt && kind !== "attestation") throw new Error("unknown type");
  const types = isReceipt ? receipt : attestation;
  const signer = isReceipt ? body.evaluator : body.attester;
  return {
    digest: TypedDataEncoder.hash(domain, types, body),
    signature: checkSignature(domain, types, body, signature, signer)
  };
});
console.log(JSON.stringify({ version, results }));
