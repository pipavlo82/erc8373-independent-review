# Izar consolidation and sweep limits · EIP-8483

[Results by case](study/results/state-checks.json) · [Test counts](study/results/summary.json) · [Reproduction instructions](study/README.md) · [Download ZIP](EIP-8483-Izar-PR6149-20270101.zip) · [ZIP checksum](EIP-8483-Izar-PR6149-20270101.zip.sha256)

Pavlo Tvardovskyi (@pipavlo82) · 1 January 2027 UTC · Local reproduction with OpenAI Codex

**All four additions in [ethereum/consensus-specs PR #6149](https://github.com/ethereum/consensus-specs/pull/6149) passed on both `minimal` and `mainnet`.** I also tested two existing cases where the consolidation target's registration changes before the Heze to Izar transition. In both, the source retained its entire 2,048 ETH balance.

## Runs

| Source and scope | minimal | mainnet |
|---|---:|---:|
| [Master at 96c24f0b](https://github.com/ethereum/consensus-specs/tree/96c24f0bf94be8d38c7e116b8fa94e05d41c4e95) · two existing tests | 2/2 | 2/2 |
| [PR head 9be6f39a](https://github.com/ethereum/consensus-specs/tree/9be6f39abe580597c7e369d689a6650de926aaa0) · four added tests | 4/4 | 4/4 |
| Master with the PR applied locally · all six | 6/6 | 6/6 |
| Same local tree · both affected test modules in full | 17/17 | 17/17 |

There were no failures, errors or skips. The full modules include the six selected cases. The runs overlap and their counts should not be added.

## What moved at the fork

The [six upstream tests](study/source/cases.json) produced the same observations on both presets. The table uses ETH except where marked. The [machine-readable results](study/results/state-checks.json) give balances in Gwei.

| Case | Precondition | Observed after the transition |
|---|---|---|
| C1 · existing | A targets B, then B targets C | A kept 2,048. Only B's own 1,024 moved to C. |
| C2 · existing | B re-registers in slot 1 after the finalized slot 0 | A kept 2,048 and B kept 1,024. |
| C3 · PR | Target balance is 1 Gwei above its maximum effective balance | No balance moved. |
| C4 · PR | Source has 100, with 30 pending withdrawal | 70 moved to the target and 30 stayed at the source. The pending entry disappeared. This test does not establish a withdrawal payout. |
| C5 · PR | Pending withdrawal exceeds the source balance by 1 Gwei | No balance moved. |
| C6 · PR | Compounding credential with thresholds 1, 31, 32, 8,192, 8,193 and 65,535 | The two endpoints 32 and 8,192 were accepted. All four out-of-range inputs yielded the 2,048 default. |

## How to check the evidence

After extracting the ZIP, run `python verify.py` with Python 3.10 or later. This checks the 107 file digests, 14 JUnit reports and 24 pairs of pre/post state files offline. For a fresh run, follow [the Linux or WSL2 instructions](study/README.md). A [clean repeat](study/logs/confirmation.log) reproduced the saved state digests.

The PR was based on `fcc2faa420e03a279afd49b439e8cc03d510c324`. I applied its [unchanged test diff](study/source/6149.patch) to the master revision above using `git merge-tree`. The local tree ID was `21948a428d88b060fc35f2fb4a762328997c40e0`. The generated Heze and Izar modules matched master on both presets. See [revision and toolchain details](study/source/metadata.json) and the [upstream snapshot](study/source/upstream.json).

For each case and preset, I compared the original run's compressed pre-state and post-state with their counterparts from the combined tree. **All 24 pairs matched byte for byte.** The [state reader](study/read_states.py) used the project's SSZ types, checked each validator balance and verified the total across 64 validators on `minimal` and 256 on `mainnet`.

These are synthetic states from the Python consensus specification. The results cover the [Izar fork transition](https://github.com/ethereum/consensus-specs/blob/96c24f0bf94be8d38c7e116b8fa94e05d41c4e95/specs/izar/fork.md#L164-L231) in the context of [EIP-8483](https://github.com/ethereum/EIPs/blob/13161a65002e280aa3de6bf331b3dd32a3c25258/EIPS/eip-8483.md). The scope excludes live network behavior, conformance of an independent client and the author's separate mutation experiments.

The four new tests and the archived patch are from [@ChinmayGopal931's PR](https://github.com/ethereum/consensus-specs/pull/6149/files). The upstream [license](https://github.com/ethereum/consensus-specs/blob/9be6f39abe580597c7e369d689a6650de926aaa0/LICENSE) is CC0-1.0. The [archive manifest](study/SHA256SUMS) covers the files under `study/` other than the manifest itself.
