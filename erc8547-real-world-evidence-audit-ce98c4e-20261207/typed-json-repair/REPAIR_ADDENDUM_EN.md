# ERC-8547 typed JSON assertion repair

**ITERATE / Production HOLD.** This additive repair makes structured assertion comparisons type-sensitive at every nested JSON value. The existing verifier and prior evidence remain available at their original paths and hashes.

## Change and scope

`typed-json-repair/independent_verify.py` requires identical types before comparing each value. Arrays retain element order and length. Objects retain the same key set and compare corresponding values recursively. The scalar comparison runs only after the type check. The same JSON object may still use a different member order. The validator retains the assertion IDs, expected values, wire parsing, cryptographic checks and CLI exit rules. [Exact verifier diff](VERIFIER_SOURCE_DIFF.patch)

The evidence remains pinned to Alex Titonis's `ce98c4e03fd70c9670ce5eefd3b5b66ea922926e`. The normative comparison remains pinned to ERC-8547 `40812cd1497dd38cfb8f30c98505e1dcbe382612`. This addendum addresses the offline independent verifier's ledger. The separately archived public-chain snapshot replay, publisher verifier and historical reports retain their original scope. [Publisher evidence](https://github.com/alextitonis/flyai-sdk/tree/ce98c4e03fd70c9670ce5eefd3b5b66ea922926e/evidence/2026-12-04) · [Pinned draft](https://github.com/ethereum/ERCs/commit/40812cd1497dd38cfb8f30c98505e1dcbe382612)

## Reproduced results

| Lane | Result |
| --- | --- |
| Frozen baseline | The repaired verifier reproduced all 164 assertions and their exact IDs and stdout bytes. |
| Historical campaign | 25/25 negative mutations detected by the same asserted witnesses. Zero independent-verifier crashes. The `unordered_signed_record_rows` control still survives because the tree uses fly-ID order. |
| Nested paired controls | Both positive cases pass on both versions. The original accepts both type substitutions. The repaired ledger rejects both negative cases. |
| Physical numeric substitutions | Both exact previously hashed mutant files return exit 0 on the original and exit 1 on the repaired verifier. Each repaired run emits exactly one named failure, with all 164 IDs present and empty stderr. |

| Frozen mutant | Value change | Explicit repaired failure |
| --- | --- | --- |
| Receipt at SHA-256 `cfc50172825bfd78f4c79beccc2e3cae4810b33aa47e3c51ee9d053bb2a2c7ab` | `logs[0].removed` from `false` to `0` | `event.position` |
| Historical call at SHA-256 `fe00d745e424e7e69d80d1320220c1609085e315ee0c8aae8fed37d2a00dd7e8` | `chainId` from `4663` to `4663.0` | `state.call_binding` |

The two numeric mutations belong to this addendum's separate lane. The historical denominator stays at 25 negatives and one expected survivor. The previous audit's eight publisher acceptances and the earlier `reversed_interval_check` and Phase 1 `UNEXPLAINED_SURVIVOR` classifications remain historical. The historical mutation replay canonicalizes the diagnostic JSON for comparison and excludes only the anonymous temporary directory in the publisher's OTS traceback. Raw output preserves the exception text. [Numeric control outputs](replay/numeric-controls.stdout) · [Historical mutation replay](replay/repaired-historical-mutations.stdout) · [Machine-readable reconciliation](replay/REPAIR_REPLAY_RESULTS.json)

Original verifier SHA-256 `53785277bb08e2e0aa6c5c9c7e6ffbfd8a974934dc8c12f17383eeb0d06b0177`. Repaired verifier SHA-256 `7417ead5330835fdf618149a0e4e35ef99c0c9f7ff59e7ed11f9817648590043`. The sharing copy preserves all 169 frozen payload bytes from the previous scrubbed ZIP, adds this repair directory and generates a new exact manifest. [Parent archive inventory](PARENT_PRESERVATION.json)

## Replay

From the extracted archive root, stage the pinned Linux wheels using `python -B prepare_dependencies.py --download` or seed them offline. Use the Docker image identified in the parent reproduction guide. Then run:

```powershell
python -B typed-json-repair/run_repair.py --output repair-replay-check --compare-frozen-repair
```

Each repair lane uses the frozen local Docker image, a read-only filesystem and bind mounts, a nonroot user and networking disabled. The included command logs use placeholder mount sources. The verifier can also be called directly from the extracted archive with its parent on `PYTHONPATH`. No new publication or production claims arise from this repair.
