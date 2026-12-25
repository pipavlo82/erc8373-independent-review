    function compareBoth(bool passFirst, bool consumeFirst) internal {
        I.VerdictReceipt memory p = originalPass();
        I.VerdictReceipt memory f = otherCriteria();
        I.VerdictReceipt memory one = passFirst ? p : f;
        I.VerdictReceipt memory two = passFirst ? f : p;
        require(one.requestId == two.requestId && one.attemptId == two.attemptId);
        require(one.criteriaHash != two.criteriaHash && one.evaluator == two.evaluator);
        bytes32 d = put(one);
        bytes memory s = signFor(reg, two);
        if (consumeFirst) require(reg.consumeVerdict(one.requestId, one.attemptId, d));
        rejected(two, s, I.AttemptConflict.selector);
        current(one, d, consumeFirst);
        refused(two, reg.verdictDigest(two), I.DigestMismatch.selector);
        if (consumeFirst) require(!reg.consumeVerdict(one.requestId, one.attemptId, d));
        else if (passFirst) require(reg.consumeVerdict(one.requestId, one.attemptId, d));
        else refused(one, d, I.VerdictNotActionable.selector);
        current(one, d, passFirst);
    }

    function testV11PassThenFail() public { compareBoth(true, false); }
    function testV11FailThenPass() public { compareBoth(false, false); }
    function testV11AfterConsume() public { compareBoth(true, true); }

    function testV11NewAttemptBeforeConsume() public {
        I.VerdictReceipt memory p = originalPass();
        I.VerdictReceipt memory f = otherCriteria();
        bytes32 pd = put(p);
        f.attemptId = bytes32(uint256(7001));
        bytes32 fd = put(f);
        current(p, pd, false);
        current(f, fd, false);
        refused(f, fd, I.VerdictNotActionable.selector);
        require(reg.consumeVerdict(p.requestId, p.attemptId, pd));
        current(p, pd, true);
        current(f, fd, false);
    }

    function testV11IsolatedOriginalDigests() public view {
        require(reg.verdictDigest(originalPass()) == originalPassDigest());
        require(reg.verdictDigest(otherCriteria()) == otherDigest());
        require(originalPassDigest() != otherDigest());
    }

    function testZeroCriteria() public {
        I.VerdictReceipt memory r = fixedPass();
        r.criteriaHash = bytes32(0);
        rejected(r, fixedSignature(), I.InvalidBinding.selector);
        r.verdict = I.Verdict.FAIL;
        rejected(r, fixedSignature(), I.InvalidBinding.selector);
        r.verdict = I.Verdict.ABSTAIN;
        rejected(r, fixedSignature(), I.InvalidBinding.selector);
        r.verdict = I.Verdict.UNKNOWN;
        r.reasonCode = 4;
        r.escalationURI = "https://review.example.org/case/job-437";
        bytes32 d = put(r);
        current(r, d, false);
        refused(r, d, I.VerdictNotActionable.selector);
        r.attemptId = bytes32(uint256(702));
        r.verdict = I.Verdict.HOLD;
        r.reasonCode = 12;
        r.reviewDeadline = r.observedAt + 1;
        d = put(r);
        current(r, d, false);
        refused(r, d, I.VerdictNotActionable.selector);
    }
