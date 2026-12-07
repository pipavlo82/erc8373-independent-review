# ERC-8004 Combined-v0 Independent Mutation Follow-up

**Reviewed source:** `9bd81c04fe599df806acc7affe3c38bd3911b481`
**Toolchain:** Foundry 1.7.1, offline, serial mutations, disposable local checkout
**Production status:** HOLD

## Results

The targeted clean baseline passed 11/11 tests before and after the sequential mutation campaign. RB11–RB23 were independently rerun from the pinned source: all 13 were detected by assertions. This conclusion comes from our own recorded Foundry 1.7.1 runs, not from the upstream mutation table. The full mutation ledger contains 22 unique variants: 21 KILLED, one SURVIVED, zero CRASHED/NOT_RUN/EQUIVALENT in the final mutation set. Setup and probe-generation crashes are separately preserved and excluded.

The survivor is removal of the corpus byte-hash assertion followed by a legal trailing space in a vector: all 11 tests pass. This is a test-harness integrity gap. The normal RB20 one-byte vector edit with the hash assertion intact is KILLED. Do not conflate them.

Two explicit registry-key mutations (remove `agentId`, remove `requestHash`) were physically applied to the experimental `test/erc8004-request-binding/KeyedValidationRegistry.sol`; both were detected. Three required-field mutations and all-field/mismatch mutations were physically applied to test-only `CombinedProfileCheck.sol`; controls detected them. These are prototype/harness implementation results, not a claim that the production registry or an external validator was mutated.

## Parser admission

Foundry 1.7.1 accepts JSON string `"1"` with `vm.parseJsonUint`, while rejecting `1.0`, `1e0`, booleans, negative values, and null. The combined-v0 model calls for unsigned-integer required fields; string coercion is a test-helper defect against that typed intent. Foundry parsing itself is last-wins for duplicate names. The harness raw-token counter rejects ordinary duplicate required names, misses escaped spellings that decode to the same key, and overcounts same-named properties in nested objects. Identical and conflicting duplicate probes, nested/root cases, optional duplicate keys, and malformed JSON are recorded.

The actual `src/` production tree has no JSON request parser. These findings apply to Foundry test harness behavior and the combined-v0 test helper only. Production parser admission remains **NOT_ESTABLISHED**. Exact duplicate handling for decoded names, nested members, and optional fields needs explicit profile wording; broad rejection of every duplicate at every nesting level is a hardening proposal, not silently assumed normative.

## Separate verdicts

| Area | Verdict | Scope and limit |
|---|---|---|
| Registry collision prevention | **ESTABLISHED_SCOPED** | The combined-v0 test-only keyed registry and tests detect physical removal of either key component. Production registry behavior is not newly established by this campaign. |
| Validator attribution | **ESTABLISHED_SCOPED** | The test-only combined helper and corpus detect removal of agent, chain, and validator equality checks. |
| Domain binding | **ESTABLISHED_SCOPED** | Cross-agent, cross-chain, and cross-validator controls detect mismatches in the local model. No external validator deployment was tested. |
| Parser admission | **ITERATE / PRODUCTION NOT_ESTABLISHED** | The Foundry helper accepts a string for an unsigned integer and has decoded-duplicate gaps; the production parsing path is absent from this repository. |
| Combined-profile implementation | **ITERATE** | The corpus and helper have strong scoped mutation sensitivity, but the type-coercion discrepancy and hash-pin survivor prevent a broad conformance claim. |

## Normative and implementation boundaries

Combined-v0 is an experimental profile in the repository, not normative ERC-8004 text and not the earlier PR #2314 optional-field behavior. Its required fields are named `agentId`, `chainId`, and `validator`. The harness parser findings must not be attributed to a production validator. `RB12` and `RB13` are output-detectable reason changes, but the isolated mutations still refuse due to a subsequent zero-value mismatch check; they do not by themselves demonstrate an authorization bypass.

## Foundry version compatibility

The previously reported Foundry 1.10.1 full-suite 75 gas/pin failures on each OS remain a separate compatibility finding. The new mutation results use CI-pinned 1.7.1 and do not reinterpret those historical findings.

## Preservation

The existing final evidence ZIP remains unchanged at SHA-256 `7fd1d3c37445fb8f8b60f5bffbe2a0c2dd3072ae3464dac37dc49c3079044a50`. Historical vector files and source snapshots were restored byte-for-byte; the separate clean source tree was clean at the pinned commit after the campaign. No publication or upstream action occurred.

See `RB11_RB23_REPRODUCTION_MATRIX.json`, `PHYSICAL_MUTATION_RESULTS.json`, `PARSER_ADMISSION_ANALYSIS.md`, `FOUNDRY_1_10_COMPATIBILITY.md`, and `REPRODUCE.md`.

## Clean extraction replay

The final evidence package passed ZIP CRC, exact file-coverage, and all SHA-256 manifest checks after clean extraction. The targeted 11-test replay passed on the clean tracked checkout at the pinned commit. A separate fresh checkout parser run was not completed because Foundry began recursively initializing unrelated nested submodules before invoking the parser test; that attempt is preserved as NOT_RUN and is not represented as a pass.
