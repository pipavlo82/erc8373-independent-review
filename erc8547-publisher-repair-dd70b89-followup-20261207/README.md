# ERC-8547 publisher verifier repair follow-up

**ITERATE / Production HOLD.** Alex Titonis closed all eight findings from the previous independent audit in the pinned December 4 historical replay. The publisher verifier at `dd70b898e9806e53d8ec336036fcba796608267e` ran 115 unique checks with exit 0 and zero skips. Both independent verifiers reproduced 164 assertions. All ten original evidence data blobs were byte-identical to the parent. [Publisher repair](https://github.com/alextitonis/flyai-sdk/commit/dd70b898e9806e53d8ec336036fcba796608267e) · [Previous independent review](https://github.com/pipavlo82/erc8373-independent-review/tree/b33f970b6f348574df0257e498dde9067b6ca18d/erc8547-real-world-evidence-audit-ce98c4e-20261207)

| Scope | Verified result |
| --- | --- |
| Historical fixes | All 25 historical negative cases fail by named assertion after scratch manifest recomputation, including all eight previously accepted cases. The input-row-order survivor remains equivalent. |
| Malformed inputs | Missing transaction input, malformed chain-ID text and truncated transaction JSON still raise unhandled exceptions. The five missing dependency controls now fail cleanly. |
| Representation | A noncanonical nonce encoding, conflicting redundant RPC `v` and integral-float historical call chain ID pass their re-pinned controls. |
| Recovery helper | The pinned EIP-1559 bytes, hash and recovered sender agree with the independent path. Standalone helper tests expose parity, curve-point and digest-length validation gaps. |
| Receipt metadata | Supplemental event block number, event transaction index, receipt type and extra bloom-bit controls delimit the checked fields. |
| Completion gate | Faults injected into disposable verifier copies test assertion identity, predicate evaluation and exit handling. The count-only gate accepts a duplicate ID at the expected count. An exact-ID trace alone cannot establish that the intended predicate ran. |

The scope is the December 4 offline `pq-leaf-v1` and FlyLogRoots V1 evidence. Historical key authority, completeness, consensus finality and current deployment conformance remain **NOT_ESTABLISHED**. The publisher source retains its included MIT license. [Detailed report](FOLLOWUP_REPORT_EN.md) · [Source license](SOURCE_LICENSE.txt)

## Evidence and replay

The [evidence ZIP](ERC8547_FLYAI_DD70B89_TARGETED_FOLLOWUP_EVIDENCE.zip) is **574,305 bytes** with SHA-256 `45ac21e966ad28077db6cf142e04bda2dab62235ecf5574355bf5d8d3b1da942`. It passed CRC, exact manifest coverage for **73/73 payloads**, privacy scan and all five clean-extraction replay lanes.

- [Reproduction commands](REPRODUCE.md) · [Publication SHA-256 manifest](SHA256SUMS)
- [Source provenance](SOURCE_VERIFICATION.json) · [Full publisher diff](PUBLISHER_SOURCE_DIFF.patch) · [Pre-publication assertion and source-fault audit](PUBLICATION_AUDIT.json)
- [Assertion inventory](ASSERTION_INVENTORY.json) · [Obligation-to-test matrix](OBLIGATION_TO_TEST_MATRIX.json) · [Old/new mutation comparison](MUTATION_COMPARISON.json) · [Supplemental results](FOLLOWUP_RESULTS.json)
