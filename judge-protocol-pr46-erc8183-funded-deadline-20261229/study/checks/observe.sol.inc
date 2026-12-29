    // Test-only observer for the two documented Funded calls. No calls leave the local EVM.
    struct PairStart46 {
        uint256 jobId;
        uint256 deadline;
        uint256 clientBalance;
        uint256 providerBalance;
        uint256 escrowBalance;
    }

    function _balance46(PairStart46 memory p) internal view returns (string memory) {
        // Signed deltas from the funded state, not whole account balances.
        return string.concat(
            vm.toString(int256(_bal(client)) - int256(p.clientBalance)), ",",
            vm.toString(int256(_bal(provider)) - int256(p.providerBalance)), ",",
            vm.toString(int256(_bal(_escrow())) - int256(p.escrowBalance))
        );
    }

    function _action46(uint256 id, bool doReject) internal returns (bool ok) {
        if (doReject) (ok,) = _call(evaluator, _rejectData(id, REASON));
        else (ok,) = _call(client, _claimRefundData(id));
    }

    function _leg46(PairStart46 memory p, uint256 tick, bool rejectFirst) internal {
        uint256 snap = vm.snapshotState();
        vm.warp(tick);
        require(_status(p.jobId) == Status.Funded, "starting status");
        bool first = _action46(p.jobId, rejectFirst);
        string memory middle = string.concat(
            first ? "1," : "0,", vm.toString(uint256(_status(p.jobId))), ",", _balance46(p)
        );
        bool second = _action46(p.jobId, !rejectFirst);
        string memory last = string.concat(
            second ? "1," : "0,", vm.toString(uint256(_status(p.jobId))), ",", _balance46(p)
        );
        emit log(string.concat(
            "ROW46,", vm.toString(block.chainid), ",", vm.toString(block.number), ",",
            vm.toString(p.jobId), ",", vm.toString(p.deadline), ",", vm.toString(tick), ",",
            rejectFirst ? "reject," : "claimRefund,", middle, ",", last
        ));
        require(vm.revertToState(snap), "restore funded job");
        require(_status(p.jobId) == Status.Funded, "restored status");
        require(_bal(client) == p.clientBalance && _bal(provider) == p.providerBalance
            && _bal(_escrow()) == p.escrowBalance, "restored balances");
    }

    function test_Review46_recordBothOrders() public conformance {
        uint256 id = _funded();
        require(_job(id).budget == BUDGET, "bad starting budget");
        PairStart46 memory p = PairStart46(
            id, _job(id).expiredAt, _bal(client), _bal(provider), _bal(_escrow())
        );
        for (uint256 i = 0; i != 3; ++i) {
            _leg46(p, p.deadline - 1 + i, true);
            _leg46(p, p.deadline - 1 + i, false);
        }
    }
