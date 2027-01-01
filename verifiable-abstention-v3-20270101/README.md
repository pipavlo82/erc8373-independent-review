# Verifiable Abstention · v3 and v3.1 independent replay

Pavlo Tvardovskyi (@pipavlo82) · 2027-01-01 · Local reproducibility study

The proposed A/B works with a checked evaluator signature. Using the exact signed V29 PASS, the consumer holds without an attestation. Adding a trusted, correctly bound and current signed attestation allows one consumption. A retry returns false and emits no second consumption event. This checks a policy under synthetic trust assumptions. It cannot establish the evaluator's real independence.

## Reproduce the small experiment

[Four portable inputs](results/signed-ABCD.json) include the EIP-712 domain, type strings, complete public signed inputs and expected decisions. No release downloads, Node, Solidity toolchain, wallet or network connection are needed for this part once Python dependencies are installed. From this folder in a Python 3.12 environment run

```sh
python -m pip install -r requirements.txt
python -B verify.py
```

The SHA-256 manifest covers the supplied files except itself. The standalone check validates signatures and decisions in Python. Only the full run below executes the contracts and observes the events.

| Case | Change under the same attestation-required policy | Consumer | Evidence reason | Registry call by our consumer |
|---|---|---|---|---|
| A | Signed PASS alone | HOLD | ATTESTATION_MISSING | Skipped |
| B | A plus the trusted statement | EXECUTE | Valid | First call true, retry false |
| C | B with a mismatched optional digest | HOLD | ATTESTATION_DIGEST_MISMATCH | Skipped |
| D | Signed statement with equal start and end | HOLD | ATTESTATION_INVALID_WINDOW | Skipped |

The evaluator signature comes from Minik's public V29. The signed statement uses a separate ephemeral local test signer. Only public addresses, statements and signatures are distributed. Each portable case starts from the same initial snapshot. A and B differ only by `context.attestation` in the inputs. C changes only the displayed digest. In D, the changed interval is signed over its own fields. The low-level signature checks in B, C and D all pass. Cases C and D supply the two diagnostic reasons absent from the 51-vector release. Together with the upstream seven reasons the suite exercises all nine attestation failure labels, without claiming full standard coverage.

## Pinned upstream releases

