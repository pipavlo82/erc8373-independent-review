# ERC-8553 PR #2347 — Targeted O1 Normative Closeout

Review date: 2026-12-13  
Reviewer: Pavlo Tvardovskyi  
Previous reviewed HEAD: `c854a3d8ff0b9acea09764e9f1953d00b4c74a44`  
New HEAD: `b72c1110767904b56ca89a9a76295471533af49c`

## Scope and provenance

The live PR head was verified through `refs/pull/2347/head` and the GitHub API. PR #2347 is open, non-draft and unmerged; its head repository is `alextitonis/ERCs`, branch `chained-wots-keys`, based on `ethereum/ERCs:master` at `ac05c913439b0f837329ba8f5b78a945aa0c6015`. The new commit is a direct child of the previous reviewed HEAD and the merge-base is the previous HEAD.

The exact source delta is limited to `ERCS/erc-8553.md`: 24 insertions and 11 deletions. No vectors, implementation, harness or historical evidence files changed. The new source is 32,797 bytes, SHA-256 `bc1b6cd363a6f2c6dad3ce48de0ece511dd21ae16a3478ded27e9e22546857ef`; the previous source was 31,709 bytes, SHA-256 `275c689fafd2f576909d7fd9e2af584e29dd496f6d70830018260f6a6807d3cc`. The exact Git patch is included under `source_diffs/`.

The published acceptance-repair evidence at commit `78521d544865759262c8c80b1007c835a38b60b1` remains historical and unchanged. Its ZIP, manifest and prior 40/40 plus 42/42 results were not rerun in this closeout.

## Normative delta reviewed

The new O1 text is in `ERCS/erc-8553.md@b72c1110`, lines 318–362:

- Lines 322–327 separate a conclusive non-`in_force` resolution (`ignored`) from an unverifiable resolution (`unresolved`) and retain the prohibition on predecessor fallback.
- Lines 328–334 define named-chain anchoring and chain-local ordering.
- Lines 335–342 require complete history from deployment through an authenticated finalized checkpoint; an incomplete read is unannounced.
- Lines 344–350 require exactly one disposition: `counts`, `ignored`, or `unresolved`.
- Lines 352–357 define the first-non-ignored selection rule, unresolved blocking, no provisional selection, and no signing-authority effect.
- Lines 359–362 explicitly keep announcement evidence separate from the signer's signing state.

The key normative sentence is: “The verifier takes the announcements in the chain's order and stops at the first one that is not `ignored`.” The table makes the combined-failure precedence explicit: `ignored` requires every required check to have completed; any required check that cannot be completed is `unresolved` and blocks later selection.

## Independent O1 controls

An independent oracle was written from the new normative table without importing the prior model, supplied expected fields, or an author decision function. Expectations were authored separately as a normative control table before comparison.

The 12 targeted controls passed:

- `counts`, `ignored`, and `unresolved` are mutually exclusive and all three dispositions are observed.
- The first non-ignored record is selected when it is `counts`.
- An earlier `unresolved` record blocks a later `counts` record.
- An earlier conclusive `ignored` record permits a later `counts` record.
- An earlier `counts` record remains selected despite a later `unresolved` record.
- A combined unavailable/unverifiable plus invalid-companion failure is `unresolved`, not `ignored`.
- A combined non-final plus missing-companion failure is `unresolved`, not `ignored`.
- An unverifiable current binding does not fall back to an otherwise usable predecessor binding.
- An incomplete historical read cannot provisionally select a visible announcement.
- No disposition changes the supplied signing state or grants signing authority.

Result: `12/12` targeted controls passed, with zero oracle mismatches. The machine-readable record is `O1_RESULTS.json`.

## Physical mutations

Seven physical mutations were applied to the independent oracle in disposable source copies. Each was evaluated against the same O1 corpus and a designated semantic witness:

| Class | Result |
|---|---:|
| `SEMANTIC_KILL` | 7 |
| `DIAGNOSTIC_ONLY` | 0 |
| `EQUIVALENT` | 0 |
| `CRASHED` | 0 |
| `SURVIVED` | 0 |
| `NOT_RUN` | 0 |

The mutations cover unresolved-as-ignored, dropped completeness gating, predecessor fallback, disposition-derived signing, late unresolved override, incomplete-failure-as-ignored, and conclusive-negative-as-unresolved. Exact mutant source and unified diffs are in `mutation_artifacts/`; the ledger is `MUTATION_REPORT.json`. A crash was not used as a semantic kill.

## Separate implementation conclusion

PR #2347 changes normative Markdown only. It adds no implementation, vectors or executable conformance harness. The prior synthetic Python model does not expose the new three-disposition API, so candidate implementation conformance is `NOT_ESTABLISHED` and no implementation replay is claimed.

The O1 normative result is therefore `RESOLVED_SCOPED`, not an implementation approval. O3–O5 implementation limitations and the O4 seed-identity coverage gap remain unchanged from the published evidence. Authenticated chain finality, deployed history completeness and production signer behavior remain outside this targeted closeout.

## Final verdict

- O1 normative closure: `RESOLVED_SCOPED`.
- O1 model verification: `TARGETED_SCOPED` (`12/12`; seven semantic mutation kills).
- Candidate implementation conformance: `NOT_ESTABLISHED`.
- O3–O5 implementation limitations: unchanged.
- Seed-identity coverage gap: unchanged.
- Production status: `HOLD`.

No upstream files, PR state, published evidence or external communications were changed.
