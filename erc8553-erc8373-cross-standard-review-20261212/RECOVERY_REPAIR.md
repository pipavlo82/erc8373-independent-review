# Acceptance correction for repeated recovery

**Local model defect confirmed and repaired. Publication stopped. Production HOLD.**

The parent archive is identified by SHA-256 `e7070a85650f31489802039135c05ef654466720b2aa49aeffecd04083c7b388`. Its 104 observations remain reproducible. Its authority and publication findings cannot be extended to successive recovery cycles. This correction supersedes any such reading and the earlier candidate's readiness assessment. Both frozen drafts remain unchanged.

## Reproduction of the reported timeline

A activates at 100. Incident 120 precedes recovery 140. B is admitted at 150 and activates at 170. Incident 230 precedes recovery 240. C is admitted at 250 and activates at 280. The test uses the same frozen companion fixtures as the earlier campaign. At the three negative points a B companion would verify if attempted. The positive case supplies C. The original report of this discrepancy specified the timeline and outcomes. The test inputs and invocation records here come from local reproduction.

| Anchor time | Original state, binding, verifier calls | Required and repaired | Repaired selection |
|---|---|---|---|
| 250 | in_force, B, 1 | authority_revoked, none, 0 | UNANNOUNCED |
| 260 | in_force, B, 1 | authority_revoked, none, 0 | UNANNOUNCED |
| 279 | in_force, B, 1 | authority_revoked, none, 0 | UNANNOUNCED |
| 280 | in_force, C, 1 | in_force, C, 1 | ANNOUNCED |

See [the four observations](ORIGINAL_COUNTEREXAMPLE.json), [all paired traces](RECOVERY_ACCEPTANCE_RESULTS.json) and [repair diff](history/parent104/repair.diff).

## Why B must remain inactive

[ERC-8373 terminal rule 4](https://github.com/ethereum/ERCs/blob/faf01463e31d5b9174f61fb0e491384856d90e91/ERCS/erc-8373.md#L207-L211) applies an incident at equality. To cover incident I at artifact time t, a single admitted recovery must satisfy both mark ≥ I and successor activation ≤ t. [Admission step 6(c)](https://github.com/ethereum/ERCs/blob/faf01463e31d5b9174f61fb0e491384856d90e91/ERCS/erc-8373.md#L241-L253) uses the latest unlifted incident. [Atomic admission and refusal](https://github.com/ethereum/ERCs/blob/faf01463e31d5b9174f61fb0e491384856d90e91/ERCS/erc-8373.md#L269-L271) govern changes to the tip and the admission mark. [ERC-8553](https://github.com/ethereum/ERCs/blob/f0061f7c5686d261847b17ae7f6c087b4769b5f4/ERCS/erc-8553.md#L311-L315) requires resolution at the announcement anchor. The review checks the no-fallback path by recording every attempted key.

The old resolver combined C's mark 230 with B's activation 170. The repaired resolver records a pair of incident mark and admitted successor only on successful recovery. The successor contains its recovery record and its own activation time. Admission still uses the latest admitted mark. Resolution takes the maximum mark among pairs whose own successors have activated by t. This is equivalent to the existence test for each applicable incident because marks are ordered timestamps. At 260 only mark 120 qualifies. Incident 230 therefore blocks B. At 280 mark 230 qualifies and ordinary resolution selects C. If a new incident arrived at 265, C's mark would still cover only through 230. The `cycle_between` group holds authority revoked until D activates.

## Regression evidence

The manual table in [recovery_cases.py](recovery_cases.py) fixes the signer, governing key or absence, and admission diagnostic per time point. It supplies seven synthetic histories and 42 queries. It shares input bytes with the worker through CASES.json. The worker has no expected verdicts. The four reported time points were known in advance. The local freeze record is an ordering aid without an independent timestamp.

* Two and three recoveries cover incident time, the gap before admission, successor admission, activation minus one, equality and subsequent activity. Delayed activation at 500 extends the gap. A later incident is tested before and after D activation in separate histories. Refused epoch reuse and ordinary rotation are separate controls.
* The exact parent source agreed on 104 previous controls and 31 of 42 added controls. On 10 of the remaining rows it selected an ineligible announcement. At `cycle_delayed_499` the final result stayed UNANNOUNCED even though B was tried against C's companion. The wrong binding and extra call both fail the assertion.
* The corrected model agreed on 104 original and 42 additional controls. All 28 targeted revocations have no binding, no selected event and zero verifier calls. All 14 positive controls have one successful call under the expected key.
* The [global lift mutation](diffs/global_lift_regression.diff) restores the faulty expression in the repaired program. It exits 0 and reproduces the original 146 execution rows, including all 11 differences. The designated case is `cycle_two_250`. The parent replay is a separate historical comparison, counted zero times as a mutation. Two earlier crash controls remain crashes.

All timelines are separate synthetic snapshots. The event time, complete history, authority findings, route, current and consumed epochs, and commitment proof validity are supplied facts. The scalar recovery diagnostic is the last admission outcome as of the query. It never proves authority. No external epoch store, fleet signing, deployed contract or live consensus was verified. O1 on earlier unresolved eligibility and O4 on non-adjacent compromised material remain **OPEN_DECISION**. See [open decisions](OPEN_DECISIONS.md).
