# ERC-8528 · Evidence for editorial review

**Pavlo Tvardovskyi · 12 December 2026 · Production HOLD**

[Joseph Lerma’s draft](https://github.com/babyblueviper1/ERCs/blob/261a81321002f709cfdfa55ec330a1c7f4bcfb6d/ERCS/erc-8528.md) asks what authorizes a proposed transition to take effect. Federico Blanco opened [ethereum/ERCs #2232](https://github.com/ethereum/ERCs/pull/2232). This directory contains Pavlo’s supporting review of that frozen revision.

A concrete example is row E8. The verifier reproduced the recorded result and the result was REFUTED. Repeatability tells a consumer what was evaluated. The consumer still needs an authorized rule for the action it proposes to take.

## What a reviewer can check

- [Evidence record](ERC8528_SUPPORTING_EVIDENCE_RECORD_EN.md) and [eight obligations](ERC8528_OBLIGATION_EVIDENCE_MATRIX.json) connect the frozen text to historical observations and both falsification tests.
- [Recorded results](evidence/OBSERVATIONS.json) and [mutation classifications](evidence/MUTATION_SUMMARY.json) preserve the distinction between paired values, recorded flags and unavailable runs.
- [Cross-standard examples](ERC8528_CROSS_STANDARD_FINDINGS.md) and [independent convergence](ERC8528_INDEPENDENT_CONVERGENCE.md) retain the separate ERC-8373, ERC-8547, ReceiptOS, RVR, VECA and Ethlabs scopes.
- [Attribution and rights](ATTRIBUTION.md) and [source identities](SOURCE_PINS.json) explain what is included and what can only be checked against the original source.

## Offline check

From this directory or a clean extraction of the publication archive, run

    python -I -B verify.py

See [reproduction instructions](REPRODUCE.md) for the manifest and the limits of this check. The package supports review of the retained records. Historical native runners and raw private handoffs are excluded. A successful check conveys no execution authority or editorial approval.
