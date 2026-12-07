# ERC-8547 independent review of Alex Titonis’s verifier repair

**ITERATE / Production HOLD.** Alex Titonis closed all eight findings from the earlier independent audit within the pinned historical replay. The repaired verifier runs 115 distinct checks on the exact December 4 evidence. It rejects all 25 historical negatives by name, including the eight previously accepted cases, after the mutation harness recomputes the manifest on scratch copies. Keep the repaired verifier scoped to the pinned evidence. The broader parser, representation and completion checks still have gaps. [Alex Titonis’s repair](https://github.com/alextitonis/flyai-sdk/commit/dd70b898e9806e53d8ec336036fcba796608267e)

The [evidence ZIP](ERC8547_FLYAI_DD70B89_TARGETED_FOLLOWUP_EVIDENCE.zip) preserves the original report and full raw logs. References to raw logs below name their paths inside the ZIP.

## Provenance and baseline

| Item | Result |
| --- | --- |
| Original source | `ce98c4e03fd70c9670ce5eefd3b5b66ea922926e` |
| Repair source | `dd70b898e9806e53d8ec336036fcba796608267e`, direct child of the original |
| Exact changes | `verify.py`, `README.md`, and two corresponding hash rows in `SHA256SUMS`. All ten evidence data blobs are byte-identical. |
| Blob and manifest audit | Both input trees have 13 exact Git blobs and 12 exact manifest entries. The full Git diff applied to a scratch copy with LF preserved and produced the exact new tree. |
| Original publisher baseline | 107/107 distinct passing checks, exit 0, frozen stdout reproduced |
| Repaired publisher baseline | 115/115 distinct passing checks, exit 0, zero skips, exact ordered baseline trace |
| Independent baseline | Both prior independent verifier copies replayed 164/164 assertions with byte-identical stdout |

The 115 checks comprise two file checks, 73 attestation checks, 27 tree and proof checks, seven anchor checks and six Bitcoin checks. The inventory compares the actual IDs and statuses rather than the publisher’s summary. The healthy baseline also reproduces the original ordering of the repaired trace. The separate identity gate accepts reordered traces with the same exact unique IDs, which preserves the input-row-order control. [Source pins and Git blobs](SOURCE_VERIFICATION.json) · [Exact Git diff](PUBLISHER_SOURCE_DIFF.patch) · [Executed assertion inventory](ASSERTION_INVENTORY.json)

## Fixed controls and controlled dependencies

| Historical negative campaign | Named failures | Accepted | Crashed |
| --- | ---: | ---: | ---: |
| Original publisher | 16 | 8 | 1 |
| Repaired publisher, frozen manifest | 25 | 0 | 0 |
| Repaired publisher, sandbox-recomputed manifest | 25 | 0 | 0 |

The frozen-manifest run measures the outer file gate. The scratch manifest lists the changed files’ new bytes to isolate each semantic assertion. The signed bytes, pinned transaction, canonical daily root and archived manifests stay fixed. The equivalent input-row reorder survives in the repaired semantic lane because the tree sorts by fly ID. The authentic, unchanged manifest still detects the reordered file’s bytes. The older historical survivors keep their existing classifications.

| Previous acceptance | Repaired named witness |
| --- | --- |
| Proof table order | Published leaves must be in fly-ID order and match the recomputed leaves row by row. Reordered proofs also fail their position checks. |
| Leaf-version label | Day tree requires `pq-leaf-v1` and fly-ID order. |
| Transaction nonce with unchanged recorded hash | Signed EIP-1559 bytes must re-encode to the pinned hash and recover the sender. |
| Event day topic, event log index and event root data | Three separate cases fail the pinned `Posted(day, root, flies)` event check. |
| Historical call block and target | Two separate cases fail the pinned `rootOf` call check. |

Swapped paths and incorrect left/right flags fail the named proof checks. The trailing OTS byte, which crashed the old verifier, now fails the named OTS checks and exits 1. Both CRLF forms reproduce. The original four-file conversion reproduces the historical altered bytes. The repaired verifier reports the LF violation and wrong timestamp commitment even after sandbox manifest recomputation.

With `pycryptodomex`, `opentimestamps` or `python-bitcoinlib` removed individually, the old publisher exits 0 after 105 successes and an OTS skip. Its missing PyCryptodome and dilithium-py cases crash. The repaired publisher exits 1 without a traceback in all five dependency cases. The OTS dependency handler emits two failed IDs and labels the second check as not run. Those placeholders represent a controlled failure, not executed timestamp verification. [Mutation comparison](MUTATION_COMPARISON.json) · [Raw historical outputs](ERC8547_FLYAI_DD70B89_TARGETED_FOLLOWUP_EVIDENCE.zip) in `logs/initial/historical.stdout` · [CRLF, type and dependency controls](ERC8547_FLYAI_DD70B89_TARGETED_FOLLOWUP_EVIDENCE.zip) in `logs/initial/extras.stdout`

## EIP-1559 and receipt residuals

The handwritten publisher implementation and the existing independent encoder plus libsecp256k1 agree on the exact signed and unsigned type-2 bytes, signing digest, transaction hash and recovered sender. Nine direct RLP vectors cover empty data and lists, literal zero, short and long lengths and nesting. The historical transaction hash is `0xa00bb1a24e2ee1521aaa8daa22107062c00dc228af3af322ccdc40b125de0484`. The recovered sender is `0x86c7faa0d873bab52f793e75fe34304b7a4c0f89`. [EIP-1559 signed envelope](https://eips.ethereum.org/EIPS/eip-1559) · [Cross-check and exact encodings](ERC8547_FLYAI_DD70B89_TARGETED_FOLLOWUP_EVIDENCE.zip) in `logs/initial/crypto.stdout`

- Zero or out-of-range signature scalars, high `s`, incorrect `yParity`, and a signature with no curve point at the chosen `r` all fail the named pinned-transaction check. At helper scope, the handwritten routine still returns an address for parity 2, a non-residue x coordinate and a short digest. The strict libsecp256k1 wrapper rejects those controls. The helper gaps did not yield an accepted different signed transaction under the committed hash. [Transaction checks and helper](https://github.com/alextitonis/flyai-sdk/blob/dd70b898e9806e53d8ec336036fcba796608267e/evidence/2026-12-04/verify.py#L108-L246) · [EIP-2 low-s rule](https://eips.ethereum.org/EIPS/eip-2)
- Removing `input`, using malformed chain-ID text or truncating the transaction JSON still raises an unhandled exception. Removing `gas`, supplying an integer as nonce or supplying a null access list fails a named check. These outcomes scope the publisher’s parse-error handling and are recorded separately from historical mutation detections. [Publisher parser and guard sites](https://github.com/alextitonis/flyai-sdk/blob/dd70b898e9806e53d8ec336036fcba796608267e/evidence/2026-12-04/verify.py#L227-L251)
- A zero nonce spelled `0x00` is normalized to the same signed RLP as `0x0`. A conflicting redundant RPC `v` is ignored because the verifier uses the signed `yParity` field. These are limitations of RPC representation validation and field consistency. [EIP-1474 quantity encoding](https://eips.ethereum.org/EIPS/eip-1474#quantity) · [Publisher quantity and signed fields](https://github.com/alextitonis/flyai-sdk/blob/dd70b898e9806e53d8ec336036fcba796608267e/evidence/2026-12-04/verify.py#L99-L126)
- A mismatched event `transactionIndex`, mismatched event `blockNumber`, differing receipt type and extra bloom bit are accepted after scratch re-pinning. Event index and block-number metadata are outside the tested event predicate. The bloom check tests required membership. A zero bloom and wrong event transaction hash fail by name. [Receipt and event assertions](https://github.com/alextitonis/flyai-sdk/blob/dd70b898e9806e53d8ec336036fcba796608267e/evidence/2026-12-04/verify.py#L248-L278)
- Both exact typed controls reproduce on the original publisher. The repair rejects `removed: 0` in place of `false`. It still accepts the historical call’s `chainId: 4663.0` in place of integer `4663` after scratch re-pinning. The separate already-frozen independent typed repair rejects both. [Event and call comparisons](https://github.com/alextitonis/flyai-sdk/blob/dd70b898e9806e53d8ec336036fcba796608267e/evidence/2026-12-04/verify.py#L256-L284)

## Source fault controls

The review injected these faults into disposable source copies to measure the offline completion gate’s coverage of assertion IDs, predicates and exit status.

| Scratch source fault | Publisher process | Independent exact-ID gate |
| --- | --- | --- |
| Omit one assertion | Exit 1, count failure | Rejects missing ID and count-failure row |
| Duplicate one ID at the same count | Exit 0, 115 emitted rows | Rejects duplicate and missing IDs |
| Replace one predicate with a constant under its original ID | Exit 0 on healthy and wrong-target evidence | Trace alone accepts both. The unchanged source rejects the paired wrong-target control. |
| Force success exit while retaining a failed predicate | Exit 0 with named failure visible | Rejects named failure |
| Print only the healthy summary | Exit 0, zero emitted IDs | Rejects absent assertion trace |
| Change dependency handler to skip | Exit 1, count failure | Rejects missing IDs and skip |

The count gate catches a true omission and a dependency skip. It cannot establish that every assertion was unique, or that a reported assertion evaluated the intended predicate. The manifest parser also accepts omission of a hash row. Exact membership was verified separately against the frozen Git inventory. A fail-closed external gate should pin the source and manifest bytes, require the exact unique ID set with passing statuses, and retain paired controls to test predicates. [Publisher count and exit rules](https://github.com/alextitonis/flyai-sdk/blob/dd70b898e9806e53d8ec336036fcba796608267e/evidence/2026-12-04/verify.py#L324-L327) · [Raw source mutants and reference controls](ERC8547_FLYAI_DD70B89_TARGETED_FOLLOWUP_EVIDENCE.zip) in `logs/initial/gate.stdout` · [Obligation-to-test matrix](OBLIGATION_TO_TEST_MATRIX.json)

## Evidence boundaries

The verdict is limited to the historical December 4 evidence and offline verifier at this source pin. Historical key authority, completeness, consensus finality and current deployment conformance remain **NOT_ESTABLISHED**. The historical leaves and anchor are `pq-leaf-v1` and FlyLogRoots V1. No December 8 evidence was used. The prior publication and local archives are preserved. The review remains local.
