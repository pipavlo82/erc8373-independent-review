# ERC-8553 × ERC-8373 | Independent supporting evidence

Pavlo Tvardovskyi · 12 December 2026 · Research only · **Production HOLD**

[Executive summary](EXECUTIVE_SUMMARY_EN.md) · [Review](ERC8553_ERC8373_CROSS_STANDARD_REVIEW_EN.md) · [Normative delta](NORMATIVE_DELTA.md) · [Open decisions](OPEN_DECISIONS.md) · [Reproduction](REPRODUCE.md) · [Credits and source terms](AUTHORSHIP_AND_PROVENANCE.md)

| Frozen draft | Reviewed head |
|---|---|
| [ERC-8553 PR 2347](https://github.com/ethereum/ERCs/pull/2347) | f0061f7c5686d261847b17ae7f6c087b4769b5f4 |
| [ERC-8373 PR 2361](https://github.com/ethereum/ERCs/pull/2361) | faf01463e31d5b9174f61fb0e491384856d90e91 |

**Publication stopped pending review.** The initial model let a prior activation lift a later incident. We reproduced the error with the original program, paired each lift with its own admitted successor, and verified the repair against two and three recovery cycles. The original 104 cases could not detect the defect. [Correction and exact counterexample](RECOVERY_REPAIR.md) · [Before and after](RECOVERY_ACCEPTANCE_RESULTS.json) · [Original model](history/parent104/model.py).

The contribution tests the optional announcement relation. When resolution is unusable, no old-key companion check occurs in the local verifier. An absence of announcements never licenses signing. One unresolved earlier record can change which later result a consumer is willing to retain.

Use Python 3.12 and Node 20 or 22 from a clean directory. Run **python -B run.py**. No installation or network request is required. The same command works in the standalone ZIP and the outer candidate directory. Their separate SHA256SUMS files cover their respective contents.

| Inspect | Record |
|---|---|
| Requirements and assertions | [Matrix](OBLIGATION_EVIDENCE_MATRIX.json) |
| Inputs and predictions | [Cases](CASES.json) and [manual table](INDEPENDENT_EXPECTED_RESULTS.json) |
| Verification and order | [Calls](NO_FALLBACK_EXECUTION_TRACES.json) and [selection policies](ANNOUNCEMENT_ORDERING_RESULTS.json) |
| Local ledger and stale copies | [Signing state](SIGNING_STATE_BOUNDARY_RESULTS.json) |
| Changed programs | [Ledger](PHYSICAL_MUTATION_REPORT.json) and [witnesses](MINIMIZED_COUNTEREXAMPLES.json) |
| External design context | [E-SHRINCS comparison](E_SHRINCS_COMPARISON.md) |

The package retains the initial expectation mismatch, fixture correction and crash records. All software checks concern synthetic inputs or research models. No consensus, production wallet, live integration or universal signing-safety conclusion follows.
