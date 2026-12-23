// SPDX-License-Identifier: CC0-1.0
pragma solidity ^0.8.26;

import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import {InvoiceCommitmentTypes as T} from "./InvoiceCommitmentTypes.sol";
import {InvoiceHasher} from "./InvoiceHasher.sol";

// Synthetic base units only. The first call in the block offsets the RPC log numbers.
contract Probe is ERC20 {
    event Marker(uint256 value);

    constructor(address payer) ERC20("Synthetic", "TST") {
        _mint(payer, 10);
    }

    function decimals() public pure override returns (uint8) {
        return 0;
    }

    function priorTransaction() external {
        emit Marker(99);
    }

    function payTwice(address seller) external {
        for (uint256 i = 0; i < 7; ++i) emit Marker(i);
        _transfer(msg.sender, seller, 5);
        _transfer(msg.sender, seller, 5);
    }

    // Only called via eth_call for the hash comparison.
    function hashOf(T.Invoice calldata invoice) external pure returns (bytes32) {
        return InvoiceHasher.hashInvoiceStruct(invoice);
    }
}
