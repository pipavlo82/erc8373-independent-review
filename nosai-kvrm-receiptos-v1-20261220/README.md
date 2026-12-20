# One receipt, two kinds of PASS

**KVRM × ReceiptOS · NOSAI #14 · KVRM-COR-003 · 20 December 2026**

Can someone reading a verification record tell whether the selector was actually rerun? **The top-level KVRM status alone cannot distinguish runs 01 and 02.** Both say `PASS`. Only 01 recalculated the two candidate scores. Recording which checks ran preserves that difference.

[Proposal](https://github.com/NOSAI-Federation/community/discussions/14#discussioncomment-20518503) · [Robert Price's reference results](https://github.com/NOSAI-Federation/community/discussions/14#discussioncomment-20559816) · [Pinned fixture](https://github.com/robertcprice/KVRM/tree/5a0ac2b2fc1e82c5c8115823d2ea406d3bef5981/docs/attribution/fixtures/kvrm-receiptos-v1) · [ERC-8404 revision](https://github.com/ethereum/ERCs/blob/1325d22d77de61030c2a4b7fe26a7b74c286486a/ERCS/erc-8404.md)

## What was checked

All runs use the same 2,548 raw receipt bytes and the same claim. The ReceiptOS profile asks whether the receipt digest, binding to the supplied registry, recorded gate trace and selector scores all check out. The fourth check also verifies the selected action and executed status.

| Run and evidence | KVRM reference | Receipt digest | Registry binding | Gate trace | Selector scores | ReceiptOS outcome |
|---|---|---|---|---|---|---|
| [01](records/01/result.json) · matching registry, runtime supplied | PASS | passed | passed | passed | passed | VERIFIED |
| [02](records/02/result.json) · same registry, runtime withheld | PASS | passed | passed | passed | never_ran | UNVERIFIABLE |
| [03](records/03/result.json) · changed registry, runtime supplied | FAIL_INTEGRITY | passed | failed | never_ran | never_ran | REFUTED |

**12/12 check states match** the published four-column reference. The two outcome columns answer different questions. The KVRM column is transcribed from Robert's pinned output. The four middle columns and last column were computed locally. The reference was available in advance. This is an independent implementation with known expectations.

- **01** · For the synthetic amount 250, both actions pass their gates. The selector gives `issue_refund` 920000 and `request_human_review` 450000 in millionths. The recorded selection is `issue_refund`.
- **02** · Only the runtime evidence changes. The configuration remains present. The descriptor explicitly commits to `UNAVAILABLE / WITHHELD_BY_DESIGN`. A second run can reproduce that indeterminate result. Losing a file previously declared `PRESENT` instead blocks recomputation.
- **03** · The changed registry still carries the old digest. Recomputing from its fields exposes the change. Primary evaluation stops at registry binding. The negative outcome concerns the supplied pairing. It says nothing about a real refund or the legitimacy of a registry update.

### Separate diagnostic for 03

What would the changed gate have said? At 250, lowering the limit from 500 to 100 turns the refund gate from true to false. Human review stays true. The test `test_registry_short_circuit_and_separate_diagnostic` runs this comparison separately. The primary RVR still records `gate_trace = never_ran`. Recording a diagnostic in that cell would misdescribe the primary execution.

## Offline reproduction

From this directory, use Python 3.10+ and Node.js 18+ with their standard libraries. Tested on Python 3.12.10 and Node.js 22.15.0. There are no network calls, package installs or live transactions.

```sh
python -I -B -S check.py
python -I -B -S controls.py
node audit.mjs
```

1. Python regenerates all three records, checks the nine canonical files byte for byte and then compares the 12 check states with [Robert's reference](reference/expected_kvrm_results.json).
2. Fifteen tests exercise early exits, call counts, missing and substituted inputs, stale digests, malformed identities, score tolerance, order and the decision boundary.
3. A separate Node.js implementation derives the nine files from the pinned corpus and compares their canonical bytes. It never reads either answer file. The two implementations were prepared in the same review.

For a fresh directory containing the nine independently derived files, run `python -I -B -S check.py --emit fresh-records`. The destination must be new. This mode skips both answer files and the saved outputs. A test guards this separation. With GNU coreutils, `sha256sum -c SHA256SUMS` checks the distributed files.

## How to inspect an RVR

Each six-field receipt identifies one [claim](claim.json), one normalized descriptor, one [experimental profile](profile/verification-profile.json) and a canonical result. Look up the result by `resultDigest` to see the individual checks. Neither `selectorInvoked` nor the check table is an extra receipt field.

| Run | Descriptor | Six-field RVR | Canonical result | Reason |
|---|---|---|---|---|
| 01 | [evidence](records/01/evidence.json) | [receipt](records/01/receipt.json) | [result](records/01/result.json) | ALL_FOUR_PASSED |
| 02 | [evidence](records/02/evidence.json) | [receipt](records/02/receipt.json) | [result](records/02/result.json) | RUNTIME_WITHHELD |
| 03 | [evidence](records/03/evidence.json) | [receipt](records/03/receipt.json) | [result](records/03/result.json) | REGISTRY_MISMATCH |

The [specification](profile/specification.json) fixes evaluation order and meanings. The [contracts](profile/contracts.schema.json) cover the closed fixture. RVR identity objects use number-free canonical JSON. KVRM payloads retain their original numbers and exact raw bytes. The two inner KVRM identity calculations use their own published field lists. [Test vectors](profile/vectors.json) are optional for evaluation.

## Revisions and limits

| Object | Identity |
|---|---|
| Robert's fixture commit | `5a0ac2b2fc1e82c5c8115823d2ea406d3bef5981` |
| KVRM verifier revision reported by Robert | `e77d987aba6410faab29f9f8b543329f1f7b2642` |
| [Upstream manifest](reference/MANIFEST.json) SHA-256 | `27a6e09d7c9263841e5af411b9eb2786b8455a80cf90eb79e6d2f94865b23b32` |
| [Receipt bytes](evidence/receipt.json) SHA-256 | `b832f329be76f29934e1a9054b10e2bb232f253f987a682f942f378ad25cae7d` |
| Canonical matching registry digest | `f5d2b041ef6dfb7ff09b560596cb257c723f75c9de059905c38208484b522bce` |
| Canonical changed registry digest | `0baabe15ed1e6b8bf45876414d0712cfe1d86ec3427626f7a6df3e2e95a27b70` |
| Canonical verification profile digest | `afea8854c1b46577f7870cb69e1c0545dec14bc080fd7779aba3071a7243faa1` |

All eight upstream manifest entries were checked for size and SHA-256 at collection. The upstream README and reference runner are omitted here. The two implementations use the documented synthetic selector rule. The upstream runtime source is included verbatim as `evidence/runtime.py.txt` to bind its identity. Neither implementation imports or executes KVRM. Run 02 does not supply the runtime to the evaluator. A bundle containing all three cases is public, so withholding is an experimental condition.

This is a fixture-specific experiment with an unsigned v0.1 receipt. Its scope is verification coverage under the supplied evidence. Issuer identity, actual historical execution, money movement, origin of the software and general ERC-8404 conformance remain outside scope. The records describe what this checker evaluates. A receipt by itself cannot prove that a past process ran.

## Attribution

- Robert Price, KVRM. The evidence files, upstream manifest and expected KVRM output retain the [MIT license](licenses/KVRM-MIT.txt).
- [RVR adapter at 6c0f91d](https://github.com/pipavlo82/recomputable-verification-receipts/tree/6c0f91d0ab53895b279127aa642953bf559cda9d/conformance/erc8404-1325d22d/package). The generic manifest schema is unchanged. The profile envelope was adapted for this experiment with new semantics, constraints, contracts and vectors. See [Apache-2.0](licenses/RVR-Apache-2.0.txt).
- ReceiptOS / @pipavlo82. AI assistance was used to implement the checks, run the comparison and prepare this report.
