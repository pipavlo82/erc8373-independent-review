# How to reproduce the measurements

Use the unzipped package for the offline check. For the compiled tests, keep the checkout and scratch directories **outside** this package. All paths below are relative to the directory containing this file unless stated otherwise.

## Check the saved evidence offline

```sh
python3 -I -B verify.py
```

On Windows use `py -3.12 -I -B -X utf8 verify.py`. This step needs only the Python standard library. It checks the file manifest, derives the five original tables and the two-revision table, compares statuses and reported reasons, checks the before-and-after balance changes and rejects nine altered inputs. It also checks the CLI and project log summaries. It does not run Solidity, retrieve network state or establish who produced the archive. The adjacent ZIP checksum can detect a changed download when obtained separately from a trusted source.

## Prepare the inputs for a new run

We used Ubuntu 24.04, Python 3.12, Git, Node.js 22.24.0, native solc 0.8.28+commit.7893614a and Foundry 1.11.0 at `a85487150c92bfc121bd8e574288c60373253c0c`. Use a new work directory. The Git objects for the three libraries and their revisions in [sources.json](evidence/sources.json) must be available locally. This script creates a scratch path with `mktemp` and keeps it for inspection.

```sh
set -eu
export SOLC=/absolute/path/to/solc-0.8.28
work=$(mktemp -d)
echo "$work"
git clone --no-checkout https://github.com/vijaygopalbalasa/judge-protocol.git "$work/judge"
git -C "$work/judge" checkout --detach a67d73a4892abdaf87a5087b0a74ae90080bf720
git -C "$work/judge" submodule update --init -- \
  contracts/lib/forge-std contracts/lib/openzeppelin-contracts \
  contracts/lib/openzeppelin-contracts-upgradeable
```

Use the same shell for the remaining commands. The runners read pinned Git archives into new directories. No local edits from the source checkout enter the tests.

## Run the two ERC revisions without a fork

Fetch the two published texts with GitHub CLI or supply byte-identical files. The script checks each full Markdown SHA-256 before extracting the two Solidity blocks. After the downloads this run needs no network.

```sh
gh api -H 'Accept: application/vnd.github.raw+json' \
  'repos/ethereum/ERCs/contents/ERCS/erc-8183.md?ref=ba3ec88fc267618bbb06c9b055c230bd56bdf1bd' \
  > "$work/old.md"
gh api -H 'Accept: application/vnd.github.raw+json' \
  'repos/ethereum/ERCs/contents/ERCS/erc-8183.md?ref=9c6e8dd3594362ca961bfdc5cb839ea4527f2f2e' \
  > "$work/new.md"
python3 -I -B checks/revision.py "$work/judge" "$work/revisions" "$work/old.md" "$work/new.md"
```

The runner adapts the reference contract name so the Judge harness can import it alongside the other implementations. It also adds a source comment. It verifies that the two hook interfaces are identical and that the only Solidity change is the deadline condition. It collects 57 rule outcomes and 14 call histories per revision. It compares the central six histories on each revision against the original experiment. This reference uses `settleBy = expiredAt`. It does not test a distinct grace period.

## Replay all ten targets

```sh
python3 -I -B checks/replay.py "$work/judge" "$work/run-46"
```

Five targets need public historical state through four networks. The defaults and heights are in [sources.json](evidence/sources.json). The BSC replay uses its `bsc_replay_url`. Supply alternate public HTTPS endpoints via `ARC_TESTNET_RPC`, `ARC_MAINNET_RPC`, `BASE_RPC` and `BSC_RPC` if needed. A header alone does not guarantee historical state availability. A rate limit or missing state can prevent a run. Inspect the scratch logs before interpreting a difference. Do not publish raw logs containing private endpoint information.

Forge uses `--offline` for compiler resolution. The forks still make network reads. The harness creates synthetic jobs in local EVMs and broadcasts no transactions. The runner expects a nonzero Forge status for suites that include recorded conformance failures. It checks each individual outcome and reason against the table. An incomplete suite fails the comparison.

The first pass pins the four heights in the fixture code. The separate generator check starts from fresh source, applies [pin-fork-heights.patch](patches/pin-fork-heights.patch), runs six pinning checks and passes the same four explicit heights to the generator. The new Markdown must match the snapshot apart from its measurement date. The five CSV files appear in `$work/run-46` alongside the capture files. On the review date a second complete run matched all five tables, the parsed observation records and the generator output including its date.

## Repeat the ancillary tests

Run in a clean shell without the optional conformance flags or RPC overrides. The CLI suite also needs Anvil from the selected Foundry release. It starts a local node.

```sh
home="$work/local-home"
mkdir -p "$home"
for tree in "$work/judge" "$work/run-46/pinning"; do
  (cd "$tree/contracts" && env -i PATH="$PATH" HOME="$home" LANG=C.UTF-8 \
    forge test --offline --use "$SOLC" --threads 4)
  (cd "$tree" && env -i PATH="$PATH" HOME="$home" LANG=C.UTF-8 \
    FOUNDRY_SOLC="$SOLC" FOUNDRY_OFFLINE=true node --test conformance/test/check.test.mjs)
done
```

To isolate the version difference, place each of the four combinations of Anvil and Forge 1.7.1 and 1.11.0 on `PATH`, keep Node and solc fixed and run the two hook tests below. The saved diagnostic output includes an extra print of the first hook test’s Forge status and reason. The version cross-check used source copies. The uninstrumented suite also reproduced the two failures on the older Forge.

```sh
(cd "$work/judge" && FOUNDRY_SOLC="$SOLC" FOUNDRY_OFFLINE=true \
  node --test --test-name-pattern 'an escrow that never calls its hook|an escrow that refuses the hook' \
  conformance/test/check.test.mjs)
```

## What is retained

* [Source revisions](evidence/sources.json) and [block metadata](evidence/block-headers.json) identify the inputs. Block pinning does not independently verify state proofs.
* [Original measurements](evidence/observations.json) and [reference reruns](evidence/revisions.json) retain observed test statuses, reasons and observer output. Raw compiler and execution traces are omitted. [Logs](evidence/logs/) retain test summaries and relevant diagnostics, with local paths removed.
* [Baseline order records](results/orders.csv) and [two-revision records](results/revision-orders.csv) give deltas relative to the funded snapshot. Suffix `1` denotes the state after the first call. Suffix `2` denotes the state after both calls. The first and second deltas are cumulative, so do not add them.
* [Earlier reference rows](evidence/previous-reference.csv) are the 12 comparable rows from a separate 100-unit Windows run. The `earlier_traces_sha256` field identifies the full earlier trace file, not the smaller extract included here.
* The source contract and the draft specification are third-party materials. [License](UPSTREAM-LICENSE.txt) and [notice](UPSTREAM-NOTICE.txt) preserve Judge Protocol attribution. [ERC-8183](https://github.com/ethereum/ERCs/blob/9c6e8dd3594362ca961bfdc5cb839ea4527f2f2e/ERCS/erc-8183.md) identifies its license as CC0.
