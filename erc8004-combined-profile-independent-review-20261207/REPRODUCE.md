# Reproduce the Additive Follow-up

## Source and toolchain

Use a disposable clean checkout at `9bd81c04fe599df806acc7affe3c38bd3911b481`, initialize the project submodules needed for compilation, and use Foundry `1.7.1` (the CI-pinned version). Network is not needed during replay once source and dependencies are present. Do not run mutations concurrently.

```sh
git clone https://github.com/achemperety/exactzk-zk-inference-escrow source
cd source
git checkout 9bd81c04fe599df806acc7affe3c38bd3911b481
git submodule update --init --recursive
forge --version
forge test --offline --match-path test/erc8004-request-binding/RequestBindingVectors.t.sol -vvv
```

Expected clean focused baseline: 11 passed, 0 failed, 0 skipped. The full Foundry 1.7.1 baseline from the prior campaign was 494 passed, 0 failed, 40 skipped; it is retained in the existing final package and was not needlessly rerun for this additive mutation campaign.

## Mutations

`mutations/` contains the exact diffs and `logs/` contains one serial offline run per mutation. `PHYSICAL_MUTATION_RESULTS.json` records the modified-file SHA-256, diff SHA-256, expected failure, actual failing test(s), exit code, and status. Apply only one diff at a time to a disposable checkout, run the targeted Foundry command, then restore the clean commit before the next mutation. The mutation driver used for the recorded campaign is included as `run_physical_mutations.py`; it points to the original local workspace path and must be edited only to set a new disposable `SOURCE_ROOT` when replaying elsewhere.

`KILLED` requires a compiled run and an assertion failure. `SURVIVED` means all targeted tests passed. `CRASHED` means build/infrastructure failure before assertions. `NOT_RUN` means no test was executed.

## Parser probe

The parser probe is a temporary test-only file. To repeat, copy `parser/ParserProbeFollowup.t.sol` into `test/erc8004-request-binding/`, run:

```sh
forge test --offline --match-path test/erc8004-request-binding/ParserProbeFollowup.t.sol -vvv
```

Then remove the temporary file and confirm `git status` is clean. The probe only observes Foundry VM cheatcode behavior; it is not a production validator.

## Integrity

Verify `SHA256SUMS.txt`, extract the ZIP into a new empty directory, verify the manifest again, then rerun the focused baseline from the pinned checkout. CRC and exact manifest coverage are recorded in the final report.

The clean extraction replay verified every package file against `SHA256SUMS.txt` and reran the 11-test baseline on the clean pinned checkout. The parser test is separately documented as a harness-only observation; one attempted replay from another checkout stopped during recursive submodule initialization before tests and is explicitly NOT_RUN.
