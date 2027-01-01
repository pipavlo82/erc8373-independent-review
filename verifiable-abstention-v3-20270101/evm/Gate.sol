// SPDX-License-Identifier: CC0-1.0
pragma solidity 0.8.24;

import {IVerifiableAbstention as I, INDEPENDENCE_ATTESTATION_TYPEHASH as TYPEHASH} from "../contracts/IVerifiableAbstention.sol";

// Local conformance harness only. The reference registry does not implement this consumer policy.
// Single trusted EOA. No assertion about the attester's identity or operational independence.
library Gate {
    enum Reason {
        ALLOW,
        ATTESTATION_MISSING,
        ATTESTATION_DIGEST_MISMATCH,
        ATTESTATION_SIGNATURE_INVALID,
        ATTESTER_NOT_TRUSTED,
        ATTESTER_IS_EVALUATOR,
        ATTESTATION_BINDING_MISMATCH,
        ATTESTATION_INVALID_WINDOW,
        ATTESTATION_NOT_YET_VALID,
        ATTESTATION_EXPIRED
    }
    struct Evidence {
        bool present;
        bool hasDigest;
        bytes32 displayed;
        I.IndependenceAttestation a;
        bytes sig;
    }

    function valid(bytes32 h,bytes memory sig,address expected) private pure returns(bool) {
        if (sig.length!=65 || expected==address(0)) return false;
        bytes32 r;
        bytes32 s;
        uint8 v;
        assembly ("memory-safe") {
            r := mload(add(sig, 32))
            s := mload(add(sig, 64))
            v := byte(0,mload(add(sig, 96)))
        }
        if (v<2) v+=27;
        if (v!=27 && v!=28) return false;
        if (uint256(s)>0x7fffffffffffffffffffffffffffffff5d576e7357a4501ddfe92f46681b20a0) return false;
        return ecrecover(h,v,r,s)==expected;
    }

    function evaluate(I.VerdictReceipt memory r, Evidence memory ev, bytes32 domain,
                      address trusted) internal view returns(Reason) {
        if (!ev.present) return Reason.ATTESTATION_MISSING;
        I.IndependenceAttestation memory a=ev.a;
        bytes32 h=keccak256(abi.encodePacked(hex"1901",domain,keccak256(abi.encode(TYPEHASH,a))));
        if (ev.hasDigest && ev.displayed!=h) return Reason.ATTESTATION_DIGEST_MISMATCH;
        if (!valid(h,ev.sig,a.attester)) return Reason.ATTESTATION_SIGNATURE_INVALID;
        if (a.attester!=trusted) return Reason.ATTESTER_NOT_TRUSTED;
        if (a.attester==r.evaluator) return Reason.ATTESTER_IS_EVALUATOR;
        if (a.requestId!=r.requestId || a.targetContract!=r.targetContract || a.subjectId!=r.subjectId ||
            a.evaluator!=r.evaluator || a.client!=r.client || a.provider!=r.provider)
            return Reason.ATTESTATION_BINDING_MISMATCH;
        if (a.validUntil<=a.attestedAt) return Reason.ATTESTATION_INVALID_WINDOW;
        if (block.timestamp<a.attestedAt) return Reason.ATTESTATION_NOT_YET_VALID;
        if (block.timestamp>=a.validUntil) return Reason.ATTESTATION_EXPIRED;
        return Reason.ALLOW;
    }
}

// The caller has already selected the relevant request, attempt and trusted policy.
// This harness returns the attestation gate and the separate first-consumption flag.
contract ExampleConsumer {
    I private immutable registry;
    address private immutable trusted;
    constructor(I r,address t) {registry=r; trusted=t;}
    function act(bytes32 req,bytes32 attempt,Gate.Evidence memory ev) external returns(Gate.Reason,bool) {
        (I.VerdictReceipt memory r,bytes32 d,)=registry.getVerdict(req,attempt);
        Gate.Reason why=Gate.evaluate(r,ev,registry.domainSeparator(),trusted);
        if (why!=Gate.Reason.ALLOW) return (why,false);
        return (why,registry.consumeVerdict(req,attempt,d));
    }
}
