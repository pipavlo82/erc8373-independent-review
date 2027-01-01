// SPDX-License-Identifier: CC0-1.0
pragma solidity 0.8.24;

import {IVerifiableAbstention as I} from "../contracts/IVerifiableAbstention.sol";
import {LocalRegistry} from "./Base.sol";
import {Fixtures as F} from "./Fixtures.sol";

import {Gate, ExampleConsumer} from "./Gate.sol";

contract ReceiptClock is LocalRegistry {
    function test_signed_four_times_and_one_effect() public {
        (I.VerdictReceipt memory r,bytes memory sig)=F.pass();
        vm.warp(r.observedAt-1);
        require(reg.recordVerdict(r,sig)==F.PASS,"source digest");
        stateCheck(r,F.PASS,false);
        (bool ok,uint8 v,uint8 reason)=reg.isActionable(r);
        require(!ok && v==3 && reason==6,"V19");
        vm.expectPartialRevert(I.VerdictNotActionable.selector);
        reg.consumeVerdict(r.requestId,r.attemptId,F.PASS);
        vm.warp(r.observedAt);
        (ok,v,reason)=reg.isActionable(r);
        require(ok && v==1 && reason==1,"V29");
        vm.warp(r.validUntil-1);
        (ok,v,reason)=reg.isActionable(r);
        require(ok && v==1 && reason==1,"V30");
        vm.recordLogs();
        require(reg.consumeVerdict(r.requestId,r.attemptId,F.PASS),"first");
        consumptionLog(r,F.PASS,address(this));
        vm.warp(r.validUntil);
        vm.recordLogs();
        require(!reg.consumeVerdict(r.requestId,r.attemptId,F.PASS),"retry after expiry");
        require(vm.getRecordedLogs().length==0,"no duplicate effect");
        vm.expectPartialRevert(I.DigestMismatch.selector);
        reg.consumeVerdict(r.requestId,r.attemptId,bytes32(0));
        stateCheck(r,F.PASS,true);
    }

    function test_signed_exact_expiry_unused() public {
        (I.VerdictReceipt memory r,bytes memory sig)=F.pass();
        vm.warp(r.validUntil);
        require(reg.recordVerdict(r,sig)==F.PASS);
        (bool ok,uint8 v,uint8 reason)=reg.isActionable(r);
        require(!ok && v==4 && reason==7,"V20");
        vm.expectPartialRevert(I.VerdictNotActionable.selector);
        reg.consumeVerdict(r.requestId,r.attemptId,F.PASS);
        stateCheck(r,F.PASS,false);
    }
}


