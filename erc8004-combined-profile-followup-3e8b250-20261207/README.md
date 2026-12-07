# ERC-8004 Combined-v1 Independent Follow-up

This directory is an additive publication of the read-only follow-up review for upstream commit `3e8b2502406c28e6120c1ed7fb8196e8225630ed` of `achemperety/exactzk-zk-inference-escrow`.

Upstream correction credit: **achemperety**. The review and independent replay are separate from upstream authorship.

## Scoped result

`APPROVE_SCOPED_WITH_OPEN_COMBINED_V1_QUESTIONS`

- Foundry focused suite: **21/21 passed**.
- RB24/RB25: semantic kills through independent integrity paths.
- RB26: Forge-runtime survivor; detected by static hygiene only, not a semantic Forge kill.
- Combined-v1: `MODEL_CONFORMANT / IMPLEMENTATION_NOT_ESTABLISHED`.
- Native Windows/WSL `autocrlf=true`: 12/12 target-file SHA-256 identity.
- Remaining limitation: non-target shell/ Solidity files become CRLF with `autocrlf=true`; the hygiene script requires LF-normalized disposable execution in Linux.
- Production: `HOLD`.

The combined-v1 open questions remain open and are not converted into additional normative requirements by this review.

The evidence archive is publication-safe: its diagnostic extraction path is redacted, while source pins, test vectors, assertion audit, mutation diffs, raw Forge logs, oracle and reproduction material are retained. This redaction does not alter test or evidence payloads.

See `FOLLOW_UP_REPORT_EN.md`, `REPRODUCE.md`, `SOURCE_PINS.json`, `ASSERTION_AND_COUNTEREXAMPLE_AUDIT.json` and `RESULTS.json` for details.
