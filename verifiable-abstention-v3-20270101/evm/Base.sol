// SPDX-License-Identifier: CC0-1.0
pragma solidity 0.8.24;
import {IVerifiableAbstention as I} from "../contracts/IVerifiableAbstention.sol";
import {ReferenceVerdictRegistry as Registry} from "../contracts/ReferenceVerdictRegistry.sol";

interface TestVm {
    struct Log {bytes32[] topics; bytes data; address emitter;}
    function chainId(uint256) external;
    function warp(uint256) external;
    function prank(address) external;
    function setNonce(address,uint64) external;
    function recordLogs() external;
    function getRecordedLogs() external returns(Log[] memory);
    function expectPartialRevert(bytes4 selector) external;
}

abstract contract LocalRegistry {
    TestVm internal constant vm = TestVm(address(uint160(uint256(keccak256("hevm cheat code")))));
    Registry internal reg;
    function setUp() public {
        // Reproduce the published EIP-712 domain entirely in memory. No fork, RPC or transaction.
        vm.chainId(8453);
        address creator = 0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266;
        vm.setNonce(creator,1);
        vm.prank(creator);
        reg = new Registry(true);
        require(address(reg)==0xe7f1725E7734CE288F8367e1Bb143E90bb3F0512, "fixture address");
        require(reg.domainSeparator()==0xe1e2132722488db39ffae7aea47d6805767d3f8fe0d17f8c9985510fb2503959,
                "fixture domain");
    }
    function stateCheck(I.VerdictReceipt memory r, bytes32 expected, bool used) internal view {
        (I.VerdictReceipt memory got,bytes32 h,bool consumed)=reg.getVerdict(r.requestId,r.attemptId);
        require(h==expected && consumed==used && keccak256(abi.encode(got))==keccak256(abi.encode(r)),"stored state");
    }
    function consumptionLog(I.VerdictReceipt memory r, bytes32 h, address actor) internal {
        TestVm.Log[] memory entries=vm.getRecordedLogs();
        require(entries.length==1,"one consumption log");
        TestVm.Log memory e=entries[0];
        require(e.emitter==address(reg) && e.topics.length==4 &&
            e.topics[0]==keccak256("VerdictConsumed(bytes32,bytes32,bytes32,bytes32,address)") &&
            e.topics[1]==r.requestId && e.topics[2]==r.attemptId && e.topics[3]==r.subjectId &&
            keccak256(e.data)==keccak256(abi.encode(h,actor)), "consumption fields");
    }
}

// Runs once per vector with a fresh registry. No context signer substitution.
// The raw ABI payload also covers V41, whose enum value cannot inhabit a Solidity struct.
abstract contract RawFixture is LocalRegistry {
    function probe(bytes memory encoded, bytes32 expected, bool invalidEnum, uint8 projection) internal view {
        (bool ok,bytes memory reply)=address(reg).staticcall(
            bytes.concat(I.verdictDigest.selector,encoded));
        if (invalidEnum) require(!ok && reply.length==0,"digest enum decoding");
        else require(ok && abi.decode(reply,(bytes32))==expected,"registry digest");
        if (projection!=0) {
            // This read-only view does not check signatures or store anything.
            (ok,reply)=address(reg).staticcall(bytes.concat(I.isActionable.selector,encoded));
            require(ok,"view");
            (bool ready,,)=abi.decode(reply,(bool,uint8,uint8));
            require(ready==(projection==2),"disclosure-only view");
        }
    }
    function record(bytes memory encoded, bytes32 expected, bool invalidEnum, bytes4 err,
                    bytes32 req, bytes32 att) internal {
        vm.recordLogs();
        (bool ok,bytes memory reply)=address(reg).call(bytes.concat(I.recordVerdict.selector,encoded));
        TestVm.Log[] memory logs=vm.getRecordedLogs();
        if (invalidEnum || err!=0) {
            require(!ok && logs.length==0,"rejection");
            if (invalidEnum) require(reply.length==0,"record enum decoding");
            else require(bytes4(reply)==err,"record error selector");
            vm.expectPartialRevert(I.VerdictNotFound.selector);
            reg.getVerdict(req,att);
        } else {
            require(ok && abi.decode(reply,(bytes32))==expected && logs.length==1,"accepted record");
            (,bytes32 h,bool used)=reg.getVerdict(req,att);
            require(h==expected && !used,"record readback");
        }
    }
}
