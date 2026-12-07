# ERC-8547 Phase 4 Independent Review

Additive publication for ERC-8547 PR #2319, reviewed at:

`f8eb9bd0d43b8a56b39540de5308965097fbc690`

Base/merge-base and ERC-8373 source pin:

`82c4965764958e97a2d8bcd67e347d8c964bd4f3`

## Authoritative artifacts

The original Phase 4 package is preserved for historical provenance:

`ERC8547_ERC8373_PHASE4_INDEPENDENT_ADVERSARIAL_EVIDENCE.zip`

SHA-256: `f2ff7d77d14f54991c027da270b1ce4c2e6883de2fcd281e9a5ce4d61be15cc1`

The final consistency correction is authoritative where it supersedes the original report:

`ERC8547_ERC8373_PHASE4_CONSISTENCY_CORRECTION_FINAL.zip`

SHA-256: `fea30747ebaf6b874cc24383010a08e25f629c063643a0c6cf74304e8f3e1041`

It corrects the matrix count to **8 RESOLVED / 3 PARTIALLY_RESOLVED**, corrects ERC-8547 attribution to Alexandros Titonis, records that `eth_hash.auto` used the PyCryptodome backend, and adds a genuinely independent pure-Python Keccak replay. It excludes generated `__pycache__` and `.pyc` files.

The separately readable authoritative report is `REVIEW_REPORT_EN_CORRECTED.md`. The original report remains inside the historical ZIP and is not rewritten.

## Scoped findings

Verified in scope: historical f02f728 replay (24/24 + 4/4), leaf replay (5/5 across independent Keccak backends), authority fixture oracle (18/18), source-relative controls (9/9), and 17/17 executable model/fixture mutation kills.

Not established: full RFC 8785 execution, deployed registry enforcement, authenticated ownership history, global completeness, live ML-DSA verification and deployed conformance. The historical Phase 1 `UNEXPLAINED_SURVIVOR` is preserved; no equivalent-survivor claim is made.

Overall verdict: **ITERATE / Production HOLD**.

## Reproduction

After downloading either ZIP, verify its SHA-256 and CRC, extract it, then run from the extracted correction package:

```powershell
python -B leaf_independent.py
python -B -O leaf_independent.py
```

Expected leaf result: `5/5` in both modes. Each package carries its own `SHA256SUMS`; exact manifest coverage and clean extraction are required. No upstream ERCs, blockchain state or production systems are modified by this publication.
