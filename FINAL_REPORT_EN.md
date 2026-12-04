# ERC-8373 PR #2304: independent publication review

**ITERATE at e4507e22fad73d57d9ac2ec7e7dca99812a1e96d. Production HOLD.**

This publication preserves the [original report](historical/FINAL_REPORT_EN.md), its 3138-entry manifest and the original evidence ZIP without rewriting their historical language, failures or identities. References there to "local only" describe the original review stage. Publication is a separately authorized step. This is AI-assisted research, not security certification.

## Findings classified by kind

| Finding | Classification | Established result |
|---|---|---|
| String holder_cutoff admitted then ignored | Confirmed implementation defect relative to integer member requirement | Canonical string passes both published admission helpers |
| Reporting C purportedly proves earlier selection | Confirmed normative evidentiary overclaim | Both post-hoc choices produce internally reproducible verdicts; no selection-time proof |
| Meaning assigned to historical opaque v1 member | Normative compatibility/design decision with confirmed behavioral change | Identical synthetic input changes ADMIT to REJECT; historical signatures were not located or forged |
| v2 profile and treatment of old statements | Unresolved design decision | No complete normative v2 implementation exists at reviewed head |
| Revoked-holder declaration retention | Design clarification / integration obligation | Full retained history keeps earlier H; pruning changes it |
| Solidity H support | Not implemented | Historical 33 tests pass; a separate gap witness observes legacy ADMIT |
| Authenticated chain-to-H integration | NOT_ESTABLISHED | Model controls use supplied evidence enums, not end-to-end crypto proofs |
| Authenticated batch route equivalence | NOT_ESTABLISHED | Synthetic route-label equality is not proof equivalence |

See [proposed narrow changes](RECOMMENDATIONS.md) and [executable minimal counterexamples](minimal_counterexamples.py). The original matrix's F6 REFUTED denotes the hypothesis of current holder-semantic Python/Solidity equivalence, not all historical Solidity behavior.

## Reproduced scope

13/13 holder, 41/41 historical cutoff, 7/7 rotation and 6/6 revocation vectors; 1500 independent applicability checks and 1200 independent temporal comparisons; 13 authority-model controls and 73 recovery cases. Six physical operators (five originally requested plus display-only H) produce explicit semantic failures; no survivors or crash kills in that campaign. Historical 54 old output projections and vector bytes are unchanged. Solidity has 33 historical test methods plus one separate observed-gap witness.

Original package SHA-256: `1c1c3c9f302318fe1b415df3ec15740547f8cdb95d5b304c4c5d9b028e0eba58`.

The frozen package retains the first Windows cp1251 recovery-print error and the source fetch error; corrected UTF-8 execution and exact-commit HTTPS acquisition are separately documented. Publication replay downloads that same archive, verifies its hash and all 3138 payload hashes, then replays in a disposable extraction. Research CI is scoped to these scripts and mocked Solidity controls, not upstream CI or production certification.

[Reproduction](REPRODUCE.md) · [Attribution](ATTRIBUTION.md) · [Original evidence ZIP](https://github.com/pipavlo82/erc8373-independent-review/releases/download/evidence-20261204/ERC8373_HOLDER_CUTOFF_EVIDENCE.zip)
