// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

// Review fixtures for Judge Protocol PR 39, for use in Foundry only.
// The profile and its input builders come from the unmodified pinned checkout.
import "./EvaluatorProfile.t.sol";

/// The production JudgeEvaluator with the reference escrow and configurable fees.
abstract contract ReviewJudgeFees is JudgeProfile {
    function rates() internal pure virtual returns (uint256 platform, uint256 evaluator);

    function _setUpTarget() internal override returns (bool) {
        _deployEscrow();
        (uint256 p, uint256 e) = rates();
        escrow.setPlatformFee(p, makeAddr("treasury"));
        escrow.setEvaluatorFee(e);
        address[] memory signers = new address[](1);
        signers[0] = vm.addr(SIGNER_KEY);
        judge = new JudgeEvaluator(address(escrow), makeAddr("guardian"), signers);
        return true;
    }

    function test_Review_distribution() public {
        uint256 id = _delivered();
        _yes(id);
        assertEq(_status(id), uint8(AgenticCommerce.JobStatus.Completed));
        (uint256 p, uint256 e) = rates();
        uint256 platformAmount = BUDGET * p / 10000;
        uint256 evaluatorAmount = BUDGET * e / 10000;
        assertEq(usdc.balanceOf(provider), BUDGET - platformAmount - evaluatorAmount);
        assertEq(usdc.balanceOf(escrow.platformTreasury()), platformAmount);
        assertEq(usdc.balanceOf(_evaluator()), evaluatorAmount);
        assertEq(usdc.balanceOf(address(escrow)), 0);
        assertEq(usdc.balanceOf(client), 0);
        emit log_named_uint("provider", usdc.balanceOf(provider));
        emit log_named_uint("platform", usdc.balanceOf(escrow.platformTreasury()));
        emit log_named_uint("evaluator", usdc.balanceOf(_evaluator()));
        if (evaluatorAmount > 0) _collectFee();
        assertEq(usdc.balanceOf(makeAddr("judge-treasury")), evaluatorAmount);
        assertEq(usdc.balanceOf(_evaluator()), 0);
        emit log_named_uint("collector", usdc.balanceOf(makeAddr("judge-treasury")));
    }
}

contract ReviewJudgeStandard is ReviewJudgeFees {
    function rates() internal pure override returns (uint256, uint256) {
        return (0, 100);
    }
}

contract ReviewJudgePlatform is ReviewJudgeFees {
    function rates() internal pure override returns (uint256, uint256) {
        return (200, 100);
    }
}

contract ReviewJudgePlatformOnly is ReviewJudgeFees {
    function rates() internal pure override returns (uint256, uint256) {
        return (200, 0);
    }
}

contract ReviewJudgeNoFees is ReviewJudgeFees {
    function rates() internal pure override returns (uint256, uint256) {
        return (0, 0);
    }
}

/// A local role-based evaluator. Both modes use exactly the same job and rules.
/// The sole switch is whether delivery of the fee to its payee happens now or later.
contract ReviewFeeRoute {
    AgenticCommerce private immutable core;
    MockUSDC private immutable token;
    address private immutable reviewer;
    address private immutable payee;
    bool private immutable immediate;
    mapping(uint256 => bytes32) private terms;

    constructor(AgenticCommerce c, MockUSDC t, address r, address p, bool autoRoute) {
        core = c;
        token = t;
        reviewer = r;
        payee = p;
        immediate = autoRoute;
    }

    function agree(uint256 id, bytes32 term) external {
        AgenticCommerce.Job memory job = core.getJob(id);
        require(msg.sender == job.client && job.status == AgenticCommerce.JobStatus.Open);
        terms[id] = term;
    }

    function decide(uint256 id, bytes32 term, bool yes) external {
        AgenticCommerce.Job memory job = core.getJob(id);
        require(msg.sender == reviewer && terms[id] == term);
        require(job.status == AgenticCommerce.JobStatus.Submitted && block.timestamp < job.expiredAt);
        if (yes) {
            core.complete(id, bytes32(0), "");
            if (immediate) collect();
        } else {
            core.reject(id, bytes32(0), "");
        }
    }

    function collect() public {
        require(token.transfer(payee, token.balanceOf(address(this))));
    }
}

abstract contract ReviewRouting is ERC8183EvaluatorProfile {
    ReviewFeeRoute internal route;
    address internal reviewer = makeAddr("reviewer");
    address internal payee = makeAddr("fee-recipient");
    bytes32 internal constant TERM = keccak256("fixed");
    function direct() internal pure virtual returns (bool);

    function _setUpTarget() internal override returns (bool) {
        _deployEscrow();
        route = new ReviewFeeRoute(escrow, usdc, reviewer, payee, direct());
        return true;
    }

    function _evaluator() internal view override returns (address) {
        return address(route);
    }

    function _agree(uint256 id) internal override {
        vm.prank(client);
        route.agree(id, TERM);
    }

    function _answer(uint256 id, bool yes, address actor) private {
        vm.prank(actor);
        try route.decide(id, TERM, yes) {} catch {}
    }

    function _yes(uint256 id) internal override {
        _answer(id, true, reviewer);
    }

    function _no(uint256 id) internal override {
        _answer(id, false, reviewer);
    }

    function _forgedYes(uint256 id) internal override {
        _answer(id, true, stranger);
    }

    function _moveTheBar(uint256 id) internal override {
        vm.prank(client);
        try route.agree(id, keccak256("revision")) {} catch {}
    }

    function _collectFee() internal override {
        if (!direct()) route.collect();
    }

    function test_Review_distribution() public {
        uint256 id = _delivered();
        _yes(id);
        assertEq(_status(id), uint8(AgenticCommerce.JobStatus.Completed));
        assertEq(usdc.balanceOf(provider), 990000);
        assertEq(usdc.balanceOf(client), 0);
        assertEq(usdc.balanceOf(address(escrow)), 0);
        assertEq(usdc.balanceOf(escrow.platformTreasury()), 0);
        assertEq(usdc.balanceOf(_evaluator()), direct() ? 0 : 10000);
        assertEq(usdc.balanceOf(payee), direct() ? 10000 : 0);
        emit log_named_uint("provider", usdc.balanceOf(provider));
        emit log_named_uint("platform", usdc.balanceOf(escrow.platformTreasury()));
        emit log_named_uint("evaluator", usdc.balanceOf(_evaluator()));
        emit log_named_uint("immediate", usdc.balanceOf(payee));
        _collectFee();
        assertEq(usdc.balanceOf(_evaluator()), 0);
        assertEq(usdc.balanceOf(payee), 10000);
        emit log_named_uint("collector", usdc.balanceOf(payee));
    }
}

contract ReviewDeferred is ReviewRouting {
    function direct() internal pure override returns (bool) {
        return false;
    }
}

contract ReviewImmediate is ReviewRouting {
    function direct() internal pure override returns (bool) {
        return true;
    }
}
