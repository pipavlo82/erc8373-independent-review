// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "./EvaluatorProfile.t.sol";

/// Same upstream job and verdict builders, independent outcome and event assertions.
abstract contract ReviewDates is EvaluatorProfileJudge {
    function platformBP() internal pure virtual returns (uint256);

    function _events(uint256 id, uint8 finalState) private {
        Vm.Log[] memory logs = vm.getRecordedLogs();
        bytes32 complete = keccak256("JobCompleted(uint256,address,bytes32)");
        bytes32 reject = keccak256("JobRejected(uint256,address,bytes32)");
        bytes32 expire = keccak256("JobExpired(uint256)");
        bytes32 expected = finalState == 3 ? complete : (finalState == 4 ? reject : expire);
        uint256 terminalCount;
        uint256 accepted;
        for (uint256 i = 0; i < logs.length; i++) {
            Vm.Log memory record = logs[i];
            if (record.topics.length < 2 || record.topics[1] != bytes32(id)) continue;
            bytes32 eventId = record.topics[0];
            if (record.emitter == address(escrow) && (eventId == complete || eventId == reject || eventId == expire)) {
                terminalCount++;
                assertEq(eventId, expected);
                if (eventId != expire) assertEq(record.topics[2], bytes32(uint256(uint160(address(judge)))));
                emit log_named_string(
                    "terminal",
                    eventId == complete ? "JobCompleted" : (eventId == reject ? "JobRejected" : "JobExpired")
                );
            }
            if (
                record.emitter == address(judge)
                    && eventId == keccak256("VerdictSubmitted(uint256,bool,uint8,bytes32,bytes32,bytes32,address)")
            ) {
                accepted++;
                assertEq(record.topics[2], bytes32(uint256(finalState == 3 ? 1 : 0)));
            }
        }
        assertEq(terminalCount, 1);
        assertEq(accepted, finalState == 5 ? 0 : 1);
        assertEq(judge.verdictCount(), accepted);
        emit log_named_uint("accepted", accepted);
    }

    function _observe(bool yes, uint256 tick, bool refundFirst) internal {
        uint256 bp = platformBP();
        if (bp != 0) escrow.setPlatformFee(bp, makeAddr("treasury"));
        uint256 id = _delivered();
        uint256 cutoff = escrow.getJob(id).expiredAt;
        vm.warp(cutoff - 1 + tick);
        vm.recordLogs();
        if (refundFirst) _tryRefund(id);
        if (yes) _yes(id);
        else _no(id);
        uint8 interim = _status(id);
        if (tick != 0 && !refundFirst) {
            assertEq(interim, uint8(AgenticCommerce.JobStatus.Submitted));
            assertEq(usdc.balanceOf(address(escrow)), BUDGET);
            _tryRefund(id);
        }
        uint8 finalState = tick == 0
            ? (yes ? uint8(AgenticCommerce.JobStatus.Completed) : uint8(AgenticCommerce.JobStatus.Rejected))
            : uint8(AgenticCommerce.JobStatus.Expired);
        assertEq(_status(id), finalState);
        _events(id, finalState);
        bool paid = tick == 0 && yes;
        uint256 fee = paid ? BUDGET * bp / 10000 : 0;
        assertEq(usdc.balanceOf(address(escrow)), 0);
        assertEq(usdc.balanceOf(client), paid ? 0 : BUDGET);
        assertEq(usdc.balanceOf(provider), paid ? 990000 - fee : 0);
        assertEq(usdc.balanceOf(address(judge)), paid ? 10000 : 0);
        assertEq(usdc.balanceOf(escrow.platformTreasury()), fee);
        emit log_named_uint("interim", interim);
        emit log_named_uint("final", _status(id));
        emit log_named_uint("client", usdc.balanceOf(client));
        emit log_named_uint("provider", usdc.balanceOf(provider));
        emit log_named_uint("evaluator", usdc.balanceOf(address(judge)));
        emit log_named_uint("treasury", usdc.balanceOf(escrow.platformTreasury()));
        emit log_named_uint("escrow", usdc.balanceOf(address(escrow)));
    }

    function test_Record_Yes_Before_DecisionFirst() public {
        _observe(true, 0, false);
    }

    function test_Record_Yes_At_DecisionFirst() public {
        _observe(true, 1, false);
    }

    function test_Record_Yes_At_RefundFirst() public {
        _observe(true, 1, true);
    }

    function test_Record_Yes_After_DecisionFirst() public {
        _observe(true, 2, false);
    }

    function test_Record_Yes_After_RefundFirst() public {
        _observe(true, 2, true);
    }

    function test_Record_No_Before_DecisionFirst() public {
        _observe(false, 0, false);
    }

    function test_Record_No_At_DecisionFirst() public {
        _observe(false, 1, false);
    }

    function test_Record_No_At_RefundFirst() public {
        _observe(false, 1, true);
    }

    function test_Record_No_After_DecisionFirst() public {
        _observe(false, 2, false);
    }

    function test_Record_No_After_RefundFirst() public {
        _observe(false, 2, true);
    }
}

contract ReviewDatesStandard is ReviewDates {
    function platformBP() internal pure override returns (uint256) {
        return 0;
    }
}

contract ReviewDatesPlatform is ReviewDates {
    function platformBP() internal pure override returns (uint256) {
        return 200;
    }
}
