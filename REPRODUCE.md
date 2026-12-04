# Reproduce the published review

Requirements: Python 3.12 (standard library); for Solidity, Foundry v1.7.1 on PATH. No wallet or credentials are required.

```sh
git clone https://github.com/pipavlo82/erc8373-independent-review.git
cd erc8373-independent-review
# For immutable reproduction, checkout the publication commit supplied with the report.
python replay_public.py --solidity
```

The command verifies the publication manifest, downloads the **unchanged original** ZIP from the tagged release, verifies SHA-256 `1c1c3c9f302318fe1b415df3ec15740547f8cdb95d5b304c4c5d9b028e0eba58`, extracts into a temporary directory, verifies 3138/3138 historical payload hashes, and runs the historical Python replay, new minimal counterexamples and 34 mocked Solidity tests. It never writes into the frozen archive or historical source checkout.

An already downloaded ZIP can be supplied with `--archive /path/to/ERC8373_HOLDER_CUTOFF_EVIDENCE.zip`. Omit `--solidity` for Python-only replay; the tool explicitly reports Solidity NOT_EXECUTED. Solidity compiler availability may require a download on a fresh Foundry installation. forge-std is supplied by the fixed original archive, not fetched at replay time.

Expected: 13/13 holder,41/41 historical cutoff,7/7 rotation,6/6 revocation;2700 independent temporal comparisons;13 model authority cases;73 recovery;6/6 physical mutation detections;54 historical output projections unchanged. Solidity33 historical test methods plus1 observed gap test pass. The latter is a counterexample confirming missing H support, not a holder-conformance success.

Research CI is manually dispatched through `.github/workflows/research-replay.yml`; actions are commit-pinned. A green run is scoped research evidence, not full upstream CI certification. Initial Windows-only printing failure remains archived; Linux replay does not need to reproduce the platform error.
