# ERC-8547 Phase 4 final pre-publication audit

**Ready for scoped publication with this audit addendum. Production HOLD.** The scope is the frozen Phase 4 corpus correction and the separate Merlini comparative replay. The evidence supports the revised fixture and mutation claims, with one retained local-policy survivor. This audit is local. No full corpus or source-mutation campaign was restarted.

## Reversed interval survivor

The pinned draft defines the coverage range as half-open, includes `from`, excludes `to`, requires the same endpoint representation, and explicitly rejects mixed representations. Its separate `unknown` rules apply to unchecked or unavailable evidence. It does not specify an endpoint-order validation rule or the required result or rejection when `from > to`. Treating the predicate as an empty set is a mathematical interpretation; the draft does not equate that case with a successfully checked empty interval. The synthetic oracle's guard returns `unknown` for `stop < start` as a local policy. The removal stays **SURVIVED / UNTESTED LOCAL POLICY**, with no claim of equivalence or normative failure. The campaign contained no reversed-endpoint fixture. [Pinned ERC-8547 § Completeness, lines 263–282](https://github.com/ethereum/ERCs/blob/f8eb9bd0d43b8a56b39540de5308965097fbc690/ERCS/erc-8547.md#L263-L282).

## Assertion runner and counterchecks

The audited file is the exact frozen [run_campaign.py](evidence/archived_runner/run_campaign.py), SHA-256 `9f0a91b88f15c4029a229c05bd412b6e5216e535a6b83808fef603c47bb009b5`. Its `execute()` captures child output and calls `indicators()`. The latter checks ordered, unique ID equality and exact output-field sets, then compares every frozen expected value and its type. The execution gate turns failed baseline comparisons into an exit before mutation execution. `evaluate_run.py` only emits oracle outputs.

The archived runner accepted the exact 74 baseline IDs and rejected duplicate documented IDs, duplicate executed IDs, missing, extra, renamed and reordered IDs, and missing or unexpected output fields. For each of **250** expected fields, this audit altered only the observed value in a copy of the saved baseline rows. The actual frozen comparator returned exactly the corresponding mismatch **250/250** times. [Raw probe results](evidence/COMPARISON_PROBES.json).

| Physical scratch edit | Original freeze digest | After scratch-only re-pin |
| --- | --- | --- |
| Remove the `A-LATE-ANCHOR/anchorTimeAuthority` assertion from `VECTORS.json` | Exit 1, frozen input digest changed | Exit 1, observed field has no expected counterpart |
| Change that expected value from `false` to `true` | Exit 1, frozen input digest changed | Exit 1, expected `true`, observed `false` |

An additional scratch source edit skipped that one comparison in the actual runner. A run over already-correct outputs cannot reveal a skipped comparison, and the planned assertion matrix is generated from the fixture and would still list the field. The per-field probe rejected the modified comparator and identified exactly the skipped assertion. That is why the publication scope includes this audit addendum and its comparison evidence. [Physical runner diff](evidence/comparison_skipped_in_runner/runner.diff) · [Removed assertion trace](evidence/assertion_removed/scratch-repinned.stderr) · [Wrong expected value trace](evidence/incorrect_expectation/scratch-repinned.stderr).

## Mutation execution evidence

For all 55 saved executions, this audit verified the unique planned replacement against the physically saved oracle source, reconstructed the exact unified diff, verified the unchanged evaluator and source/diff/stdout/stderr hashes, and checked the recorded exit status and executed IDs. An independent comparison of the raw stdout rows yielded the exact same mismatch lists as both the actual runner and the saved ledger. All **54** killed source copies had observed field mismatches and their designated witness failed. The one survivor had zero mismatches. The entire 250-row assertion matrix, including witness and detection lists, reconstructed exactly. No crash or missing evidence was counted as a kill. [Per-mutant reconciliation and paths into the frozen archive](evidence/MUTATION_RECONCILIATION.json).

## Separate comparative lane and verified ancestry

Merlini's input and adapter remain separate from the frozen independent expectations. The audit rechecked ordered equality for the 17 comparative IDs and their 24 pinned fields, and checked that the comparative package's copies of the independent oracle, fixtures, and assertion/ledger files match the v2 archive byte for byte. The comparative adapter selects the latest supplied binding that matches the tested key and was anchored by each query timestamp, with action and anchor evaluated against explicit references separately. This is a timestamp-only projection, with same-second transaction/log ordering and production binding selection outside its scope. Merlini's original SHA3 stub adds no cryptographic verification. [Merlini's external source pin](https://github.com/Echo-Merlini/independent-runs/tree/0da9848d9bf8abdea2619b42ef6b4c294ce84f23/runs/2026-12-07-erc8547-pavlo-phase4-corpus-check).

| Archive | SHA-256 | Verified manifest payloads |
| --- | --- | ---: |
| Corpus correction v2 | `6fadb66e39ccde8bdbd815692f5fb5d7d673abd4391cc356ea7d7e989cb3f7cf` | 814 |
| Merlini comparative addendum | `3ca491e0dfa9a13ff319c1e5435c59c762540e2727ddc4be98b92290ad9dde45` | 72 |
| Published original Phase 4 | `f2ff7d77d14f54991c027da270b1ce4c2e6883de2fcd281e9a5ce4d61be15cc1` | 90 |
| Published final consistency correction | `fea30747ebaf6b874cc24383010a08e25f629c063643a0c6cf74304e8f3e1041` | 15 |
| Earlier local consistency correction | `8c1d4f7db1a0e35385621c05234042c93f1daddfb525d62890affba401192ff4` | 16 |

All five archive CRC and manifest checks passed. The original manifest omits three nested manifest files, whose exact bytes are covered by the original ZIP's pinned outer digest. The two published ZIPs match the frozen Git blobs at `0c054d7ff1b3891ad02dd4c04298e0179008c92b`. The earlier independent audit JSON also matches the comparative ZIP's copy at SHA-256 `e1794acaea4e6f87c88d0693f364a041eada3c6b63ae959e0e3fb0dc187cde77`. [Audit receipts and full hashes](evidence/AUDIT_SUMMARY.json) · [Frozen publication commit](https://github.com/pipavlo82/erc8373-independent-review/commit/0c054d7ff1b3891ad02dd4c04298e0179008c92b).

## Exact command and artifacts

From `D:\PAVLO HQ\Workspaces\erc8547-erc8373-interop-20261207\phase4-final-prepublication-audit`, use a fresh output path. A local clone containing the publication commit and the sibling Phase 4 ZIPs are the inputs.

```powershell
python -B audit_prepublication.py 'D:\PAVLO HQ\Workspaces\erc8547-erc8373-interop-20261207' 'D:\PAVLO HQ\Workspaces\erc8373-independent-review-publication-20261207' audit-replay
```

For the four native negative controls, the audit calls `python -B run_campaign.py published-freeze` and `python -B run_campaign.py scratch-repinned` from each scratch case directory. All four calls stop before the mutation loop. The source-only comparator probe runs in the audit process and consumes the archived rows. The physical diffs, command receipts, raw stdout and stderr remain under `evidence/`.
