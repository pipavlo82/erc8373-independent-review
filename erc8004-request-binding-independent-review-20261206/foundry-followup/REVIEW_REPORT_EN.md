# ERC-8004 Request-Binding Independent Review — Foundry Follow-up

Date: 2026-12-06  
Scope: additive follow-up to the preserved review package; no upstream or frozen-artifact changes.

## Verdict

The original Solidity request-binding harness was independently executed in an isolated Foundry environment on frozen repository commit `3814e28f9b3038896ead3af796a6d5f66f1c9a49`.

Final Solidity result on Linux/WSL: **PASS — 8/8 tests, 0 failures**. The seven named vector tests each execute the three original architecture columns (`control`, `payloadBinding`, and `keyedRegistry`), giving 21 vector-column executions. All assertions passed, including the folder-coverage guard.

The independent Python reference model also matched the supplied expected fields for all three original columns: 7/7 per column. There is no observed semantic divergence between the Solidity harness and the Python model through the common expected-result oracle.

The fourth combined architecture remains **MODEL_CONFORMANT / IMPLEMENTATION_NOT_ESTABLISHED**. It was not added to, or claimed to be implemented by, the original Solidity harness.

## Frozen inputs and isolated environment

The source repository was checked out at `3814e28f9b3038896ead3af796a6d5f66f1c9a49`. The reference registry is pinned to `b9e466c250744a7e06b13dff9d3c2844ed64f825`. The harness, helper contracts, and seven-vector corpus were copied without edits; their hashes are recorded in `SOURCE_PINS.json`.

The repository's `foundry.toml` was used unchanged. Relevant compiler settings are `solc = 0.8.28`, `evm_version = "osaka"`, optimizer enabled with `1_000_000` runs, `via_ir = true`, `bytecode_hash = "none"`, and metadata disabled. The isolated Foundry runner is v1.10.1, commit `7c15a1dd0ca75f2b4d6d7961ac55aacbe5cf6378`; platform asset hashes are recorded in `SOURCE_PINS.json`.

The targeted dependency closure includes the repository's pinned Forge Std, ERC-8004 contracts, OpenZeppelin contracts, OpenZeppelin upgradeable contracts, and the nested OpenZeppelin v5.4.0 commit required by the repository remappings. No dependency was edited.

## Execution results

The exact README command was run in the isolated project:

```text
forge test --match-path 'test/erc8004-request-binding/*' -vv
```

On Linux/WSL the result was:

```text
Ran 8 tests ...
8 tests passed, 0 failed, 0 skipped
EXIT_CODE=0
```

The seven vector functions passed:

`test_01_copied_hash_same_validator`, `test_02_copier_chosen_validator`, `test_03_distinct_hash_recovers`, `test_04_open_registration`, `test_05_missing_agent_id`, `test_06_mismatched_chain_id`, and `test_07_mismatched_validator`.

The Solidity harness does not emit its internal per-column result objects. Instead, each vector function runs all three columns and asserts each step, decision, request state, list, and summary against that vector's supplied expected fields. Therefore the Solidity/Python comparison is a common-oracle comparison, not a byte-for-byte trace comparison. The Python model independently derives outcomes before inspecting expected fields; its detailed output is preserved in `replay_results.json`.

After the first successful Linux run, the same command was repeated with Foundry `--offline`; it again returned 8/8 passed with exit code 0. This confirms that the final replay did not depend on a live compiler/dependency fetch.

## Platform divergence and resolution

The same isolated dependency-closed project was first run with the Windows Foundry binary. The seven named vector tests passed, but `test_every_vector_in_the_folder_is_run()` failed with `missing vector file 01-copied-hash-same-validator`. The failure is a path-separator portability issue: the guard searches for `/name.json`, while Windows `vm.readDir` returned paths using Windows separators. This was a harness/platform diagnostic, not a vector semantic failure. The Windows log is preserved separately.

The Linux/WSL run used the same Foundry release, frozen source, compiler setting, dependency pins, corpus, and expected fields. Its forward-slash paths allowed the guard to pass. This resolves the prior Forge-availability limitation and establishes a clean full-harness result at the frozen pin. The Windows portability observation remains documented and is not silently discarded.

## Comparison with the independent Python model

For each of the seven vectors, the Python model reported `vector_match: true` for `control`, `payloadBinding`, and `keyedRegistry`. The Solidity harness passed the corresponding vector function, which asserts all three columns. The follow-up comparison therefore records 21/21 Solidity column executions and 21/21 Python expected-result matches, with zero reported divergences under the shared vector oracle.

This does not establish that the Python model and Solidity implementation are independent of every shared assumption: both consume the published expected fields, and the Solidity harness itself is designed to validate those fields. The report preserves this common-mode limitation.

## Combined architecture boundary

The combined architecture — registry-level `(agentId, requestHash)` separation plus validator-side payload checks — remains supported only by the isolated Python reference model and its six positive controls from the original review. The new Solidity evidence covers only the three existing columns. No implementation-level combined-architecture conformance is claimed.

## Nonclaims and unresolved guarantees

This follow-up does not test a live deployment, a blockchain, a production validator, URI/content authenticity, canonical payload schema adoption, universal validator compliance, or historical-state completeness. It does not establish production readiness or complete security of ERC-8004 request binding. No upstream file, corpus file, expected outcome, dependency, PR, or previous evidence ZIP was modified.
