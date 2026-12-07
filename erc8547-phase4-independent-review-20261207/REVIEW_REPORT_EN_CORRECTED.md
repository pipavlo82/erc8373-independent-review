# ERC-8547 Phase 4 — Corrected Publication-Ready Review

This is an additive correction to the frozen Phase 4 package. The original ZIP and its 90/90 manifest are unchanged.

## Corrections

The original report said **7 RESOLVED / 4 PARTIALLY_RESOLVED**. `NORMATIVE_CHANGE_MATRIX.json` contains **8 RESOLVED / 3 PARTIALLY_RESOLVED**. The report sentence was a transcription error. The corrected count is **8 / 3**.

The three partial rows are not three unresolved contradictions in the core draft:

* F02 is intentional optionality (`responseURI` SHOULD; `responseHash` conditional MUST) plus unavailable deployed consumer evidence.
* F03 and F06 are intentional extension-profile boundaries for `x-*` non-EVM sources and their member encoding.

The remaining questions are therefore profile/design and deployment-validation questions, not silently reclassified implementation defects. See `CORRECTED_NORMATIVE_CLASSIFICATION.json`.

## Attribution correction

The ERC-8547 author is **Alexandros Titonis (`@alextitonis`)**, confirmed by the pinned file front matter, PR creator metadata and all captured PR commit authors. Alex authored the ERC-8547 draft, vectors and normative revisions.

**Echo-Merlini / TMerlini** supplied ERC-8373 co-author-side observations and the independent-runs candidate corpus, derivation scripts and leaf replay. Echo-Merlini is not the ERC-8547 author.

**Pavlo / `pipavlo82`** performed the independent review and produced the oracle, controls and evidence package. **CryptoGeekPT** is not evidenced as an ERC-8547 author or contributor in the pinned PR, captured thread or Merlini corpus; that attribution belongs to separate CBAP-1 work and is removed here.

## Keccak independence correction

The original comparison of `Crypto.Hash.keccak` and `eth_hash.auto.keccak` was not genuinely backend-independent: `eth_hash.auto` resolved to `eth_hash.backends.pycryptodome.CryptodomeBackend` in this environment. The package now includes `keccak_reference.py`, a separately written pure-Python Keccak-256 permutation. `leaf_independent.py` was rerun with PyCryptodome C versus the pure-Python permutation; both match all five supplied fields. `eth_hash.auto` remains only an additional same-backend consistency check.

## Mutation boundary

The reported **17/17** result is strictly an executable model/fixture mutation campaign. It is not a physical mutation campaign against upstream ERC-8547 implementation bytes. The exact historical Phase 1 28/29 mutant bytes remain unavailable; `UNEXPLAINED_SURVIVOR` is preserved unchanged and is not classified as equivalent.

## Corrected verdict

The scoped leaf and fixture controls remain `VERIFIED_SCOPED`; full JCS execution, deployed registry enforcement, authenticated ownership history, global completeness and deployed conformance remain `NOT_ESTABLISHED`.

**Overall: ITERATE / Production HOLD.** No publication, comment, approval, merge, upstream or blockchain action has occurred.
