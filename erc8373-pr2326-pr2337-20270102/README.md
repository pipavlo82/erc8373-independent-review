# ERC-8373 · Solidity cutoff and as-of annotation review

[PR #2326 results](#pr-2326) · [PR #2337 results](#pr-2337) · [Full replay ZIP](ERC8373-2326-2337-20270102.zip) · [ZIP checksum](ERC8373-2326-2337-20270102.zip.sha256) · [File manifest](SHA256SUMS)

Pavlo Tvardovskyi (@pipavlo82) · 2 January 2027 UTC · Local review with OpenAI Codex

**61/61 Forge tests passed on #2326, both alone and with the #2337 fixture.** The old fixture produced six v1 annotation mismatches. All 30 corrected annotations matched the Python implementation and both tested v1 Solidity revisions. I have no objection to either PR leaving draft.

## PR 2326

[Review comment](https://github.com/ethereum/ERCs/pull/2326#issuecomment-8310228790) · [Solidity head 6451f1e2](https://github.com/ethereum/ERCs/tree/6451f1e2cee7a3dbae0b332e60b5bf74eb4f706a/assets/erc-8373) · [Forge log](results/p2326.txt) · [Combined log](results/joint.txt) · [ABI comparison](results/abi_delta.json)

**What happens exactly at the holder date?** A binding is anchored at 100, activates at 800 and declares a holder cutoff of 500. The consumer cutoff is 1000. An artifact anchored at 500, with no companion, remains `pre_baseline` in both profiles.

| Holder date | v1 | v2 |
|---|---|---|
| 500 | ADMIT with `C_eff = 1000` | REJECT with `C_eff = 500` |
| Absent | ADMIT with `C_eff = 1000` | ADMIT with `C_eff = 1000` |

The [additional Solidity test](tests/ReviewBoundary.t.sol) checks 130 combinations in one [separate Forge test](results/boundary.txt). It covers two profiles, five holder settings (absent, 50, 100, 500, 1100) and 13 artifact times (99, 100, 101, 499, 500, 501, 600, 799, 800, 801, 999, 1000, 1001). Its assertions cover the applicable cutoff, admission, evidence, reason, rule and resolved binding.

| Published vectors | Solidity | Python |
|---|---:|---:|
| v1 cutoff | 53/53 | 53/53 |
| v1 ignores holder date | 3/3 | 3/3 |
| v2 holder date | 19/25 exercised | 25/25 |
| v2 as-of | 30/30 | 30/30 |
| v2 revocation order | 6/6 | 6/6 |

Six malformed holder-date inputs cannot be represented by the Solidity `uint64` argument. [Python results](results/python_results.json) include those six. Solidity collapses malformed-chain details into `ChainMalformed`.

The terminal tests cover 53 of 168 cases across resolution (37/63), signer (5/23), message (7/7), transfer (0/13) and successor paths (4/62). For messages, seven decisions and five reasons match. The contract constructs the record itself, so two malformed records are represented by refused signatures. The test doubles model anchor and companion responses. This review covers the published scope and excludes a live deployment, identity transfers, fleet recovery, held rotations and finality checks.

**Migration detail.** All four `IPQKeyBindingConsumer` functions retain their ABI. The concrete v1 constructor adds `identityRegistry` and `agentId`. Callers of `markTerminal(bytes32)` need to move to `recordTerminal(bytes32,string,bytes)` with the tip's signature.

## PR 2337

[Review comment](https://github.com/ethereum/ERCs/pull/2337#issuecomment-8310229448) · [Fixture at 376b9925](https://github.com/ethereum/ERCs/blob/376b992551f8cf7f03a2d9099e2c61fc41573fb4/assets/erc-8373/pq-key-binding-v2.revocation-asof-vectors.json) · [All 30 comparisons](results/annotation_comparison.json) · [Solidity control and hashes](results/solidity_annotations.json)

I adapted the [fixture reader](tests/ReviewV1.t.sol) from #2326 to instantiate v1 and compare `decision`, `rule` and `evidence` against `whole_chain_v1`. All indices are zero-based.

| Fixture | v1 consumer | Matches | Log |
|---|---|---:|---|
| Before #2337 | #2326 | 24/30 | [Expected failure](results/sol_v1_before.txt) |
| #2337 | master at 560d1455 | 30/30 | [Master](results/sol_v1_master.txt) |
| #2337 | #2326 | 30/30 | [Combined](results/sol_v1_joint.txt) |

The old-file control must fail on exactly **0, 1, 4, 5, 19, 20**. These are the six corrected annotations. The five cases in which live v1 and v2 differ on the three fields are **11, 12, 15, 16, 23**. The distinction survives the correction.

The [Python check](tests/check_annotations.py) uses the pinned upstream `cutoff_enforce.py`. The inputs and every v2 expectation are unchanged. Removing both annotations wherever present leaves all 30 v2 outputs unchanged. Only 24 cases contain `whole_chain_rule_gives`. Cases 23–28 omit it in both versions.

## Reproduce

Run from this directory with Python 3.10+ and the ZIP present. The first command uses the standard library. The second adds Forge 1.7.1 and solc 0.8.30, both already installed locally.

```sh
python -B -X utf8 replay.py
python -B -X utf8 replay.py --solidity
```

Use `python3` where appropriate. For tools outside the default paths, supply `--forge /path/to/forge --solc /path/to/solc`. The launcher verifies the ZIP, the 393 manifest entries and the Git blob IDs of the extracted inputs. It sets the executable paths in a temporary copy and runs Forge offline. The [tests folder](tests/) exposes the review code for inspection. The ZIP retains the original Windows runner, inputs, dependency sources, licenses, evidence and the public comment text before the links were added.

I repeated the full run on [Windows](results/replay-windows.txt) and [Linux under WSL](results/replay-linux.txt) on the same machine. Both matched the four recorded JSON results. The runs share inputs and authorship. Counts overlap across configurations.

## Provenance

[Source pins](pins.json) · [Original toolchain](results/toolchain.json) · [forge-std v1.9.7](https://github.com/foundry-rs/forge-std/tree/77041d2ce690e692d6e03cc812b57d1ddaa4d505)

The comparison covers `ERCS/erc-8373.md` and `assets/erc-8373` in [ethereum/ERCs at 560d1455](https://github.com/ethereum/ERCs/tree/560d1455142130a6aa4287316e097cf10d71f0be). GitHub's two test merges used an older parent, `bc51441cd2ae805b0a2257c389b353818e125fa2`. The files in scope match the respective changes overlaid on the pinned master. The combined run overlays the 13 changed files from #2326 and one disjoint fixture from #2337. The [master](results/master.txt), [#2337 head](results/p2337.txt) and [#2337 test merge](results/m2337.txt) suites each passed 33/33.

Original review material follows the repository's [CC0 dedication](../LICENSE.md). Upstream material retains its original notices and licenses.
