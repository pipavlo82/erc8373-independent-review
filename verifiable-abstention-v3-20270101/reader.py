"""A small, fixture-scoped ERC-XXXX reader. No expected labels enter its API."""
from sources import check
from typed import encode, digest, signature, RECEIPT, attest

VERDICTS = ("NONE", "PASS", "FAIL", "UNKNOWN", "STALE", "ABSTAIN", "HOLD")
REASONS = ("NONE", "OK", "MISMATCH", "INVALID_EVIDENCE", "EVIDENCE_MISSING",
           "EVIDENCE_UNREADABLE", "NOT_YET_OBSERVED", "EXPIRED", "NEWER_OBSERVATION_REQUIRED",
           "CONFLICT_OF_INTEREST", "OUT_OF_SCOPE", "POLICY_DENIED", "AWAITING_REVIEW",
           "CHALLENGE_WINDOW", "AWAITING_OBSERVATION", "INDEPENDENCE_REQUIRED", "OBSERVATION_NOT_FINAL")


def distinct(r):
    e = r["evaluator"].lower()
    return bool(int(e, 16)) and e not in (r["client"].lower(), r["provider"].lower())


def structural_error(r):
    v, i, f = r["verdict"], r["independence"], r["observationFinality"]
    start, stop = r["observedAt"], r["validUntil"]
    if not int(r["evaluator"], 16):
        return "InvalidEvaluator"
    if v not in range(1, 7):
        return "InvalidVerdict"
    if not int(r["targetContract"], 16) or (v == 1 and not int(r["deliverableHash"], 16)):
        return "InvalidBinding"
    if v in (1, 2, 5) and not int(r["criteriaHash"], 16):
        return "InvalidBinding"
    if v in (1, 2) and not int(r["evidenceRoot"], 16):
        return "EvidenceRequired"
    if f not in (0, 1, 2) or (v in (1, 2) and (not int(r["evidenceRuleHash"], 16) or not f)):
        return "InvalidBinding"
    if (stop or v == 1) and stop <= start:
        return "InvalidFreshness"
    if r["reviewDeadline"] and r["reviewDeadline"] <= start:
        return "InvalidFreshness"
    if i not in (0, 1, 2) or (not distinct(r) and i != 1) or (v == 1 and i == 0):
        return "InvalidIndependence"
    return None


def binding(domain, r, c):
    if c["expectedChainId"] != domain["chainId"]:
        return "DomainChainMismatch", "chainId"
    for k in ("targetContract", "subjectId", "deliverableHash", "criteriaHash", "evidenceRuleHash"):
        val = c.get("expected" + k[0].upper() + k[1:])
        if val is None or (k == "criteriaHash" and r["verdict"] in (3, 4, 6) and not int(r[k], 16)):
            continue
        if val.lower() != r[k].lower():
            return "BindingMismatch", k
    return None, None


def call(r, stored, requested, consumed, actionable):
    """Stored digest check precedes exact retry. This is a trace model."""
    given = dict(requestId=r["requestId"], attemptId=r["attemptId"], digest=requested)
    error = None
    if requested != stored:
        error = "DigestMismatch"
    elif not consumed and not actionable:
        error = "VerdictNotActionable"
    first = not consumed and error is None
    return dict(input=given, firstConsumption=first, consumed=consumed or first,
                secondExecution=False, error=error)


def conflict(out, r, c, records, domain):
    state = c["state"]
    prev_id = state["storedDigest"]
    prev = records[prev_id]
    check(all(r[k] == prev[k] for k in ("requestId", "attemptId")), "stored attempt identity")
    before, _ = read_receipt(domain, prev, {**c, "signer": prev["evaluator"],
                             "state": {"stored": False, "consumed": False}},
                             None, {}, fixture=True)
    used = state["consumed"]
    old = dict(digest=prev_id, verdict=VERDICTS[prev["verdict"]],
               effectiveVerdict=before["effectiveVerdict"], consumed=used,
               actionable=not used and before["actionAllowed"])
    out.update(incomingVerdict=VERDICTS[r["verdict"]], incomingDisposition="REJECT",
               retainedRecord=old, consumerRecognizedConflict=False,
               recordResult=dict(error="AttemptConflict", existingDigest=prev_id,
                                 storedDigestUnchanged=True, newEvent=False))
    cached = call(prev, prev_id, prev_id, used, old["actionable"])
    if used:
        out["consumeCalls"] = [cached, call(r, prev_id, out["digest"], used, False)]
    else:
        out["retainedConsumeResult"] = cached


