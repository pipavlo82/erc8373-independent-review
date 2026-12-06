# Reproduce — ERC-8547 Independent Conformance Corpus

Run from this directory with Python 3.12+ and `pycryptodome` available.

```powershell
cd D:\PAVLO HQ\Workspaces\erc8547-erc8373-interop-20261206\conformance-review-20261206
python -m pip install -r requirements.txt
python independent_conformance.py
python independent_conformance.py
python -O independent_conformance.py
```

The two normal runs and the optimized run must each report:

```text
derived: 24/24
public: NORMATIVE_CONFORMANT
```

`independent-results.json` is regenerated locally. It is not used as an oracle on a later run; the oracle is the code path in `independent_conformance.py` plus the normative derivation recorded in `NORMATIVE_OBLIGATION_MATRIX.json`.

## Hash and manifest checks

```powershell
Get-FileHash -Algorithm SHA256 .\raw\erc-8547-f02f728.md
Get-FileHash -Algorithm SHA256 .\raw\erc-8547-vectors-f02f728.json
Get-FileHash -Algorithm SHA256 .\raw\erc-8373-master.md
Get-FileHash -Algorithm SHA256 .\raw\erc-8004-master.md
Get-Content .\SHA256SUMS | ForEach-Object { if ($_ -match '^([0-9a-f]{64})  (.+)$') { $h=(Get-FileHash -Algorithm SHA256 $matches[2]).Hash.ToLower(); if ($h -ne $matches[1]) { throw "hash mismatch: $($matches[2])" } } }
```

`requirements.txt` pins only the independent hash primitive used by the oracle. The script does not import a validator, browser client, author schema or author expected-result implementation. No live system, blockchain transaction or private key is needed.

## Interpretation

Do not convert `unknown` to `false` or `true`. The corpus compares the public vector fields only after its own derivation. `SPEC_AMBIGUITY`, `NOT_ESTABLISHED` and `NOT_RUN` are separate outcomes; an unavailable check is not a pass.

