# ERC-8547 Phase 4 corpus correction

**ITERATE / Production HOLD.** This additive publication corrects the authority coverage and mutation claims in the original Phase 4 publication. The original artifacts remain available at their pinned commit. [Original Phase 4 publication](https://github.com/pipavlo82/erc8373-independent-review/tree/0c054d7ff1b3891ad02dd4c04298e0179008c92b/erc8547-phase4-independent-review-20261207).

The original **18/18** measured action-time assertions only, across 16 distinct inputs. It did not measure combined authority coverage. The original **17/17** mutation ledger compared assigned values or recorded fixed classifications and did not execute 17 changed sources. The [corrected English report](CORRECTED_REPORT_EN.md) supersedes those interpretations.

| Corrected result | Evidence |
| --- | --- |
| 74 frozen vectors, 250 field assertions, exact documented/executed IDs | [Assertion matrix](ASSERTION_MATRIX.json) |
| 250/250 isolated single-field mismatch controls detected | [Comparator probe results](phase4-final-prepublication-audit/evidence/COMPARISON_PROBES.json) |
| 54 physical source mutations killed, one survivor, zero crashes | [Physical mutation reconciliation](MUTATION_RECONCILIATION.json) |
| Merlini's separate corpus, 17 cases and 24/24 pinned fields | [Comparative replay ZIP](ERC8547_PHASE4_MERLINI_COMPARATIVE_REPLAY_LOCAL.zip) |
| `reversed_interval_check` is **SURVIVED / UNTESTED LOCAL POLICY** | [Final pre-publication audit](phase4-final-prepublication-audit/FINAL_PREPUBLICATION_AUDIT_EN.md) |

Echo-Merlini identified all four coverage defects and provided the independent harness and comparative corpus. [Pinned external review and harness](https://github.com/Echo-Merlini/independent-runs/tree/0da9848d9bf8abdea2619b42ef6b4c294ce84f23/runs/2026-12-07-erc8547-pavlo-phase4-corpus-check).

## Artifacts and reproduction

- [Original corpus audit](corpus-audit-followup-0c054d7/CORPUS_AUDIT_EN.md), including the independent replay of all four findings.
- [Corpus correction v2 evidence ZIP](ERC8547_PHASE4_CORPUS_CORRECTION_V2_LOCAL.zip), SHA-256 `6fadb66e39ccde8bdbd815692f5fb5d7d673abd4391cc356ea7d7e989cb3f7cf`.
- [Merlini comparative replay evidence ZIP](ERC8547_PHASE4_MERLINI_COMPARATIVE_REPLAY_LOCAL.zip), SHA-256 `3ca491e0dfa9a13ff319c1e5435c59c762540e2727ddc4be98b92290ad9dde45`.
- [Reproduction instructions](REPRODUCE.md) and [exact publication manifest](SHA256SUMS).

The independent oracle receives complete synthetic ownership histories and preselected binding references. The external adapter projects timestamps and selects the latest supplied binding of the tested key anchored by each query. Authenticated production history, full canonicalization and deployed conformance remain unverified. [Full assumptions and limits](CORRECTED_REPORT_EN.md#scope-and-limits).
