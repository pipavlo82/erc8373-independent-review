# EIP-8483 · Heze to Izar

[Український звіт](REPORT.uk.md) · [Pull request 6149](https://github.com/ethereum/consensus-specs/pull/6149)

Six selected tests passed on both presets in the upstream Python harness. The two original tests ran on 96c24f0b, the four additions on 9be6f39a and all six on the local integration tree. Each of the two full-module runs includes the same six tests. The mainnet preset uses local test data.

## Check the saved evidence

Extract the ZIP and run `python verify.py` with Python 3.10 or later. This uses only the standard library. It reads SHA256SUMS, validates the JUnit results, checks for skips and compares the corresponding captured state files. The manifest checks integrity, and does not authenticate the publisher.

## Repeat the experiment

Use Git 2.38 or later, Bash, Python 3.12 and uv 0.14.0 on Linux or WSL2. From the extracted directory, choose a new path for the three source trees and fresh output.

```bash
bash rerun.sh "$HOME/izar-recheck-$(date +%s)"
```

Git and uv fetch the pinned revisions and locked dependencies. The script builds all forks, runs the six targeted cases on the two original revisions and local integration with the official reference vector option, reads the resulting SSZ states, then compares the balance and digest report with the saved JSON. A second clean run of this script reproduced the report. See `logs/confirmation.log`. The optional wider regression scope can be repeated from the new directory with the following commands.

```bash
cd current-pr
dir=tests/core/pyspec/eth_consensus_specs/test/izar/fork
.venv/bin/python -m pytest -v --preset=minimal --preset=mainnet \
  "$dir/test_izar_fork_consolidations.py" "$dir/test_izar_fork_sweep_threshold.py"
```

## Evidence

- `source/` contains the exact diff, commit and tree IDs, source digests, generated module digests, case names, environment and public status snapshot.
- `results/` contains 14 JUnit XML files, exit records for regular runs and both summary tables. The six vector runs repeat the targeted cases to capture pre and post states. XML times include the local UTC offset.
- `states/` contains 48 compressed synthetic state files. The script compares each original with its integration counterpart within the same preset. C1–C2 are from upstream. C3–C6 are from the pull request.
- `read_states.py` uses the generated Heze and Izar types for SSZ decoding and checks the balance deltas separately. It is not a second consensus implementation.
- `logs/` contains pytest and build output. The ZIP normalizes the local hostname and workstation paths in logs and JUnit metadata. The state bytes, source patch, test names and results are unchanged.

No network transactions, public comments, live clients or deployment are part of this run.
