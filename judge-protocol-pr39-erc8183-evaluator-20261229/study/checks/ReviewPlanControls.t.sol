// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "./ReviewFees.t.sol";

/// The amounts below are proposed expectations for an ordinary successful job.
/// All runs use the same underlying evaluator and the same escrow rules.
contract ReviewPlanControls is ReviewJudgePlatform {
    enum Plan {
        Standard,
        WrongSplit,
        RepeatedRecipient,
        OneUnitShort,
        WrongTreasury,
        MissingProvider,
        Reordered
    }
    Plan private choice;

    function _expectedCredits(uint256 id) internal view override returns (Credit[] memory p) {
        p = super._expectedCredits(id);
        if (choice == Plan.WrongSplit) {
            p[0].amount += 1;
            p[1].amount -= 1;
        } else if (choice == Plan.RepeatedRecipient) {
            p[1].recipient = p[0].recipient;
        } else if (choice == Plan.OneUnitShort) {
            p[0].amount -= 1;
        } else if (choice == Plan.WrongTreasury) {
            p[1].recipient = address(0x1234);
        } else if (choice == Plan.MissingProvider) {
            p[0].recipient = address(0x1234);
        } else if (choice == Plan.Reordered) {
            (p[0], p[2]) = (p[2], p[0]);
        }
    }

    function _declined(Plan selected, string memory reason) internal {
        choice = selected;
        (bool ok, bytes memory detail) = address(this).call(abi.encodeCall(this.test_control_aYesPaysTheProvider, ()));
        assertFalse(ok);
        // Foundry wraps its equality assertions in CheatcodeError. Solidity require uses Error.
        bool equality = selected == Plan.WrongSplit || selected == Plan.WrongTreasury;
        bytes4 selector = equality ? bytes4(keccak256("CheatcodeError(string)")) : bytes4(keccak256("Error(string)"));
        assertEq(detail, abi.encodeWithSelector(selector, reason));
    }

    function test_Plan_wrongSplitSameTotal() public {
        _declined(Plan.WrongSplit, "wrong payout for declared recipient: 970000 != 970001");
    }

    function test_Plan_duplicateRecipient() public {
        _declined(Plan.RepeatedRecipient, "combine credits for the same payee");
    }

    function test_Plan_short() public {
        _declined(Plan.OneUnitShort, "incomplete payout plan");
    }

    function test_Plan_wrongRecipientSameTotal() public {
        _declined(Plan.WrongTreasury, "wrong payout for declared recipient: 0 != 20000");
    }

    function test_Plan_missingProvider() public {
        _declined(Plan.MissingProvider, "incomplete payout plan");
    }

    function test_Plan_positiveInitialBalances() public {
        usdc.mint(provider, 121);
        usdc.mint(escrow.platformTreasury(), 232);
        usdc.mint(_evaluator(), 343);
        test_control_aYesPaysTheProvider();
        assertEq(usdc.balanceOf(provider), 970121);
        assertEq(usdc.balanceOf(escrow.platformTreasury()), 20232);
        assertEq(usdc.balanceOf(_evaluator()), 10343);
    }

    function test_Plan_recipientOrder() public {
        choice = Plan.Reordered;
        test_control_aYesPaysTheProvider();
    }
}