def read_receipt(domain, r, c, sig, records, *, fixture=False):
    """fixture=True permits the *explicit* signer assumption of the published dataset."""
    msg = encode(domain, RECEIPT, r)
    h = digest(msg)
    status = signature(msg, sig, r["evaluator"])
    assumed = fixture and status == "ABSENT" and c.get("signer", "").lower() == r["evaluator"].lower()
    trace = dict(receiptSignature="CONTEXT_ONLY" if assumed else status, digest=h)
    structural = structural_error(r)
    bad, field = binding(domain, r, c)
    now = c["now"]
    future = r["observedAt"] > min(now, c.get("firstSeenAt", now))
    fresh = not future and now < r["validUntil"]
    out = dict(digest=h, structuralValid=structural is None, bindingValid=bad is None,
               isIndependent=distinct(r), fresh=fresh, effectiveVerdict=None,
               effectiveReasonCode=None, disposition="REJECT", actionAllowed=False,
               countsAsIndependentQualitySignal=False)
    if bad or (not assumed and status != "VALID"):
        reason = bad or "InvalidSignature"
        out.update(rejectedField=field, rejectionReason=reason,
                   recordResult=dict(error=reason, signerRecovered=False, stored=False))
        return out, trace
    if structural:
        out.update(structuralError=structural, recordResult=dict(error=structural, stored=False, newEvent=False))
        return out, trace

    state, p = c["state"], c["policy"]
    if state["stored"] and state["storedDigest"] != h:
        conflict(out, r, c, records, domain)
        return out, trace
    if state["stored"]:
        out["recordResult"] = dict(idempotent=True, newEvent=False, error=None)
    if "firstSeenAt" in c:
        out["observationTime"] = dict(observedAtIsEvaluatorClaim=True, decisionTimeEstablished=False,
                                      signingTimeUpperBound=c["firstSeenAt"], signingTimeUpperBoundSource="consumerFirstSeen",
                                      observedAtAfterFirstSeen=r["observedAt"] > c["firstSeenAt"])
    eff = VERDICTS[r["verdict"]]
    reason = REASONS[r["reasonCode"]] if r["reasonCode"] != 255 else "OTHER"
    disposition = "BLOCK" if eff == "FAIL" else "HOLD"
    if eff == "PASS":
        gate = p["independenceRequirement"]
        check(gate in ("none", "signed-disclosure-only", "attestation-required"), "unknown policy")
        if future:
            eff, reason = "UNKNOWN", "NOT_YET_OBSERVED"
        elif not fresh:
            eff, reason = "STALE", "EXPIRED"
        else:
            allowed = gate == "none" or r["independence"] == 2
            if gate == "attestation-required":
                evidence, detail = attest(domain, r, c)
                out["attestationCheck"] = evidence
                trace["attestation"] = detail
                allowed = allowed and evidence["valid"]
            if not allowed:
                reason = "INDEPENDENCE_REQUIRED"
            elif p["requireFinalObservation"] and r["observationFinality"] != 2:
                reason = "OBSERVATION_NOT_FINAL"
            elif state["consumed"]:
                check((state["consumedAttemptId"], state["consumedDigest"]) == (r["attemptId"], h),
                      "fixture must be an exact retry")
                disposition = "ALREADY_CONSUMED"
            else:
                disposition = "EXECUTE"
                out["countsAsIndependentQualitySignal"] = gate == "attestation-required"
    out.update(effectiveVerdict=eff, effectiveReasonCode=reason, disposition=disposition,
               actionAllowed=disposition == "EXECUTE", escalation=None)
    if r["escalationURI"] and eff in ("UNKNOWN", "STALE", "ABSTAIN", "HOLD"):
        out["escalation"] = dict(required=True, escalationURI=r["escalationURI"],
                                 reviewDeadline=r["reviewDeadline"], deadlinePending=now < r["reviewDeadline"])
    out["consumeResult"] = call(r, h, h, state["consumed"], out["actionAllowed"])
    return out, trace
