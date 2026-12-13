# Acceptance Repair Reproduction

Run from this evidence directory after extraction.

## Verify the frozen support corpus

```powershell
Get-FileHash -Algorithm SHA256 support\CASES.json
```

Expected SHA-256: `ae7f1aca6a5e0f630b18efcdd5298abf106adeae3deba9ce84d1b49e40ed665f`.

## Run the repaired acceptance replay

```powershell
python -B acceptance_replay.py
```

Expected result:

- 40 targeted controls, 10 PQ companion calls, 0 oracle mismatches
- 42 cycle regressions, 0 mismatches
- premature-lift mutation `SEMANTIC_KILL`
- overall `PASS`

The replay writes `ACCEPTANCE_REPAIR_RESULTS.json`, `CYCLE_REGRESSION_RESULTS.json`, `PREMATURE_LIFT_MUTATION.json`, and `ORIGINAL_ORACLE_DEFECT.json`.

## Run the repaired 40-control runner directly

```powershell
python -B targeted_replay.py
```

Expected result: 40 selected cases, 10 PQ calls, and zero mismatches.

## Reproduce the original defect

The original oracle source is preserved outside the delivery ZIP in the acceptance-repair workspace under `original_extracted/targeted_replay.py`. `acceptance_replay.py` loads it read-only and records the original results for `cycle_two_250`, `cycle_two_260`, `cycle_two_279`, and `cycle_two_280`.

The original result is `in_force / B` for the first three cases and `in_force / C` at 280. The repaired result is `authority_revoked / incident_unlifted` for the first three and `in_force / C` at 280.

## Mutation classification

The mutation removes the activation condition from the repaired lift calculation. It is run against the same cycle fixtures and must change exactly the three pre-activation witnesses. `cycle_two_280` is a healthy positive control and must remain unchanged.

No full historical campaign, upstream checkout mutation, publication, approval, merge, deployment, or network access is required.
