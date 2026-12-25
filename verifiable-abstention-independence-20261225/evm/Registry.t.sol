// SPDX-License-Identifier: CC0-1.0
pragma solidity 0.8.24;

import {IVerifiableAbstention as I} from "../src/IVerifiableAbstention.sol";
import {ReferenceVerdictRegistry as Registry} from "../src/ReferenceVerdictRegistry.sol";
import {Fixtures} from "../src/Fixtures.sol";

interface Vm {
    struct Log { bytes32[] topics; bytes data; address emitter; }
    function setNonce(address account, uint64 newNonce) external;
    function prank(address sender) external;
    function chainId(uint256 id) external;
    function warp(uint256 timestamp) external;
    function addr(uint256 key) external pure returns (address);
    function sign(uint256 key, bytes32 digest) external pure returns (uint8, bytes32, bytes32);
    function recordLogs() external;
    function getRecordedLogs() external returns (Log[] memory);
}

// A test double for the ERC-1271 return-value convention only.
contract TestWallet {
    bytes32 public accepted;
    bool public shouldRevert;

    function set(bytes32 d, bool fail) external { accepted = d; shouldRevert = fail; }
    function isValidSignature(bytes32 d, bytes memory sig) external view returns (bytes4) {
        require(!shouldRevert);
        return d == accepted && keccak256(sig) == keccak256(hex"1234")
            ? bytes4(0x1626ba7e) : bytes4(0xffffffff);
    }
}

