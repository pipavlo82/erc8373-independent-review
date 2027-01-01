"""EIP-712 types transcribed from the draft. No use of expected or test keys."""
from eth_account import Account
from eth_account.messages import encode_typed_data
from eth_keys.constants import SECPK1_N
from eth_utils import keccak, to_checksum_address

from sources import check

DOMAIN = "EIP712Domain(string name,string version,uint256 chainId,address verifyingContract)"
RECEIPT = ("VerdictReceipt(bytes32 requestId,bytes32 attemptId,address targetContract,"
           "bytes32 subjectId,bytes32 deliverableHash,bytes32 criteriaHash,uint8 verdict,"
           "uint8 independence,uint8 reasonCode,uint64 observedAt,uint64 validUntil,"
           "address evaluator,address client,address provider,bytes32 evidenceRoot,"
           "string escalationURI,uint64 reviewDeadline,bytes32 evidenceRuleHash,uint8 observationFinality)")
ATTEST = ("IndependenceAttestation(bytes32 requestId,address targetContract,bytes32 subjectId,"
          "address evaluator,address client,address provider,address attester,uint64 attestedAt,uint64 validUntil)")


def kh(data):
    return "0x" + keccak(data).hex()


def encode(domain, kind, payload):
    name, fields = kind[:-1].split("(")
    typed = [{"type": t, "name": n} for t, n in (z.split() for z in fields.split(","))]
    check({f["name"] for f in typed} == payload.keys(), "unexpected signed fields")
    return encode_typed_data(domain, {name: typed}, payload)


def digest(msg):
    return kh(b"\x19" + msg.version + msg.header + msg.body)


def signature(msg, sig, who):
    """EOA validation. The high-s and wrong-signer cases are upstream fixtures."""
    if sig is None:
        return "ABSENT"
    raw = bytes.fromhex(sig.removeprefix("0x"))
    if len(raw) != 65:
        return "LENGTH"
    if int.from_bytes(raw[32:64], "big") > SECPK1_N // 2:
        return "HIGH_S"
    if raw[-1] not in (0, 1, 27, 28):
        return "INVALID"
    try:
        actual = Account.recover_message(msg, signature=raw)
    except (ValueError, TypeError):
        return "INVALID"
    return "VALID" if actual == to_checksum_address(who) else "OTHER_SIGNER"


def attest(domain, receipt, context):
    """Return the first failure under the published ordering of the nine checks."""
    candidate = context.get("attestation")
    if candidate is None:
        return dict(present=False, valid=False, reason="ATTESTATION_MISSING"), None
    a = candidate["signed"]
    msg = encode(domain, ATTEST, a)
    h = digest(msg)
    sig = signature(msg, candidate.get("signature"), a["attester"])
    trace = dict(digest=h, signature=sig)
    permitted = {v.lower() for v in context["policy"].get("trustedAttesters", [])}
    who = a["attester"].lower()
    fields = ("requestId", "targetContract", "subjectId", "evaluator", "client", "provider")
    checks = [
        (candidate.get("digest", h) == h, "ATTESTATION_DIGEST_MISMATCH"),
        (sig == "VALID", "ATTESTATION_SIGNATURE_INVALID"),
        (int(who, 16) != 0 and who in permitted, "ATTESTER_NOT_TRUSTED"),
        (who != receipt["evaluator"].lower(), "ATTESTER_IS_EVALUATOR"),
        (all(a[k].lower() == receipt[k].lower() for k in fields), "ATTESTATION_BINDING_MISMATCH"),
        (a["attestedAt"] < a["validUntil"], "ATTESTATION_INVALID_WINDOW"),
        (a["attestedAt"] <= context["now"], "ATTESTATION_NOT_YET_VALID"),
        (context["now"] < a["validUntil"], "ATTESTATION_EXPIRED"),
    ]
    for ok, label in checks:
        if not ok:
            return dict(present=True, valid=False, reason=label), trace
    return dict(present=True, valid=True, reason=None, attester=to_checksum_address(who)), trace
