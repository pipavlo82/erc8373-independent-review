# When does a signed PASS establish independence?

**Verifiable Abstention and Evidence Binding · independent replay · 25 December 2026**

[Signed A/B data](pair/results.json) · [Ten additional test inputs](results/witnesses.json) · [Registry tests](evm/Registry.t.sol) · [Replay instructions](REPLAY.md) · [Download the replay ZIP](https://github.com/pipavlo82/erc8373-independent-review/raw/refs/heads/main/verifiable-abstention-independence-20261225/abstention-replay-20261225.zip)

The receipt signature verified in all four cases. **Only B met the consumer's independence requirement.** A distinct address and a signed disclosure still left control of the evaluator unresolved. On the same input, the reference registry allowed consumption under its narrower disclosure check. The draft describes that distinction explicitly. The missing detail is which evidence the example consumer had already checked.

This study follows the [two-case proposal](https://ethereum-magicians.org/t/30939/4), [author's clarification](https://ethereum-magicians.org/t/30939/6) and [v2 coverage report](https://ethereum-magicians.org/t/30939/14). I kept the [original signed experiment](pair/README.md) intact. This report adds an ethers reader, consumer decisions, rule coverage, local contract calls and a file-integrity check. All examples are synthetic. No real job, payment or production key was involved.

## 1. Change one piece of evidence

For each draft, I used V01 as a template, changed only the evaluator address and used a fresh test signature. A and B share the **same signed receipt bytes within that draft**, policy, simulated time and initially unused request. B adds one signed assertion by a trusted attester that neither the client nor the provider controls the evaluator for this job.

| Draft | Case | Receipt signature | Independence under the fixed policy | Consumer decision | Independent quality credit |
| --- | --- | --- | --- | --- | --- |
| v1 · 16 fields | A · receipt only | valid | `NOT_ESTABLISHED` | HOLD | no |
| v1 · 16 fields | B · plus attestation | valid | `SATISFIED` | EXECUTE | yes |
| v2 · 17 fields | A · receipt only | valid | `NOT_ESTABLISHED` | HOLD | no |
| v2 · 17 fields | B · plus attestation | valid | `SATISFIED` | EXECUTE | yes |

`EXECUTE` is the consumer's recommendation before a successful first consume. The experiment makes no payment decision. The attester is a test trust assumption. Its signature cannot establish the truth of a real control relationship. Missing evidence also gives no basis for concluding that a party controls the evaluator.

| Fixed input | Value |
| --- | --- |
| [Consumer policy](pair/policy.json) | `independence-check/1` |
| Policy SHA-256, compact sorted ASCII JSON | `dcec67a9a0d93b06a5e632bb3ef17ec2f78c46e3a30ccf82b6b66695869c99c2` |
| Evaluator | `0xaa41acbe99564a495ca0ae115e61683dfa5fb1fc` |
| Trusted attester | `0xf6b21db32d696624db30361313460f9130103261` |
| Simulated Unix time | `1798023600` |
| v1 signed receipt SHA-256 | `8c720ae04221266f3968d869416ad21e07658a799019d19e304558726367ec23` |
| v2 signed receipt SHA-256 | `3701a9b83fc51c615f60be6d9df0a73f46766b4858c7ecafbf05d29ad0c00f8a` |

The local attestation binds the fixed policy, full receipt digest, job, evaluator, both control statements and a half-open validity interval. It is an experimental consumer input. The signed receipt format stays unchanged. See [the encoding and hash definitions](pair/README.md) and the [decision rows](results/consumer.json).

[Python](pair/check.py) and [JavaScript](js/reader.mjs) agreed on A/B and on the reason each of the **26 signed controls** failed to establish independence. Controls include a valid assertion about a different receipt, an untrusted signer, a different policy, an expired assertion and self-reporting. The [ethers replay](results/ethers.json) also tried each draft's confirmation against the other draft's receipt. Both failed the receipt binding.

## 2. Locate the policy boundary in v2

The [independence rule](https://github.com/minikwave/erc-xxxx/blob/8d3c9e94580fd8ac3a0f5c08507b8094c2e96dfc/package/erc-xxxx.md#L82-L87) and [consumer procedure](https://github.com/minikwave/erc-xxxx/blob/8d3c9e94580fd8ac3a0f5c08507b8094c2e96dfc/package/erc-xxxx.md#L238-L249) require action-bound evidence when independent evaluation is required. The [registry description](https://github.com/minikwave/erc-xxxx/blob/8d3c9e94580fd8ac3a0f5c08507b8094c2e96dfc/package/erc-xxxx.md#L434) limits the registry to checking the disclosure. I evaluated those layers separately.

- [V01](https://github.com/minikwave/erc-xxxx/blob/8d3c9e94580fd8ac3a0f5c08507b8094c2e96dfc/package/test-vectors/verdict-vectors.json#L93-L152) and the [nested PASS in V11](https://github.com/minikwave/erc-xxxx/blob/8d3c9e94580fd8ac3a0f5c08507b8094c2e96dfc/package/test-vectors/verdict-vectors.json#L839-L935) have the same receipt. Both expect execution. Neither supplies a separate control attestation. I kept this nested comparison inside V11, giving 18 top-level vectors.
- The disclosure-only reading reproduces the table. Under the stronger consumer policy, absent confirmation leaves the PASS intact but changes the decision to `HOLD / INDEPENDENCE_REQUIRED` and removes independent quality credit. V11's main FAIL stays `BLOCK`.
- The actual registry with `requireIndependentForAction=true` accepted the frozen signed PASS and returned true on first consume without an attestation input. An exact retry returned false and emitted no duplicate event. The consumer has to check the additional evidence **before** submitting a consume call.

**Suggested vector edit.** Give the disclosure gate and consumer decision separate expected fields. For the latter, either state which attestation the consumer already verified or supply these A/B inputs. V1 predates this v2 wording. Its A/B result uses our explicitly chosen policy.

## 3. V11 depends on the starting state

The two V11 messages differ in criteria, verdict and reason. The letters A and B below name the draft's criteria, separate from the attestation experiment. Each binds under its corresponding criteria. Both share the same request and attempt. The distinction matters when moving from separate evaluations to a shared registry.

| Initial state and call order | Observed result on the v2 registry |
| --- | --- |
| Empty, PASS A then FAIL B | PASS stored. Second record reverted with `AttemptConflict`. PASS could be consumed once. |
| Empty, FAIL B then PASS A | FAIL stored. Second record reverted with `AttemptConflict`. FAIL could not be consumed. |
| PASS already consumed, then FAIL at that attempt | The second record still reverted. A consume call with the second digest reverted with `DigestMismatch`. |
| Two attempt IDs before consumption | Both records were retained. FAIL could not be consumed. PASS consumed the request. |

The [local contract tests](evm/v2.sol.inc) re-signed the two variants with a common lab evaluator. Unmodified source digests were checked separately. The first stored message and digest stayed unchanged in both orders. With two eligible PASS attempts for one request, the first consume also prevented the other attempt from consuming the request. These outcomes follow the [attempt and request rules](https://github.com/minikwave/erc-xxxx/blob/8d3c9e94580fd8ac3a0f5c08507b8094c2e96dfc/package/erc-xxxx.md#L226-L235).

**Suggested V11 edit.** Label the paired readings as separate initial snapshots, then add the two shared-state orders above as a regression test. This preserves both valid readings and the storage constraint.

## 4. Which rules can the examples distinguish?

The [v1 data](results/source-v1.json) matched **10/10** top-level rows, and the [v2 data](results/source-v2.json) matched **18/18** under the table's disclosure reading. Each row compares ten fields including digest, structural validity, binding, address predicate, freshness, effective verdict, reason, disposition, action and quality credit. The source vectors declare signers and omit signature bytes. These counts do not certify any original signature. Python, ethers and the pinned registry also independently computed every source digest.

I used the 21 rule labels in [the published comparison](https://github.com/babyblueviper1/invinoveritas/blob/ef071d029a6278057080519da05790fa9eda8eb4/examples/verifiable-abstention-conformance-20261225/output.txt). Omitting one rule at a time in my own reader changed an observed output for **11/21**. The exact set of top-level vector IDs agreed for each label. The [41 supplemental probes](results/consumer.json) distinguish **21/21** in this model. The 21 labels measure a specific set of omissions. They do not cover every requirement in the draft.

[Ten reusable inputs](results/witnesses.json) isolate the previously unseen rules. Each identifies a checked field, its expected value and what the reader returned when that rule was omitted. They are unsigned model inputs. Sign them with a test identity before exercising a real signature interface, except where the input is structurally impossible to sign, such as a zero evaluator.

| Omitted rule | Discriminating input | Expected | Rule omitted |
| --- | --- | --- | --- |
| Observation start | One second early | UNKNOWN | PASS |
| Exclusive expiry | Exactly `validUntil` | STALE | PASS |
| Evaluator required | Zero evaluator, self-reported | Invalid shape | Valid shape |
| Target required | Zero target and matching expectation | Invalid shape | Valid shape |
| Deliverable required | Zero deliverable and matching expectation | REJECT | EXECUTE |
| Evidence required | PASS without evidence root | REJECT | EXECUTE |
| PASS window | PASS with zero expiry | REJECT | HOLD |
| Review deadline order | Deadline equal to observation | REJECT | EXECUTE |
| General validity order | FAIL with expiry equal to observation | REJECT | BLOCK |
| Explicit disclosure | PASS with unspecified disclosure | REJECT | HOLD |

### Two boundary checks

**Time.** V05 directly encodes STALE. A signed PASS tested against the actual registry returned UNKNOWN at `1798023479`, PASS at `1798023480` and `1798024199`, and STALE at `1798024200`. A first consume attempted at expiry reverted even if the record was stored while fresh. An exact retry after a prior successful consume returned false at expiry. These two requests have different histories.

**Zero criteria.** With zero as the expected value, V04 and V07 yield HOLD. Keeping those receipts fixed and expecting criteria A yields a binding rejection before escalation. A possible clarification is to distinguish displaying an unbound pointer for review from accepting a receipt for the job. This replay implements exact equality throughout.

## 5. What is independently reproducible?

- [15 v1](results/registry-v1.json) and [21 v2](results/registry-v2.json) local Foundry test functions passed against the two pinned reference registries. The tests include digest checks, wrong signer, malformed signatures, an [ERC-1271](https://eips.ethereum.org/EIPS/eip-1271) test double, time, retries and storage. Test-function counts differ from the number of source examples.
- [ReceiptOS Verify and standalone RVR](results/receipts.json) reproduced the expected SHA-256 of the signed experiment's result file. A one-byte change preserved parsed JSON yet changed the file digest. The two interfaces share an adapter. This checks file identity, while the Python and JavaScript readers check the signed policy result.
- [Replay instructions and exact limits](REPLAY.md) cover inputs, versions, public sources, optional checks and what the archive contains. No upstream Python verifier or peer checker was run.

The findings apply to these two pinned packages. They establish neither real-world evaluator ownership nor production readiness. This is independent feedback on a draft.