contract RegistryTest is Fixtures {
    Vm internal constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    Registry internal reg;
    // Public lab identity for freshly signed registry controls only. No user keys.
    uint256 internal constant LAB = uint256(keccak256("V01 local test only. Never fund."));

    function setUp() public {
        vm.chainId(8453);
        vm.warp(1798023600);
        // Local CREATE from an impersonated public address at nonce 1 reproduces
        // V01's verifyingContract without patching deployed code or storage.
        address localCreator = 0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266;
        vm.setNonce(localCreator, 1);
        vm.prank(localCreator);
        reg = new Registry(true);
        require(address(reg) == domainAddress(), "wrong fixture domain");
        require(reg.domainSeparator() == separator(), "domain separator");
        require(reg.verdictDigest(fixedPass()) == fixedDigest(), "signed receipt digest");
    }

    function signFor(Registry target, I.VerdictReceipt memory r) internal returns (bytes memory) {
        r.evaluator = vm.addr(LAB);
        (uint8 v, bytes32 a, bytes32 b) = vm.sign(LAB, target.verdictDigest(r));
        return abi.encodePacked(a, b, v);
    }

    function put(I.VerdictReceipt memory r) internal returns (bytes32) {
        bytes memory s = signFor(reg, r);
        return reg.recordVerdict(r, s);
    }

    function rejected(I.VerdictReceipt memory r, bytes memory s, bytes4 code) internal {
        vm.recordLogs();
        (bool ok, bytes memory err) = address(reg).call(abi.encodeCall(reg.recordVerdict, (r, s)));
        require(!ok && bytes4(err) == code, "wrong record rejection");
        require(vm.getRecordedLogs().length == 0, "unexpected record event");
    }

    function refused(I.VerdictReceipt memory r, bytes32 d, bytes4 code) internal {
        vm.recordLogs();
        (bool ok, bytes memory err) = address(reg).call(
            abi.encodeCall(reg.consumeVerdict, (r.requestId, r.attemptId, d))
        );
        require(!ok && bytes4(err) == code, "wrong consume refusal");
        require(vm.getRecordedLogs().length == 0, "unexpected consume event");
    }

    function current(I.VerdictReceipt memory r, bytes32 d, bool used) internal view {
        (I.VerdictReceipt memory s, bytes32 saved, bool consumed) =
            reg.getVerdict(r.requestId, r.attemptId);
        require(saved == d && consumed == used, "unexpected state");
        require(keccak256(abi.encode(s)) == keccak256(abi.encode(r)), "stored message changed");
    }

    function eventOnly(bytes32 expected) internal {
        Vm.Log[] memory logs = vm.getRecordedLogs();
        require(logs.length == 1 && logs[0].emitter == address(reg), "event count");
        require(logs[0].topics[0] == expected, "wrong event");
    }

    function testAllSourceDigests() public view { checkAll(reg); }

    function testExactPairRegistryOnly() public {
        I.VerdictReceipt memory r = fixedPass();
        vm.recordLogs();
        bytes32 d = reg.recordVerdict(r, fixedSignature());
        eventOnly(I.VerdictRecorded.selector);
        current(r, d, false);
        (bool yes, uint8 verdict, uint8 reason) = reg.isActionable(r);
        require(yes && verdict == 1 && reason == 1, "registry gate");
        vm.recordLogs();
        require(reg.consumeVerdict(r.requestId, r.attemptId, d), "first consume");
        eventOnly(I.VerdictConsumed.selector);
        current(r, d, true);
        vm.recordLogs();
        require(reg.recordVerdict(r, fixedSignature()) == d, "duplicate digest");
        require(!reg.consumeVerdict(r.requestId, r.attemptId, d), "duplicate consume");
        require(vm.getRecordedLogs().length == 0, "duplicate event");
        current(r, d, true);
    }

    function window(uint256 t, bool yes, uint8 v, uint8 reason) internal {
        I.VerdictReceipt memory r = fixedPass();
        vm.warp(t);
        bytes32 d = reg.recordVerdict(r, fixedSignature());
        (bool actual, uint8 code, uint8 why) = reg.isActionable(r);
        require(yes == actual && code == v && reason == why, "clock result");
        if (yes) require(reg.consumeVerdict(r.requestId, r.attemptId, d));
        else refused(r, d, I.VerdictNotActionable.selector);
        current(r, d, yes);
    }

    function testBeforeStart() public { window(1798023479, false, 3, 6); }
    function testAtStart() public { window(1798023480, true, 1, 1); }
    function testLastSecond() public { window(1798024199, true, 1, 1); }
    function testAtExpiry() public { window(1798024200, false, 4, 7); }

    function testWrongSignerAndSignatureFormat() public {
        I.VerdictReceipt memory r = fixedPass();
        bytes memory s = fixedSignature();
        r.evaluator = vm.addr(LAB);
        rejected(r, s, I.InvalidSignature.selector);
        r = fixedPass();
        rejected(r, hex"", I.InvalidSignature.selector);
        rejected(r, new bytes(64), I.InvalidSignature.selector);
        s[64] = 0xff;
        rejected(r, s, I.InvalidSignature.selector);
        // A malformed high-s input, not an alternative valid signature.
        rejected(r, abi.encodePacked(bytes32(uint256(1)), bytes32(type(uint256).max), uint8(27)),
                 I.InvalidSignature.selector);
        require(reg.recordVerdict(r, fixedSignature()) == fixedDigest());
    }

    function testWrongSignerSameDigest() public {
        I.VerdictReceipt memory r = fixedPass();
        (uint8 v, bytes32 a, bytes32 b) = vm.sign(LAB, reg.verdictDigest(r));
        rejected(r, abi.encodePacked(a, b, v), I.InvalidSignature.selector);
        require(reg.recordVerdict(r, fixedSignature()) == fixedDigest());
    }

    function testContractWallet() public {
        I.VerdictReceipt memory r = fixedPass();
        TestWallet w = new TestWallet();
        r.evaluator = address(w);
        bytes32 d = reg.verdictDigest(r);
        w.set(d, false);
        rejected(r, hex"ff", I.InvalidSignature.selector);
        w.set(d, true);
        rejected(r, hex"1234", I.InvalidSignature.selector);
        w.set(d, false);
        require(reg.recordVerdict(r, hex"1234") == d);
        current(r, d, false);
    }

    function testSelfReportPolicy() public {
        I.VerdictReceipt memory r = fixedPass();
        r.independence = I.Independence.SELF_REPORTED;
        bytes32 d = put(r);
        refused(r, d, I.VerdictNotActionable.selector);
        Registry loose = new Registry(false);
        bytes memory s = signFor(loose, r);
        bytes32 alt = loose.recordVerdict(r, s);
        require(alt != d && loose.consumeVerdict(r.requestId, r.attemptId, alt));
    }

    function testConsumedDifferentAttempt() public {
        I.VerdictReceipt memory r = fixedPass();
        bytes32 d = put(r);
        I.VerdictReceipt memory next = fixedPass();
        next.attemptId = bytes32(uint256(901));
        bytes32 fresh = put(next);
        require(reg.consumeVerdict(r.requestId, r.attemptId, d));
        refused(next, fresh, I.RequestAlreadyConsumed.selector);
        refused(r, fresh, I.DigestMismatch.selector);
        next.attemptId = bytes32(uint256(902));
        bytes memory sig = signFor(reg, next);
        rejected(next, sig, I.RequestAlreadyConsumed.selector);
        current(r, d, true);
    }

    function testStructuralChecks() public {
        I.VerdictReceipt memory r = fixedPass();
        r.targetContract = address(0);
        rejected(r, fixedSignature(), I.InvalidBinding.selector);
        r = fixedPass();
        r.evaluator = address(0);
        rejected(r, fixedSignature(), I.InvalidEvaluator.selector);
        r = fixedPass();
        r.evidenceRoot = bytes32(0);
        rejected(r, fixedSignature(), I.EvidenceRequired.selector);
        r = fixedPass();
        r.deliverableHash = bytes32(0);
        rejected(r, fixedSignature(), I.InvalidBinding.selector);
        r = fixedPass();
        r.independence = I.Independence.UNSPECIFIED;
        rejected(r, fixedSignature(), I.InvalidIndependence.selector);
        r = fixedPass();
        r.evaluator = r.client;
        rejected(r, fixedSignature(), I.InvalidIndependence.selector);
        r = fixedPass();
        r.reviewDeadline = r.observedAt;
        rejected(r, fixedSignature(), I.InvalidFreshness.selector);
        r = fixedPass();
        r.validUntil = r.observedAt;
        rejected(r, fixedSignature(), I.InvalidFreshness.selector);
    }


    // The signed object and stored digest stay fixed across every clock change.
    function testRecheckAtUse() public {
        I.VerdictReceipt memory r = fixedPass();
        bytes32 d = reg.recordVerdict(r, fixedSignature());
        (bool yes,,) = reg.isActionable(r);
        require(yes);
        vm.warp(r.validUntil);
        (bool stillYes, uint8 code, uint8 why) = reg.isActionable(r);
        require(!stillYes && code == 4 && why == 7);
        refused(r, d, I.VerdictNotActionable.selector);
        current(r, d, false);
    }

    function testExactRetryAfterExpiry() public {
        I.VerdictReceipt memory r = fixedPass();
        bytes32 d = reg.recordVerdict(r, fixedSignature());
        require(reg.consumeVerdict(r.requestId, r.attemptId, d));
        vm.warp(r.validUntil);
        vm.recordLogs();
        require(!reg.consumeVerdict(r.requestId, r.attemptId, d));
        require(vm.getRecordedLogs().length == 0);
        current(r, d, true);
    }

    function testWindowShape() public {
        I.VerdictReceipt memory r = fixedPass();
        r.validUntil = 0;
        bytes memory s = signFor(reg, r);
        rejected(r, s, I.InvalidFreshness.selector);
        r.verdict = I.Verdict.FAIL;
        r.reasonCode = 2;
        r.validUntil = r.observedAt;
        s = signFor(reg, r);
        rejected(r, s, I.InvalidFreshness.selector);
        r.validUntil = 0;
        bytes32 d = put(r);
        current(r, d, false);
        refused(r, d, I.VerdictNotActionable.selector);
    }

    // VERSION_TWO
}
