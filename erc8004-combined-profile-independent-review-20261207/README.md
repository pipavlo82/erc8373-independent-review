# ERC-8004 Combined-Profile Independent Review

This additive publication records an independent, scoped review of the experimental `erc8004.request-binding.combined-v0` corpus at upstream commit `9bd81c04fe599df806acc7affe3c38bd3911b481`. It is research evidence, not an ERC-8004 conformance certification. **Production HOLD.**

## Frozen evidence

- `ERC8004_COMBINED_PROFILE_REVIEW_EVIDENCE_20261207_FINAL.zip` — original final evidence ZIP, SHA-256 `7fd1d3c37445fb8f8b60f5bffbe2a0c2dd3072ae3464dac37dc49c3079044a50`.
- `ERC8004_COMBINED_PROFILE_MUTATION_FOLLOWUP_20261207.zip` — additive physical-mutation and parser follow-up, SHA-256 `a8f886c57ebe662ac84676b08603de9bd74977ad658cbc7c2b3b10a1774b21a8`.

Both archives were CRC-checked before publication. `SHA256SUMS.txt` covers every file in this directory except itself.

## Toolchain and reproduction

The physical mutation campaign used CI-pinned Foundry **1.7.1**, offline, serially in a disposable checkout. The focused healthy baseline passed 11/11 before and after mutations. RB11–RB23 were independently rerun: 13/13 were detected by assertions. The total ledger is 21/22 KILLED and one SURVIVED.

```sh
git clone https://github.com/achemperety/exactzk-zk-inference-escrow.git source
cd source
git checkout 9bd81c04fe599df806acc7affe3c38bd3911b481
git submodule update --init --recursive
forge --version   # Foundry 1.7.1
forge test --offline --match-path test/erc8004-request-binding/RequestBindingVectors.t.sol -vvv
```

For mutation replay, extract the follow-up ZIP, apply **one** diff from its `mutations/` directory to a disposable checkout, run the focused command above, then restore the exact pinned source before the next mutation. The ZIP contains per-mutation diffs, modified-file SHA-256 values, expected and actual outcomes, logs, parser probes, and the replay driver. See `REPRODUCE.md` inside the follow-up ZIP for details.

## Findings and scoped verdicts

- Registry collision prevention: **ESTABLISHED_SCOPED** for the experimental test-only keyed registry; both physical key-component removals were detected. This is not a new production registry claim.
- Validator attribution: **ESTABLISHED_SCOPED** for the test-only `CombinedProfileCheck` and its corpus.
- Domain binding: **ESTABLISHED_SCOPED** for the local agent/chain/validator checks.
- Parser admission: **ITERATE; production path NOT_ESTABLISHED**. Foundry's test VM accepts JSON string `"1"` through `parseJsonUint`, parses duplicate keys last-wins, the raw-key gate misses escaped duplicates and overcounts nested names. No production JSON request parser was found in the reviewed `src/` tree.
- Combined-profile implementation: **ITERATE**. The corpus caught 21 of 22 physical variants, but the hash-check removal survivor and parser type discrepancy prevent a broad conformance claim.

The survivor disables the test harness's vector SHA-256 assertion and appends legal JSON whitespace; the suite still passes. RB12/RB13 are detected as exact refusal-reason changes, but those isolated changes still refuse due to later zero-value equality checks; they do not independently demonstrate an authorization bypass.

## Compatibility and nonclaims

Foundry 1.10.1's previously reported 75 gas/pin failures per OS remain a separate historical compatibility finding; they are not combined-profile conformance results. This package makes no claim of full ERC-8004 conformance, production validator parser behavior, deployment safety, or execution authorization. Combined-v0 is experimental profile research, not ERC normative text.

All prior publications in this repository are unchanged; this commit adds only the directory named above. No upstream ERC change, comment, approval, merge, deployment, or transaction is part of this publication.
