# Reproduction — ERC-8553 PR #2347 O1 closeout

Run from this directory with Python 3.12 or a compatible CPython 3 runtime. The commands below do not rerun the historical 40 targeted or 42 cycle suites.

## Source pin verification

```powershell
git -C ..\ercs-b72c1110 rev-parse HEAD
git -C ..\ercs-b72c1110 diff --stat c854a3d8ff0b9acea09764e9f1953d00b4c74a44 b72c1110767904b56ca89a9a76295471533af49c -- ERCS/erc-8553.md
git -C ..\ercs-b72c1110 diff --name-status c854a3d8ff0b9acea09764e9f1953d00b4c74a44 b72c1110767904b56ca89a9a76295471533af49c
git ls-remote https://github.com/ethereum/ERCs.git refs/pull/2347/head
```

Expected head is `b72c1110767904b56ca89a9a76295471533af49c`; the delta contains only `ERCS/erc-8553.md`, with 24 insertions and 11 deletions.

## O1 controls

```powershell
python -B o1_controls.py
```

Expected result: 12/12 pass, the three exclusive dispositions `counts`, `ignored`, and `unresolved`, no signing-state change, and no oracle mismatch.

The expected outcomes in the script are a separately authored normative control table. `o1_oracle.py` is the independent decision procedure and does not import the previous ERC-8553 model or author expected fields.

## Physical mutations

```powershell
python -B o1_mutation_campaign.py
```

Expected result: 7 `SEMANTIC_KILL`, zero `DIAGNOSTIC_ONLY`, `EQUIVALENT`, `CRASHED`, `SURVIVED`, or `NOT_RUN`. The command writes exact mutant sources and unified diffs under `mutation_artifacts/` and writes `MUTATION_REPORT.json`.

## Evidence integrity

```powershell
Get-FileHash .\o1_oracle.py -Algorithm SHA256
Get-FileHash .\o1_controls.py -Algorithm SHA256
Get-FileHash .\SOURCE_PINS.json -Algorithm SHA256
```

The final package manifest is `SHA256SUMS`. The ZIP is checked with `zipfile.testzip()` and a clean extraction; no compiled Python artifacts, credentials or absolute local workspace paths are permitted.

## Nonclaims

This package does not claim implementation conformance for b72c1110, authenticated blockchain finality, authenticated historical completeness, production signer coordination, or production readiness. O3–O5 implementation limitations and the seed-identity coverage gap remain inherited from the prior evidence record.
