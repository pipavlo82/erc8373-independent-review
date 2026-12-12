# ERC-8528 — Cross-standard findings

This file records bounded supporting examples. It preserves source ownership and does not turn neighboring standards into ERC-8528 conformance evidence.

| Source | Frozen pin | Relevant boundary | Status |
|---|---|---|---|
| ERC-8373 | PR #2338 at b9e32ad8e2435b40d23600732fe37e9978f8c8bb | Terminal authority, revocation and predecessor handling remain separate from execution authorization. | PARTIALLY_ESTABLISHED |
| ERC-8547 | PR #2319 at e2a728ee048587b89f18f64aaeeb5c8c039f541b | Agent identity binding and authenticated membership do not alone establish current execution authority. | PARTIALLY_ESTABLISHED |
| ERC-8553 | PR #2347 at 9d426dbab5db8a616a1ad61c2e4888ab8f277f48 | Signing-state freshness and one-time key use remain separate from execution identity. | PARTIALLY_ESTABLISHED |
| ERC-8354 | normative file at 84b46e7d69d08dbd8876503e435fd299211c26b8 | Conjunctive authorization gates require all required edges. | VERIFIED_SCOPED |
| EIP-8483 | EIPs at 03b1c726e1f3c8a2a3ad3a9793e7253c110bb811 | Leaf-0 observation is relevant only to a proposed consolidation extension. | UPSTREAM_REPORTED |
| VECA and RVR | pins in SOURCE_PINS.json | Evidence admissibility and recomputation results remain distinct from authority and execution. | VERIFIED_SCOPED |
| PQ Wallet | prior campaign source records | Rollback, cloning and ABA controls distinguish signing authority from execution authority. | PARTIALLY_ESTABLISHED |

The rows summarize previously attributed findings. They do not claim that ERC-8528 independently verifies the neighboring implementations. The package contains no private Guardian, Resonance, ReceiptOS, PRF, Semantic ABI, TSEI or ODTG source.

The EIP-8483 leaf-0 observation is a proposed-consolidation finding. It does not change the baseline registration conclusion. The Ethlabs record is upstream-reported and separately attributed to parithosh at eth-labs-orbit-swarm commit b3a717fc72a13f14a0aa49af80d41380713af26b25abfd6b625f3b603533db82, with consensus-specs pin 05eaf56ecde3e42010e1331a101acd3481f97f50.
