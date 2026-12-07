# ERC-8004 Request-Binding Combined-v1 Follow-up Review

**Reviewed upstream commit:** `3e8b2502406c28e6120c1ed7fb8196e8225630ed`  
**Parent:** `9bd81c04fe599df806acc7affe3c38bd3911b481`  
**Review mode:** additive, read-only, isolated local checkouts  
**Scoped verdict:** `APPROVE_SCOPED_WITH_OPEN_COMBINED_V1_QUESTIONS`  
**Production verdict:** `HOLD`

## Scope and provenance

The review used a fresh checkout of `achemperety/exactzk-zk-inference-escrow` at the full pinned commit above. The project submodules used by the focused Solidity harness were pinned separately in `SOURCE_PINS.json`. Foundry was run in `ghcr.io/foundry-rs/foundry:stable@sha256:043752653d5be351c71709091b3db97c4421c907eb40ea294195e7f532aadf46`, reporting Forge `1.5.1-stable`, commit `b0a9dd9ceda36f63e2326ce530c10e6916f4b8a2`, with `solc 0.8.28` selected by Foundry.

The exact parent-to-HEAD diff contains the proposed `combined-v1` profile and controls, `CanonicalDocumentReader.sol`, the second provenance-integrity path, `.gitattributes`, and harness/documentation updates. No upstream file was changed.

## Frozen corpus and regression replay

The seven original request-binding vectors and the two `combined-v0` files are byte-identical between `9bd81c04fe599df806acc7affe3c38bd3911b481` and `3e8b2502406c28e6120c1ed7fb8196e8225630ed`. Their individual SHA-256 values are recorded in `SOURCE_PINS.json` and recomputed in `platform/corpus_byte_identity.json`.

`provenance/TEST_VECTORS.sha256` is deliberately not byte-identical: it adds pins for the two new `combined-v1` files. That is a manifest revision, not a silent rewrite of the frozen v0 corpus.

Command, run in the pinned checkout and the Foundry container:

```text
forge test --match-path test/erc8004-request-binding/RequestBindingVectors.t.sol -vvv
```

Observed result: **21 passed, 0 failed, 0 skipped**. This includes the seven original vectors, the ten v0 controls, RB24–RB26-relevant integrity assertions, the seven v1 controls P6/P7/N6–N10, profile/folder coverage, provenance coverage, and the four path-separator inputs.

## Independent v1 semantic oracle

`oracle/independent_v1_oracle.py` is a separate Python model. It does not import Solidity or Foundry. It preserves decoded JSON member names, distinguishes integer tokens from fractions/exponents and strings, requires an object root, enforces the proposed required-field rules, and checks the proposed 20-byte validator form.

The model matched all seven supplied v1 expected decisions: P6 and P7 were accepted; N6, N7, N8, N9 and N10 were rejected as parse failures. Fourteen additional model-level fixtures exercised exact 20-byte validator acceptance, 19/21-byte and non-hex rejection, malformed JSON, nested duplicate names, escaped names, decoded duplicate names, string/fraction/exponent/negative numeric forms, and trailing garbage. These are model controls, not deployed-implementation evidence.

## Integrity paths and physical mutations

The two independent integrity paths are:

1. `_runVector` at `RequestBindingVectors.t.sol:333–336`, binding each seven-vector document to `combined-v0.vectorSha256`.
2. `test_vector_files_match_provenance_pins` at `:223–225`, recomputing every corpus JSON file against `provenance/TEST_VECTORS.sha256`.

The mutation results are intentionally separated by detection mechanism:

| ID | Physical mutation | Forge result | Static hygiene | Classification |
| --- | --- | --- | --- | --- |
| RB24 | Remove `_runVector` hash assertion; append one ASCII space to vector 01 | 20 pass / 1 fail at the provenance test | failed pinned-file check | `KILLED_SEMANTIC` |
| RB25 | Remove provenance comparison; append one ASCII space to vector 01 | 20 pass / 1 fail at vector 01’s v0 hash assertion | failed pinned-file check | `KILLED_SEMANTIC` |
| RB26 | Remove both assertions; append one ASCII space | 21 pass / 0 fail | failed pinned-file check | `SURVIVED_RUNTIME; KILLED_STATIC_HYGIENE` |

RB26 is not counted as a semantic Forge kill. The independent static hygiene path catches the byte mutation. The mutated vector hash was `dfeaa3b535e96062196171284863f5417e554263c1aff76a769f0af651f54cab`, versus the pinned `c3c24389fa112cc91dcad0bec68735bd79c91a58c730c259e1d063cca0085b1a`.

The earlier physical counterexamples were also re-applied where their source context remains valid on this HEAD: RB11 (path separator), RB12 (missing chain refusal), RB14 (agent binding), RB21 (tampered expected result), RB22 (control count), and RB23 (unexpected JSON file). Each was killed by a focused assertion or integrity guard; their exact diffs and raw runs are retained under `diffs/` and `logs/`. Obsolete RB17–RB20 source-context patches were not falsely relabeled: their corrected equivalents are represented by RB24–RB26 and the v1 controls.

## Platform byte stability

Fresh native Windows and WSL checkouts were made with `core.autocrlf=true`. All twelve target vector/profile/manifest files had identical SHA-256 values across the two checkouts. `.gitattributes` marks the vector tree and provenance SHA-256 files `-text`, preserving exact bytes. Non-target shell and Solidity files are CRLF in these autocrlf-enabled checkouts; therefore the raw `bash scripts/hygiene_scan.sh` command is not portable from a CRLF checkout. The static hygiene replay used an LF-normalized disposable script stream and is recorded as such; this normalization did not alter any committed file.

## Open questions and nonclaims

The proposed combined-v1 JSON explicitly leaves optional root duplicates, nested duplicates, first-versus-last value selection, JavaScript precision above `2^53-1`, EIP-55 checksum policy, encoding/BOM/UTF-8 details, serialization policy, and nesting depth open. The review preserves those as open questions. It does not convert the reader’s current behavior into additional normative requirements.

The review establishes scoped reproducibility of the supplied harness, frozen v0 compatibility, the listed v1 controls, model-level expected outcomes, and the two integrity paths. It does not establish deployed validator conformance, complete combined-v1 semantics, common-oracle independence across all architecture columns, authenticated historical-state completeness, production readiness, or full security.
