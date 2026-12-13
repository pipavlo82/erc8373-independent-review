# ERC-8553 × ERC-8373 Targeted Delta Acceptance Repair

This additive publication contains the sanitized V2 acceptance-repair evidence package and its byte-preserved ZIP archive. It is research evidence, not a production-readiness claim.

## Verified scope

- 40/40 targeted controls passed.
- 42/42 cycle regressions passed.
- The physical premature-recovery-lift mutation was a `SEMANTIC_KILL`.
- Both replay scripts exit 0 after clean extraction.
- The V2 change is disclosure-only: it removes a remaining absolute local Python path. It does not change the oracle, corpus, implementation, or normative conclusions.

The evidence package records O1 as `PARTIALLY_RESOLVED`, O2 as resolved at normative/model scope, and O3–O5 as `PARTIALLY_RESOLVED` with implementation conformance `NOT_ESTABLISHED`. Missing seed identity is recorded as a coverage gap. Production status remains `HOLD`.

## Contents and integrity

- `evidence/` is the unzipped sanitized package, including its exact `SHA256SUMS` manifest.
- `ERC8553_ERC8373_TARGETED_DELTA_ACCEPTANCE_REPAIR_EVIDENCE_20261212_SANITIZED_V2.zip` is the original V2 archive, copied byte-for-byte.

Archive SHA-256: `43b2f8eac3092afac599bcd06d000d347c9245c4afb9126dc804172eb9e325fc`  
Evidence manifest SHA-256: `c1278e10c42285f262fc72a040e3d3857eb6c37f86472ee3edfbafd9102426ff`

The package pins the reviewed ERC-8553 and ERC-8373 source revisions in `evidence/SOURCE_PINS.json`. Its reproduction instructions and raw results are under `evidence/REPRODUCE.md` and `evidence/raw_logs/`.

## Attribution and redistribution boundary

Attribution and source provenance are preserved in the evidence package. This publication does not claim authorship of the standards or of the original corpus. The repository is published under CC0; the bundled `@noble` source retains its upstream MIT license notices in `evidence/support/vendor/`. Only public, sanitized evidence is included: no private workspace material, credentials, or unrelated PQ Wallet research is part of this publication.

All prior repository files and archives remain outside this additive directory and were preserved byte-for-byte.

Production HOLD.