| Release | Source revision | Manifest | ZIP entries matching pinned Git blobs | Vectors | Compared output values | Author Forge suite |
|---|---|---:|---:|---:|---:|---:|
| [v3.0.0-draft](https://github.com/minikwave/erc-xxxx/releases/tag/v3.0.0-draft) | [5a521d4](https://github.com/minikwave/erc-xxxx/tree/5a521d4a99f38bd46f20d13e0b138cff66229c12/package) | 20/20 | 22/22 | 38/38 | 641/641 | 18/18 |
| [v3.1.0-draft](https://github.com/minikwave/erc-xxxx/releases/tag/v3.1.0-draft) | [a3f68e5](https://github.com/minikwave/erc-xxxx/tree/a3f68e59095bac1c88c88bc7a330a0fe74114d29/package) | 22/22 | 24/24 | 51/51 | 800/800 | 20/20 |

The first 38 parsed vectors are identical. V39–V51 preserve the 13 matching inputs and rules from [Federico's extra vectors](https://github.com/babyblueviper1/invinoveritas/blob/83d4972f77b7a69670546e581aea7efaaf2e963b/examples/verifiable-abstention-conformance-20270101/extra-vectors.json). The ten target observations from [the earlier witnesses](https://github.com/pipavlo82/erc8373-independent-review/blob/fe635086fb6b5b8a5fcef4e62277aab92ea5c63d/verifiable-abstention-independence-20261225/results/witnesses.json) hold after migration into V19–V28. The new inputs have two extra receipt fields, an explicit policy and a signer context. Evaluator addresses change in nine cases, and the independence field changes in V21. No claim of byte identity with the earlier witnesses is made.

See [the source pins](sources.json) for asset IDs, complete digests and Git blob IDs. Each manifest excludes itself and its own check log. Both files are included in the Git blob comparison. The independent reader checks ten core values per vector plus the published machine-readable nested outcomes. Each scalar including null counts once. The comparison omits commentary, notes and the explanatory consumer label. Secondary scenarios use only the provided policy, time or paired-receipt inputs, then compare the derived outcomes. The four individual V10 binding checks are supplementary. The comparison is open-book. The output counts do not measure independent rules.

## Where the evidence changes

The [published pair](https://github.com/minikwave/erc-xxxx/blob/a3f68e59095bac1c88c88bc7a330a0fe74114d29/package/erc-xxxx-v3.1.0.md#L506-L507) is a valid model experiment. The V31/V32 receipt digest is `0xaa768b33ba3cbf663699f9369a40f480c44c103125efadee813f0726e4e576a6`. Both use `context.signer` for the evaluator. Neither includes the receipt signature bytes. V32 carries a valid attestation signature. The default strict reader rejects an absent evaluator signature. Our independent pair uses a different receipt digest, `0x3f9cc73e1bbedf040d1f0e4353eafd4838967733cfe877c4ca4e02d79405a9ae`, shared by all four local controls.

Python eth-account and ethers agreed on all 51 receipt digests and 13 presented attestation digests in v3.1. Of the nine supplied receipt signatures, seven passed, one had another signer and one had high s. Of 13 attestation signatures, eleven passed, one had another signer and one had high s. The other 42 receipt rows use a modeled signer. These counts refer to rows. Some signatures recur. The clocks in V19, V29, V30 and V20 reuse one signed receipt and give HOLD, EXECUTE, EXECUTE, HOLD at the four boundary times.

## Local EVM observations

[Minik's note](https://ethereum-magicians.org/t/30939/26) records three limits on the earlier checker. This supplement tests the registry and imported interface, ERC-1271 evaluator examples and consumption behavior directly. It does not repeat Federico's 41-rule switch study. The interface and registry sources match across both releases. Only the registry is a deployable contract among those two files.

The independent Forge suite passed 81/81 on the pinned v3.1 sources.

- **51 raw ABI probes.** Each starts from an empty registry. 50 decodable receipts returned the same digest as both libraries. V41 contains enum value 3 and reverts during ABI decoding with empty data as [documented](https://github.com/minikwave/erc-xxxx/blob/a3f68e59095bac1c88c88bc7a330a0fe74114d29/package/erc-xxxx-v3.1.0.md#L268). Its off-chain structural label is `InvalidBinding`. Only V19, V20, V29 and V30 stored records when using exactly the supplied signature bytes. The others comprise 34 signature rejections, 12 structural errors and one ABI rejection. A recorded receipt may still be too early or expired.
- **14 attestation gate checks.** A test-only consumer evaluates the signed statements and the missing-statement case. It also queries the registry view for those receipts. The test gate handles the single trusted EOA policy of these fixtures. It does not provide a production verifier or an ERC-1271 attester.
- **16 behavioral tests.** These exercise the signed controls, exact time edges, first use, retry, event counts and contents, and the ordering of stored conflicts. A local ERC-1271 evaluator double tests magic value, non-magic response, revert, replay, retained state, both orders of the V11-style conflict and two attempts on a consumed request. Substituting a contract evaluator changes the receipt digest. These are additional state tests. The mock has no authority outside this run.

### One wording suggestion for the vector file

In 7 of the 16 cases with `expected.consumeResult.error = VerdictNotActionable`, the reference `isActionable(receipt)` view returns true at the given time with a fresh registry and disclosure gate enabled. They are V17 (the consumer's earlier observation), V31/V33/V34/V35/V37 (attestation policy) and V36 (finality policy). The view itself checks neither signature nor storage. Its result alone does not show that a call would succeed for an unsigned fixture.

This agrees with the [consumer/registry distinction in the draft](https://github.com/minikwave/erc-xxxx/blob/a3f68e59095bac1c88c88bc7a330a0fe74114d29/package/erc-xxxx-v3.1.0.md#L403). For the separate signed A case the consumer skips the call. On a fresh identical signed receipt a direct disclosure-only registry control can consume once. A future vector note could call `consumeResult` a consumer-model projection and record `registryCalled: false` for a policy hold. A real registry revert can then carry its own error. No existing fixture needs to change.

## Full replay

Use a clean copy. Tested on Windows with Python 3.12.10, Node 22.15.0, ethers 6.16.0, Forge 1.7.1 and local solc 0.8.24+commit.e11b9ed9 targeting Shanghai. In addition to the Python packages above, install the pinned Node dependencies and obtain the four exact inputs using GitHub CLI, or place the previously downloaded files listed in `sources.json` in a separate input directory. All subsequent checks are offline.

```sh
npm ci --ignore-scripts --no-fund --no-audit
python -B sources.py ../inputs --fetch
python -B verify.py --full ../inputs --solc /absolute/path/to/solc-0.8.24
```

The last command can use the SOLC environment variable or a local `solc` on PATH when the flag is omitted. It compiles the upstream Solidity tests and runs the upstream Python vector and signature checks in disposable directories as separate controls. The independent reader imports neither program. There is no RPC endpoint, chain fork, live deployment, economic transaction or real-world independence assessment. A complete run compares five fresh result files byte for byte.

- [replay.json](results/replay.json) contains the computed model outputs, counters, secondary scenarios and source maps.
- [supplement.json](results/supplement.json) records 13 additional controls, including optional digest omission, trust changes and time edges.
- [signed-ABCD.json](results/signed-ABCD.json) is the portable four-vector subset.
- [evm.json](results/evm.json) records independent and upstream tests, raw return classifications and read-only policy comparisons.
- [upstream-python.json](results/upstream-python.json) records four author program outcomes.

These materials were prepared with AI assistance. The portable inputs use Minik Kim's public CC0 V29 receipt. The release assets and private signing material are excluded.
