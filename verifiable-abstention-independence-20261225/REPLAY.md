# Replay guide

Use LF checkouts. For Git on Windows set `git -c core.autocrlf=false clone …` at clone time. The ZIP preserves the checked bytes. Run the commands below from the directory containing `replay.py`. A failed check exits nonzero.

## Minimal run

The signed experiment and the 41 local decision checks need Python 3.12 and two pinned dependencies. The original draft ZIPs are unnecessary for this part.

```text
python -m pip install -r pair/requirements.txt
python -B replay.py
```

This verifies the two manifests, replays the signatures and policy, compares ordinary and optimized Python output, runs 6 original and 10 supplemental unit tests and recomputes the ten extra witnesses. The command prints which source archives it skipped. It reads previously captured source results in regression tests. Recomputing those source rows requires the corresponding archive.

## Public v2 replay

Download the [v2-draft release asset](https://github.com/minikwave/erc-xxxx/releases/download/v2-draft/ERC-XXXX-v2-package-2026-12-25.zip) as `../v2.zip`. Save the [pinned output from post 14](https://raw.githubusercontent.com/babyblueviper1/invinoveritas/ef071d029a6278057080519da05790fa9eda8eb4/examples/verifiable-abstention-conformance-20261225/output.txt) as `../output.txt` without changing its line endings.

```text
python -B replay.py --v2 ../v2.zip --peer ../output.txt
```

The reader checks archive length, SHA-256, the manifest and the contents relevant to this experiment before comparing the outputs. The peer file is plain data. Its SHA-256 is `0f5582d04bd053b0fc413cb97bf1a56ac3df954ee4fa749513b00bd0add19f25`. The comparison collapses subcases to the corresponding top-level ID. No peer code is required.

Use `--js` to add the second signed reader. It also checks all EIP-712 source digests for any archive supplied. I ran Node 22.15.0 and ethers 6.16.0. Use the [lockfile](js/package-lock.json) in this folder.

```text
npm ci --prefix js --ignore-scripts --no-audit --no-fund
python -B replay.py --js --v2 ../v2.zip --peer ../output.txt
```

To add contract tests, place Foundry forge 1.7.1 on PATH and pass an absolute path to a native Solidity 0.8.24 compiler (`0.8.24+commit.e11b9ed9`). Replace the example compiler path for your installation.

```text
python -B replay.py --js --v2 ../v2.zip --peer ../output.txt --solc /path/to/solc
```

The runner creates an isolated temporary project, reads only the exact Solidity sources from the pinned archive, generates fixtures and runs `forge test --offline` with Cancun and 200 optimizer runs. It does not call a network or import the upstream test runner. Test versions are part of the output comparison.

## ReceiptOS Verify and RVR

For this optional check use clean Git clones and Python on PATH. The script imports the public native RVR adapter from the following pinned revisions. The test uses no network after setup.

```text
git -c core.autocrlf=false clone https://github.com/pipavlo82/receiptos-verify.git ../verify
git -C ../verify checkout --detach 6271cbc93fcc2f639f0e6d9b53e55ea6804b4ba1
git -c core.autocrlf=false clone https://github.com/pipavlo82/recomputable-verification-receipts.git ../rvr
git -C ../rvr checkout --detach 0c3bdc274c3463a8757bbca8bcc192ccc10d1f67
python -B replay.py --receiptos ../verify --rvr ../rvr
```

The [ReceiptOS Verify wrapper](https://github.com/pipavlo82/receiptos-verify/blob/6271cbc93fcc2f639f0e6d9b53e55ea6804b4ba1/src/adapters/rvr.mjs) reports a vendored source commit of `9dd36e882dd372f264b77b179130948aa5adcbde`. Its native adapter and the [standalone adapter](https://github.com/pipavlo82/recomputable-verification-receipts/blob/0c3bdc274c3463a8757bbca8bcc192ccc10d1f67/conformance/rvr-v0/adapter.py) have identical SHA-256 `03505efc8ee993f118fad2c71f706870d25de0da61a393a1f18f7b310bded235`. Both used verification profile `51f79442e96339ca45e9e6cc0c8232833efbee20e7480df00987dbc97da72948`.

The [four stored receipts](results/receipts.json) use a constant claim that [pair/results.json](pair/results.json) has SHA-256 `9231822f48b937e7ec096e47eb3db2f79dae91c8520efc36d389788b7c06b277`. The modified file replaces the final LF with one space in memory. Both parse as the same JSON.

| Saved evidence | Candidate | Claim outcome | Replay |
| --- | --- | --- | --- |
| Frozen bytes | Frozen bytes | VERIFIED | REPRODUCED |
| Modified | Modified | REFUTED | REPRODUCED |
| Unavailable | Unavailable | UNVERIFIABLE | REPRODUCED |
| Frozen bytes | Modified | REFUTED | DIVERGED |

A reproduced result can report a false claim or missing evidence. This is an artifact-level `SHA256_EQUALS` check using the public native interface. The two entry points exercise the same verification engine. The attestation experiment uses a separate policy and readers.

## Both archives and all optional checks

If you have the [original pre-criteriaHash archive](https://ethereum-magicians.org/t/30939/10), pass it as `--v1`. Otherwise omit that option. The v1 signed pair runs in either case. The two upstream packages stay separate and are excluded from the replay ZIP.

```text
python -B replay.py --v1 ../v1.zip --v2 ../v2.zip --peer ../output.txt --js --solc /path/to/solc --receiptos ../verify --rvr ../rvr
```

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| Original v1 | 32,778 | `b57ba3272e1b4ff14ed47af4bb43ab1cf5cce9e620910b2b5a43bf0932aa9db4` |
| Public v2 | 45,965 | `a3e4debb474930d3b352347c921a5a975ce3eeaebf64c770ae604f441908298f` |
| Frozen signed experiment · signed-pairs.zip | 20,303 | `c8ad4cc8f437911896d0a8a7dcfee2bf2eae2b1f7330773a4322f28f3cff6fb8` |

Source details are in [audit-v1](pair/audit-v1.json), [audit-v2](pair/audit-v2.json) and the [tagged v2 tree](https://github.com/minikwave/erc-xxxx/tree/8d3c9e94580fd8ac3a0f5c08507b8094c2e96dfc/package). Each archive has seven manifest entries plus its manifest. All eight public v2 files matched that tree. The release asset and a GitHub-generated source archive have different packaging. The reader requires the release asset.

## Interpreting the checks

- [study.py](study.py) projects the ten named fields and tests the supplemental contexts in the result files. It models the signer declaration in each original vector. For v1 it preserves V09's retained verdict and V10's legacy rejection label. V2 keeps the incoming rejection separate. The calculations are scoped to these inputs. Free text and every possible input outside this set are outside the comparison.
- [source-v2.json](results/source-v2.json) records changed fields for all 21 rule labels. I included V02/V15 alternate policies, V07 after the deadline, V10 binding variants and V11's paired receipt. A local witness counts only if its asserted field changes. In [consumer.json](results/consumer.json), apply each shallow receipt patch to `pair/v2.json`'s receipt message and the context patch to the original baseline from `case_context`. Null attestation flags select the disclosure projection. The other flags simulate a missing or accepted assertion. The A/B cases verify actual signatures.
- [Registry.t.sol](evm/Registry.t.sol) deploys locally at the expected domain address using a test creator and nonce on simulated chain 8453. The frozen test signer is used for the exact pair and clock checks. Other registry controls use a separate disposable lab identity, an ERC-1271 test double or malformed inputs. The malformed high-s check alone cannot isolate enforcement of low-s. The wallet test covers the return convention and revert path. No production wallet, external evidence, live reputation system or payment was tested.
- `signed-pairs.zip` preserves the original 12-file study. The full replay ZIP contains those same files under `pair/` plus the supplemental work and [MANIFEST.sha256](MANIFEST.sha256). Both ZIP checksums are in the repository's sibling `SHA256SUMS`. The manifest checks file integrity relative to the chosen Git revision.
