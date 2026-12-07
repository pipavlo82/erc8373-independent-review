# ERC-8547 Phase 4 corpus-audit follow-up

All four findings raised by Echo-Merlini reproduce independently against [publication commit `0c054d7ff1b3891ad02dd4c04298e0179008c92b`](https://github.com/pipavlo82/erc8373-independent-review/commit/0c054d7ff1b3891ad02dd4c04298e0179008c92b). The frozen result reproduces byte for byte. Its 18/18 score covers **18 action-time assertions over 16 distinct inputs**. Treat the coverage corrections below as an additive qualification to both published Phase 4 reports. Overall **ITERATE / Production HOLD**.

## 1. Both physical source mutants survive

Each mutation changes the indicated field's default and its assignment to `"true"` in a separate temporary copy of the frozen oracle. Both original 18-case campaigns finished with 18/18, in regular and optimized Python. The output diff affects only the forced field in each copy. The original `pass` flag compares `actionTimeAuthority` alone.

| Forced field | Original cases whose output changed | Minimal independent control | Expected → mutant |
| --- | ---: | --- | --- |
| `anchorTimeAuthority` | 13/18 | Old key acts while active. Ownership changes before the day is anchored. | `false → true`; action remains `true` |
| `currentAuthority` | 1/18 | Empty input represents an unreadable current registration at this fixture boundary. | `unknown → true` |

The current-field change in the *original* run is `stale_registration_binding_history` (`false → true`). The fresh unreadable-registration control checks `unknown` explicitly and the readable matching-key control checks `true`. Full diffs, mutant SHA-256 values, result rows and the new control inputs are in [evidence/AUDIT_RESULTS.json](evidence/AUDIT_RESULTS.json) and its adjacent files. The expectations come from the [pinned ERC-8547 draft, lines 95–104 and 190–213](https://github.com/ethereum/ERCs/blob/f8eb9bd0d43b8a56b39540de5308965097fbc690/ERCS/erc-8547.md#L190-L213).

## 2. Ownership history never reaches the authority function

The minimal collision is `action_after_transfer` versus `buy_back_without_rebinding`. Their entire input objects are byte-identical under the audit encoding. The third label, `A_to_B_to_A_without_rebind`, shares those exact bytes too. All three observe position `(12,0,0)` at time 102, with activation at 100 and a single first-transfer position `(11,0,0)`. None carries a return transfer or owner identities.

| Executed input | SHA-256 of sorted compact UTF-8 JSON |
| --- | --- |
| `action_after_transfer`, `buy_back_without_rebinding`, `A_to_B_to_A_without_rebind` | `5b04134aeaa415344c352026c748a513f7a02b4b865bbc09ed7dc1d79fdfed61` |
| `returning_owner_rebind_before_activation` | `bf099dba26831a6710d5c8be6f0ba664c2f0654080c9c5013dc975bb49fcaa70` |
| `returning_owner_rebind_at_activation` | `cf899c023190666b7e4257646e2caf554ccbd69e206cacfd0cc9fc33ea148be4` |

The last two inputs differ only in `action_ts` and `anchor_ts` (199 versus 200). Both supply `owner_at_binding=true`, activation 200 and `first_transfer=null`. They exercise the activation threshold for a preselected binding. The oracle receives neither a binding identifier nor a chain of binding and ownership events. Likewise, `conflicting_or_missing_ownership_history` supplies `owner_at_binding=false` and injects `historicalAttribution="true"`. It exercises the owner-flag early return and supplies no missing or competing history for evaluation. The draft's optional epoch profile requires complete transfer history from registration. [Pinned draft, registration and ownership epochs](https://github.com/ethereum/ERCs/blob/f8eb9bd0d43b8a56b39540de5308965097fbc690/ERCS/erc-8547.md#L284-L307).

## 3. The original pre-activation case masks the effect of transfer

In the original `transfer_before_activation` row, the action timestamp is 99 and the activation boundary is 100. Removing its `first_transfer` produces the exact input of `before_activation`. Both executed rows assert `false`. The activation check alone suffices to pass that original control.

The fresh pairs keep the old binding and action fixed and vary only `first_transfer`. They model the binding at time 97, a transfer at time 98 if present, and an inclusive activation time of 100. Every observed result matched the expectation derived from the pinned draft.

| Action time | Without transfer | With transfer at 98 |
| ---: | --- | --- |
| 99 | `false` | `false` |
| 100 | `true` | `false` |
| 101 | `true` | `false` |

The pair at 100 is the minimal distinguishing control. It holds the action exactly at activation and changes only whether the old owner's binding ended earlier. [Pinned draft, transfer and activation](https://github.com/ethereum/ERCs/blob/f8eb9bd0d43b8a56b39540de5308965097fbc690/ERCS/erc-8547.md#L202-L213).

## 4. The documented and executed case IDs differ

Both lists contain 18 unique labels. Their exact intersection is six. The 12 documented-only IDs and 12 executed-only IDs are enumerated in the [row-by-row reconciliation](evidence/AUDIT_RESULTS.json). The minimal missing-case witness is `smart_account_no_8373_route`, which has no executed row or smart-account input. The minimal renamed-case witness is `A_to_B_to_A_without_rebinding` in the document versus `A_to_B_to_A_without_rebind` in the run. Both labels describe more history than the input carries.

| Documented IDs | Executed counterparts and scope |
| --- | --- |
| `action_before_activation`, `action_exactly_at_activation`, `action_after_activation` | `before_activation`, `at_activation`, `after_activation` |
| `transfer_exactly_at_activation` | `transfer_at_activation` |
| `stale_registration_with_immutable_binding` | `stale_registration_binding_history`. Only the action result is asserted. |
| `A_to_B_to_A_without_rebinding` | `A_to_B_to_A_without_rebind`. Same payload as ordinary post-transfer and buy-back labels. |
| `missing_ownership_proof`, `conflicting_ownership_evidence` | Both suggest `conflicting_or_missing_ownership_history`. One flag-based row covers neither evidence distinction. |
| `binding_anchored_before_activation`, `multiple_ownership_epochs`, `transfer_is_not_pq_revocation`, `smart_account_no_8373_route` | No standalone executed equivalents. The inputs include neither explicit binding-anchor history, epoch history, PQ revocation evidence nor owner account type. |

The remaining five executed-only IDs after accounting for those correspondences are `action_after_transfer`, `action_before_transfer_anchor_after`, `buy_back_without_rebinding`, `registration_only` and `transfer_same_block_after_log`. The last label uses equality of the action and transfer position, so it covers the equality boundary. It does not establish separate before and after log ordering within a block.

## Coverage corrections

- The original score establishes the stated action-time assertions on supplied facts. The six output fields have separate semantics, while the runner asserts one field. Its anchor-time and current-authority `VERIFIED_SCOPED` labels overstate original test coverage. This follow-up checks only the explicit field-level controls above. Historical attribution and completeness are supplied values in this function, and integrity comes from supplied Boolean flags.
- Full ownership history, distinct missing and conflicting proof paths, transfer versus PQ revocation, buy-back, actual re-binding and registration freshness remain unverified by this corpus. The frozen model checks the precomputed owner-at-binding flag, activation times and the first-transfer position it receives.
- The original `17/17` remains a historical ledger value. In the frozen `mutation_campaign.py`, the 11 listed fixture rows derive their classification from separately supplied mutant values without comparing the computed `actual` to the expectation. The six appended rows hard-code their classifications. That ledger does not measure kills from executing 17 modified evaluator copies. This follow-up physically changes two source copies and records both as survivors of the original runner. The Phase 1 `UNEXPLAINED_SURVIVOR` remains a separate historical result.
- The first-transfer control is evidence about this fixture model. Production authority and implementation conformance are outside its scope. Comparison against Merlini's corpus is pending his harness. All expectations here are independent of his vectors and expected outputs.

## Replay

Use Python 3.12 with PyCryptodome (verified with Python 3.12.10 and PyCryptodome 3.23.0). Run these commands from the follow-up directory with unused destination paths.

```powershell
git clone --no-checkout https://github.com/pipavlo82/erc8373-independent-review.git review-public
python -B audit_phase4.py --repo review-public --out replay
```

The harness works from the pinned Git blobs and reads both ZIPs in memory. It verifies all five publication hashes and the original/correction ZIP CRCs. The original root manifest lists 90 payloads and excludes three embedded manifests, whose bytes are covered by the pinned outer ZIP hash. The correction lists 15 payloads with exact coverage. The script uses temporary source copies for all executions. The archived evidence baseline matched the regenerated baseline byte for byte. [Publication directory and manifests](https://github.com/pipavlo82/erc8373-independent-review/tree/0c054d7ff1b3891ad02dd4c04298e0179008c92b/erc8547-phase4-independent-review-20261207).