contract SignedControls is LocalRegistry {
    ExampleConsumer private consumer;
    I.VerdictReceipt private stored;

    function start() private {
        vm.warp(F.NOW);
        (I.VerdictReceipt memory r,bytes memory sig)=F.pass();
        require(reg.recordVerdict(r,sig)==F.PASS);
        stored=r;
        consumer=new ExampleConsumer(reg,F.TRUST);
    }

    function good() private pure returns(Gate.Evidence memory e) {
        e.present=true;
        e.hasDigest=true;
        (e.a,e.sig,e.displayed)=F.good();
    }

    function hold(Gate.Evidence memory e,Gate.Reason expected) private {
        vm.recordLogs();
        (Gate.Reason why,bool first)=consumer.act(stored.requestId,stored.attemptId,e);
        require(!first && why==expected && vm.getRecordedLogs().length==0,"hold/no effect");
        stateCheck(stored,F.PASS,false);
    }

    function test_A_then_B_then_exact_retry() public {
        start();
        Gate.Evidence memory empty;
        (bool ready,,)=reg.isActionable(stored);
        require(ready,"disclosure gate");
        uint256 previous=block.timestamp;
        hold(empty,Gate.Reason.ATTESTATION_MISSING);
        Gate.Evidence memory e=good();
        vm.recordLogs();
        (Gate.Reason why,bool first)=consumer.act(stored.requestId,stored.attemptId,e);
        require(first && why==Gate.Reason.ALLOW && previous==block.timestamp,"B");
        consumptionLog(stored,F.PASS,address(consumer));
        stateCheck(stored,F.PASS,true);
        vm.recordLogs();
        (why,first)=consumer.act(stored.requestId,stored.attemptId,e);
        require(why==Gate.Reason.ALLOW && !first && vm.getRecordedLogs().length==0,"idempotent retry");
        stateCheck(stored,F.PASS,true);
    }

    function test_C_displayed_digest_then_E_no_digest() public {
        start();
        Gate.Evidence memory e=good();
        e.displayed=bytes32(0);
        hold(e,Gate.Reason.ATTESTATION_DIGEST_MISMATCH);
        e.hasDigest=false;
        (Gate.Reason why,bool first)=consumer.act(stored.requestId,stored.attemptId,e);
        require(why==Gate.Reason.ALLOW && first,"optional field");
        stateCheck(stored,F.PASS,true);
    }

    function test_D_empty_window_and_K_other_subject() public {
        start();
        Gate.Evidence memory e=good();
        (e.a,e.sig,e.displayed)=F.emptyWindow();
        hold(e,Gate.Reason.ATTESTATION_INVALID_WINDOW);
        (e.a,e.sig,e.displayed)=F.otherSubject();
        hold(e,Gate.Reason.ATTESTATION_BINDING_MISMATCH);
    }

    function test_F_G_attestation_open() public {
        start();
        Gate.Evidence memory e=good();
        vm.warp(e.a.attestedAt-1);
        hold(e,Gate.Reason.ATTESTATION_NOT_YET_VALID);
        vm.warp(e.a.attestedAt);
        (Gate.Reason why,bool ok)=consumer.act(stored.requestId,stored.attemptId,e);
        require(why==Gate.Reason.ALLOW && ok);
        stateCheck(stored,F.PASS,true);
    }

    function test_H_I_attestation_close() public {
        start();
        Gate.Evidence memory e=good();
        vm.warp(e.a.validUntil-1);
        require(Gate.evaluate(stored,e,reg.domainSeparator(),F.TRUST)==Gate.Reason.ALLOW);
        vm.warp(e.a.validUntil);
        hold(e,Gate.Reason.ATTESTATION_EXPIRED);
    }

    function test_J_trust_is_external() public {
        start();
        consumer=new ExampleConsumer(reg,address(0));
        hold(good(),Gate.Reason.ATTESTER_NOT_TRUSTED);
    }

    function test_L_unsigned_receipt_not_stored() public {
        vm.warp(F.NOW);
        (I.VerdictReceipt memory r,)=F.pass();
        vm.expectPartialRevert(I.InvalidSignature.selector);
        reg.recordVerdict(r,"");
        vm.expectPartialRevert(I.VerdictNotFound.selector);
        reg.getVerdict(r.requestId,r.attemptId);
    }

    function test_M_disclosure_only_direct_registry_control() public {
        start();
        vm.recordLogs();
        require(reg.consumeVerdict(stored.requestId,stored.attemptId,F.PASS));
        consumptionLog(stored,F.PASS,address(this));
        stateCheck(stored,F.PASS,true);
    }
}

// Deterministic ERC-1271 test double. It approves only the two configured messages.
// It is separate from the EOA evaluator in the pinned signed V29.
contract EvaluatorFixture {
    bytes32 private first;
    bytes32 private second;
    bool private unavailable;
    function allow(bytes32 a,bytes32 b) external { first=a; second=b; }
    function setUnavailable() external { unavailable=true; }
    function isValidSignature(bytes32 d,bytes calldata s) external view returns(bytes4) {
        require(!unavailable,"unavailable");
        if ((d==first || d==second) && keccak256(s)==keccak256(hex"010203")) return 0x1626ba7e;
        return 0xffffffff;
    }
}

