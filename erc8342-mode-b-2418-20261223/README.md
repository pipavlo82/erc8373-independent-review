# ERC-8342 Mode B · Which invoices can be credited?

Two 5-unit transfers match in every trial. The commitments determine whether the verifier can credit **both invoices, neither invoice or only the first one**. All three results agree with [Javier Mateos’s expectations in #15](https://ethereum-magicians.org/t/28547/15), posted before this run in response to [the proposed comparison in #14](https://ethereum-magicians.org/t/28547/14).

[Full results and reproduction steps](erc8342-mode-b-2418/README.md) · [One-page PDF](ERC8342-ModeB-Results-EN.pdf) · [Replay ZIP](erc8342-mode-b-2418.zip) · [ZIP checksum](erc8342-mode-b-2418.zip.sha256)

## Three cases and an order check

Each row starts from the same local Anvil snapshot after one synthetic token payment. Invoices A and B each require 5 units. Neither transfer carries an invoice hash. Positions are zero-based within the payment receipt.

| Commitments in chain order | Matching transfers | Invoices credited | Reason |
| --- | ---: | --- | --- |
| A → 7, B → 8 | 2 | A and B | Each cites its own transfer. |
| Both indices omitted | 2 | Neither | The ABI requires an index. No call was submitted. |
| A → 7, B → 7 | 2 | A only | The registrar recorded both. The first commitment has priority and 8 stays unused. |
| B → 7, A → 7 | 2 | B only | Reversing transaction order in the same block changes which invoice gets credit. |

**Why the indexing convention matters.** A previous transaction emitted one log in the same block. Positions 7 and 8 in the payment receipt appeared as block-wide JSON-RPC log indices 8 and 9. Passing 8 and 9 unchanged still matched a transfer for A, but it was the other one. Position 9 was outside the receipt.

The [Python](erc8342-mode-b-2418/data/python.json) and [Node.js](erc8342-mode-b-2418/data/node.json) readers agreed on [all eight trials](erc8342-mode-b-2418/plan.json). Both readers belong to this study. This is a synthetic check of the payment binding rules in [draft PR #2418](https://github.com/ethereum/ERCs/pull/2418) at [`019499d61c558404c0251a00b7c1901a9b8e5ff6`](https://github.com/ethereum/ERCs/blob/019499d61c558404c0251a00b7c1901a9b8e5ff6/ERCS/erc-8342.md). It covers no live payment or fiscal determination.

## Replay

Extract the ZIP, open the `erc8342-mode-b-2418` directory and run `python -B reproduce.py` with Python 3.12 and Node.js 22 available. The [EVM instructions](erc8342-mode-b-2418/evm/README.md) cover signature checks and regeneration of the capture.

ZIP SHA-256 `90e1bd794dc0583cc0ecbe7d35173d769423ee48ffa24ed9f1d70efa02bfa926`

Pavlo Tvardovskyi (@pipavlo82) · 23 December 2026
