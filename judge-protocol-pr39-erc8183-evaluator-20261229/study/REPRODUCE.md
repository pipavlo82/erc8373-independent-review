# Replay the evaluator tests

## Verify the supplied evidence

Run from this folder with Python 3.10 or later. The verifier uses only the standard library.

```sh
python3 -IB checks/verify.py
```

It checks the inventory and SHA-256 manifest, identifies the upstream tests and their results on each revision, checks the six distributions and every expected failure, compares the default path with the original, verifies the seven controls and reconstructs both CSV files from each revision’s logs. Integrity against the supplied manifest does not establish authorship.

## Rebuild from Git objects

Tested on Ubuntu 24.04.2 under WSL2 with Python 3.12.3, Bash, GNU tar, Git, Forge 1.7.1 and native solc 0.8.28. Compiler and binary hashes, dependency commits and tree IDs are recorded in [summary.json](evidence/summary.json). Fetching source requires network access unless the objects are already local. The replay itself uses local Git objects and Forge offline mode.

```bash
export LAB="$(mktemp -d)"
git clone --no-checkout https://github.com/vijaygopalbalasa/judge-protocol.git "$LAB/judge"
git -C "$LAB/judge" fetch origin refs/pull/39/head
git -C "$LAB/judge" checkout --detach 8c1fd8418a6c19785ffaa6fcc0a6a2a77aa9cba4
git -C "$LAB/judge" submodule update --init -- contracts/lib
# Set SOLC to the absolute path of native solc 0.8.28 if it is not on PATH.
bash checks/replay.sh "$LAB/judge" "$LAB/master" master
bash checks/replay.sh "$LAB/judge" "$LAB/pr39" pr39
```

The two labels select fixed commits, including when master advances. The runner checks the expected Git tree and exports each pinned dependency to a new directory. If you have separate dependency clones, set `LIB_SOURCE` to the folder containing `forge-std`, `openzeppelin-contracts` and `openzeppelin-contracts-upgradeable`. The output directory must be new and outside a Git checkout. Use a different path for each run.

## Read the results

1. Both full project suites exclude the review fixtures. The separate profile runs include the 10 local Judge checks, 21 harness tests and 20 skipped fork tests.
2. The original and default fee suites each deliberately return exit code 1. Exactly 17 failures must report the expected payment discrepancy. Any different failure is an error.
3. The profile patch adds the hook. The unchanged adapters must still produce the same 17 failures. After the adapter example patch, all 58 applicable checks and all six distribution checks must pass. The zero-fee cases each skip one check.
4. The 20 chronological checks compare call orders, accepted verdicts, status, terminal event and balances. The fixture checks the event emitter and job ID. The control run selects only the seven `test_Plan_*` tests.

Use `python3 -IB checks/verify.py master "$LAB/master"` or `python3 -IB checks/verify.py pr39 "$LAB/pr39"` to recheck fresh outputs. Wall times, gas measurements and output order can vary. Forge repeats failures at the end of a log. The verifier counts only the first occurrence of the report.

## Apply the proposed change separately

From the top of a clean checkout at either pin, use `git apply --check /absolute/path/to/checks/profile-credits.patch` before applying it. The patch changes the profile and the documentation. The second patch applies only after copying the supplied `ReviewFees.t.sol` to `contracts/test/evaluator/`. The replay script does both in a temporary export.