contract ContractSignerControls is LocalRegistry {
    function pair(bool differentCriteria) private returns(I.VerdictReceipt memory a,I.VerdictReceipt memory b) {
        vm.warp(F.NOW);
        EvaluatorFixture e=new EvaluatorFixture();
        (a,)=F.pass();
        (b,)=F.pass();
        a.evaluator=address(e);
        b.evaluator=address(e);
        b.verdict=I.Verdict.FAIL;
        if (differentCriteria) {
            b.criteriaHash=F.SECOND_CRITERIA;
            b.reasonCode=2;
        } else {
            b.observedAt+=60;
            b.reasonCode=3;
        }
        e.allow(reg.verdictDigest(a),reg.verdictDigest(b));
    }

    function conflict(I.VerdictReceipt memory before_,I.VerdictReceipt memory later,bool used) private {
        bytes32 h=reg.verdictDigest(before_);
        vm.recordLogs();
        vm.expectPartialRevert(I.AttemptConflict.selector);
        reg.recordVerdict(later,hex"010203");
        require(vm.getRecordedLogs().length==0,"no new record");
        stateCheck(before_,h,used);
    }

    function test_1271_magic_nonmagic_revert_and_duplicate() public {
        (I.VerdictReceipt memory a,)=pair(false);
        vm.expectPartialRevert(I.InvalidSignature.selector);
        reg.recordVerdict(a,hex"04");
        vm.expectPartialRevert(I.VerdictNotFound.selector);
        reg.getVerdict(a.requestId,a.attemptId);
        bytes32 h=reg.recordVerdict(a,hex"010203");
        vm.recordLogs();
        require(reg.recordVerdict(a,hex"010203")==h && vm.getRecordedLogs().length==0);
        EvaluatorFixture(a.evaluator).setUnavailable();
        vm.expectPartialRevert(I.InvalidSignature.selector);
        reg.recordVerdict(a,hex"010203");
        stateCheck(a,h,false);
    }

    function test_1271_V09_post_consumption_ordering() public {
        (I.VerdictReceipt memory a,I.VerdictReceipt memory b)=pair(false);
        bytes32 h=reg.recordVerdict(a,hex"010203");
        vm.recordLogs();
        require(reg.consumeVerdict(a.requestId,a.attemptId,h));
        consumptionLog(a,h,address(this));
        conflict(a,b,true);
        vm.recordLogs();
        require(!reg.consumeVerdict(a.requestId,a.attemptId,h) && vm.getRecordedLogs().length==0);
        bytes32 other=reg.verdictDigest(b);
        vm.expectPartialRevert(I.DigestMismatch.selector);
        reg.consumeVerdict(b.requestId,b.attemptId,other);
        stateCheck(a,h,true);
    }

    function test_1271_V13_retained_PASS() public {
        (I.VerdictReceipt memory a,I.VerdictReceipt memory b)=pair(false);
        bytes32 h=reg.recordVerdict(a,hex"010203");
        conflict(a,b,false);
        require(reg.consumeVerdict(a.requestId,a.attemptId,h));
        stateCheck(a,h,true);
    }

    function test_1271_V11_shared_PASS_first() public {
        (I.VerdictReceipt memory a,I.VerdictReceipt memory b)=pair(true);
        reg.recordVerdict(a,hex"010203");
        conflict(a,b,false);
    }

    function test_1271_V11_shared_FAIL_first() public {
        (I.VerdictReceipt memory a,I.VerdictReceipt memory b)=pair(true);
        reg.recordVerdict(b,hex"010203");
        conflict(b,a,false);
    }

    function test_1271_other_recorded_attempt_after_consumption() public {
        (I.VerdictReceipt memory a,)=pair(false);
        (I.VerdictReceipt memory b,)=F.pass();
        b.evaluator=a.evaluator;
        b.attemptId=keccak256("separate-attempt");
        EvaluatorFixture(a.evaluator).allow(reg.verdictDigest(a),reg.verdictDigest(b));
        bytes32 h=reg.recordVerdict(a,hex"010203");
        bytes32 other=reg.recordVerdict(b,hex"010203");
        require(reg.consumeVerdict(a.requestId,a.attemptId,h));
        vm.expectPartialRevert(I.RequestAlreadyConsumed.selector);
        reg.consumeVerdict(b.requestId,b.attemptId,other);
        stateCheck(a,h,true);
        stateCheck(b,other,false);
    }
}
