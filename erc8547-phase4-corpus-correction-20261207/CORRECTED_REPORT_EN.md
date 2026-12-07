# ERC-8547 Phase 4 corrected corpus report

**ITERATE / Production HOLD.** This report supersedes the unsupported interpretations of **18/18 authority coverage** and **17/17 mutation kills** in the original Phase 4 publication. It keeps that publication's archives as historical evidence. The reviewed draft is frozen at `f8eb9bd0d43b8a56b39540de5308965097fbc690`. [Pinned draft](https://github.com/ethereum/ERCs/blob/f8eb9bd0d43b8a56b39540de5308965097fbc690/ERCS/erc-8547.md) · [Original publication commit](https://github.com/pipavlo82/erc8373-independent-review/commit/0c054d7ff1b3891ad02dd4c04298e0179008c92b).

## Why the original claims changed

Echo-Merlini identified all four defects below and supplied the independent harness and comparative binding-authority corpus. We independently reproduced the findings from the original archive. His unmodified harness later reproduced its saved output byte for byte in a network-disabled, read-only Docker container. [Original corpus audit](corpus-audit-followup-0c054d7/CORPUS_AUDIT_EN.md) · [Echo-Merlini's pinned source](https://github.com/Echo-Merlini/independent-runs/tree/0da9848d9bf8abdea2619b42ef6b4c294ce84f23/runs/2026-12-07-erc8547-pavlo-phase4-corpus-check).

1. The original runner asserted `actionTimeAuthority` alone. Forcing anchor-time or current authority to `true` separately left all 18 original checks passing.
2. The post-transfer, buy-back and A→B→A fixtures passed identical inputs. The returning-owner fixtures contained no complete transfer history.
3. The original pre-activation transfer input was already rejected by the activation timestamp. Removing the transfer left the output unchanged.
4. Of 18 documented and 18 executed IDs, six matched exactly. Twelve appeared only on each side.

The historical 17/17 ledger compared eleven assigned mutant values to expectations and hard-coded six kill classifications. Those entries remain historical records. They provide no executed physical-source mutation count.

## What the revised evidence establishes

- **74 vectors and 250 field assertions** passed in normal and optimized Python. All executed IDs matched the documented IDs exactly and in order. Thirty-two authority fixtures independently assert each of the six output fields.
- **250/250 isolated single-field mismatch controls** were detected by the actual frozen assertion runner. The final audit also physically removed one expected field, changed an expected value and skipped a comparison in a scratch copy. The original runner rejected the altered expectations through its freeze and comparison gates. The per-field audit identified the skipped comparison even though clean values alone would pass.
- **54 physical source mutations killed, one survivor, zero crashes or harness errors** in the completed campaign. Each kill reconciles to changed source bytes, an executed fixture trace and at least one observed mismatch. `reversed_interval_check` remains **SURVIVED / UNTESTED LOCAL POLICY**. The draft defines half-open coverage and mixed endpoint-type rejection, while leaving the result for `from > to` unspecified. The frozen corpus contains no reversed interval.
- **Merlini's separate corpus matched 17 cases and 24/24 pinned fields**. The independent and comparative corpora remain separate. Both detected the anchor/current always-true mutants and the old-binding revival mutant when replayed against the corrected source variants.

[Assertion matrix](ASSERTION_MATRIX.json) · [Physical mutation reconciliation](MUTATION_RECONCILIATION.json) · [Final audit and raw evidence](phase4-final-prepublication-audit/FINAL_PREPUBLICATION_AUDIT_EN.md).

## Scope and limits

The independent suite reconstructs ownership epochs from a supplied, ordered synthetic history of one identity. The return case includes Alice → Bob → Carol → Alice with explicit positions and separate old and new binding references. The fixture supplies key admission, signature and root status, and registry-resolution facts where relevant. Authenticated real-world ownership history, state completeness, production binding selection, and live registry conformance remain unverified.

The external adapter maps a strictly ordered timestamp history into synthetic positions and selects the latest supplied binding of the tested key anchored by each query time. Action and anchor can use different explicit references. That projection omits same-second transaction and log ordering and leaves production reference selection, competing histories and evidence authentication outside the comparative result. Echo-Merlini's original harness uses a SHA3 placeholder for its authority-only replay. It contributes no cryptographic verification.

The revised leaf tests validate scoped hash and proof calculations. Full JCS and wire canonicalization, live signature and anchor verification, deployed ERC-8004/8373/8547 conformance, global completeness, and production readiness remain unestablished. The separate historical Phase 1 `UNEXPLAINED_SURVIVOR` stays recorded in its original scope.
