# ERC-8004 Request-Binding Independent Review

This additive publication preserves two verified evidence archives and exposes the key reports and reproduction records separately.

- [Original report](original/REVIEW_REPORT_EN.md)
- [Original architecture comparison](original/FOUR_ARCHITECTURE_COMPARISON.json)
- [Original proposed combined profile](original/PROPOSED_COMBINED_PROFILE.md)
- [Original reproduction instructions](original/REPRODUCE.md)
- [Foundry follow-up report](foundry-followup/REVIEW_REPORT_EN.md)
- [Foundry results](foundry-followup/FOUNDRY_RESULTS.json)
- [Solidity/Python comparison](foundry-followup/SOLIDITY_PYTHON_COMPARISON.json)
- [Foundry reproduction instructions](foundry-followup/REPRODUCE.md)

## Preserved archives

- [Original archive](original/ERC8004_REQUEST_BINDING_INDEPENDENT_REVIEW_EVIDENCE_20261206.zip) — SHA-256 `dcbbf982104a60783e3c302c12f53a2b61ac70fd5391e130484827f5bd1c2d6e`, 35,668 bytes.
- [Foundry follow-up archive](foundry-followup/ERC8004_REQUEST_BINDING_FOUNDRY_FOLLOWUP_EVIDENCE_20261206.zip) — SHA-256 `df0c9c63d255df8e7b7376c55748f60ba5d23f1ae5d63746ab4c49023b8c6843`, 117,965 bytes.

The Solidity harness is 8/8 PASS on Linux/WSL and offline replay; the three original columns are 21/21 PASS. The Windows path-separator portability issue is retained in the follow-up report. The combined architecture remains `MODEL_CONFORMANT / IMPLEMENTATION_NOT_ESTABLISHED`; the common-oracle comparison limitation and `NOT_ESTABLISHED` historical-state completeness are preserved.
