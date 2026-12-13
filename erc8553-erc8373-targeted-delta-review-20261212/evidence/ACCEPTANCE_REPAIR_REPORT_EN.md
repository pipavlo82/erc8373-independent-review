# ERC-8553 × ERC-8373 Acceptance Repair

Review type: additive acceptance repair  
Original package: `ERC8553_ERC8373_TARGETED_DELTA_REVIEW_EVIDENCE_20261212.zip`  
Original SHA-256: `e257ec9ed919d3fa2d90c112c5109c2ce5c76ce0aed3b4e17a3bbce82162e2cd`  
Candidate source: ERC-8553 PR #2347 at `c854a3d8ff0b9acea09764e9f1953d00b4c74a44`

## Disclosure stop and preservation

The original targeted-delta ZIP is preserved byte-for-byte and was not edited, repacked, or replaced. This package is a separate acceptance-repair record. The frozen 146-case corpus is also unchanged. Its copied support `CASES.json` is byte-identical to the earlier corpus with SHA-256 `ae7f1aca6a5e0f630b18efcdd5298abf106adeae3deba9ce84d1b49e40ed665f`.

## Finding reproduced

The original `independent_resolution()` recorded a recovery lift when a successor was admitted. Its final state check then used the lift without requiring the same successor to be active at the event time. This conflated admission with activation.

On the unchanged frozen fixtures, the original oracle returned `in_force` at binding B for `cycle_two_250`, `cycle_two_260`, and `cycle_two_279`. The recovery successor C has activation boundary `B=280`. The second incident at time 230 therefore remains unlifted before 280. At `cycle_two_280`, the original oracle correctly returned `in_force` at C.

The frozen implementation model itself returned `authority_revoked / incident_unlifted` for the first three cases and `in_force / C` at 280. The defect was in the independent oracle used by the prior package, not in the frozen implementation result.

## Repair

The repaired oracle stores each lift as `(incident_time, concrete_recovery_successor)` and includes that lift in the final authority calculation only when the same successor satisfies `successor.B <= event_time`. Admission logic remains separate from activation logic. The repair is an independent semantic correction and does not copy the frozen model implementation.

## Reproduction results

The prior 40 targeted controls were rerun with the repaired oracle. Result: 40 cases, 10 PQ companion checks, zero oracle mismatches, `PASS`.

All 42 existing cycle regressions were rerun against the repaired oracle and frozen implementation model. Result: 42 cases, zero mismatches, `PASS`.

The four key boundary results are:

| Case | Repaired expected state | Frozen implementation observation |
|---|---|---|
| `cycle_two_250` | `authority_revoked / incident_unlifted` | same |
| `cycle_two_260` | `authority_revoked / incident_unlifted` | same |
| `cycle_two_279` | `authority_revoked / incident_unlifted` | same |
| `cycle_two_280` | `in_force / C` | same |

## Premature-lift mutation

The physical mutation removed the repaired `successor.B <= event_time` condition. It restored the original defect and changed exactly the three pre-activation cases to `in_force / B`. The healthy boundary `cycle_two_280` remained `in_force / C`.

Classification: `SEMANTIC_KILL`. It is not a diagnostic-only result, crash, equivalent mutation, or implementation finding.

## O1 clarification

`definitively ignored` and `unresolved` are separate states.

- `DEFINITIVELY_IGNORED` means the verifier completed the applicable checks and established that the announcement cannot count, such as invalid companion evidence or a conclusive non-`in_force` resolution. It does not block a later eligible announcement.
- `UNRESOLVED` means a required check cannot be completed, such as unavailable binding evidence or unestablished history completeness. It blocks later origin selection and keeps the key chain unannounced.

The candidate text supports this distinction across lines 323–345 of the frozen ERC-8553 file, but does not define a formal disposition vocabulary. O1 remains `PARTIALLY_RESOLVED` as a specification editorial issue. The repaired cycle oracle does not change that O1 conclusion.

## O3–O5 closure versus implementation conformance

O3 canonical artifact and completeness remain `PARTIALLY_RESOLVED` normatively. Canonical encoding controls are scoped fixture checks. Authenticated deployment-to-finalized-checkpoint history was not executed.

O4 recovery material remains `PARTIALLY_RESOLVED` normatively. The absence of seed identity and derivation context is a `COVERAGE_GAP`, not a normative defect. The new-seed obligation is present in the text, but the frozen corpus cannot exercise it.

O5 signing-state safety remains `PARTIALLY_RESOLVED` normatively. The local state-machine controls do not establish deployed shared monotonic storage or cross-device rollback resistance.

For O3, O4, and O5, implementation conformance is separately `NOT_ESTABLISHED`. The corrected cycle oracle does not upgrade any implementation or production guarantee.

## Final scoped verdict

Acceptance repair: `PASS`.  
O1: `PARTIALLY_RESOLVED`.  
O2: `RESOLVED` at normative and model scope.  
O3: `PARTIALLY_RESOLVED`, implementation conformance `NOT_ESTABLISHED`.  
O4: `PARTIALLY_RESOLVED`, seed identity `COVERAGE_GAP`, implementation conformance `NOT_ESTABLISHED`.  
O5: `PARTIALLY_RESOLVED`, implementation conformance `NOT_ESTABLISHED`.  
Production: `HOLD`.

No upstream source, publication, merge, approval, or external message was made.
