# Judge Protocol PR #46 · What closed the job?

[Full review](study/README.md) · [Replay](study/REPLAY.md) · [60 histories and 6 controls](study/results/orders.csv) · [Two ERC revisions](study/results/revision-orders.csv) · [Fork pinning patch](study/patches/pin-fork-heights.patch) · [ZIP](Judge-Protocol-PR46-20261229-EN.zip) · [SHA-256](Judge-Protocol-PR46-20261229-EN.zip.sha256)

Pavlo Tvardovskyi (@pipavlo82) · 29 December 2026 UTC · AI-assisted local review

**A full refund alone cannot tell a reader whether the evaluator rejected the job or the job expired.** In 60 local histories, the client got the full budget back exactly once. At the funding deadline and one second later, all ten targets in [Judge Protocol #46](https://github.com/vijaygopalbalasa/judge-protocol/pull/46) recorded `Rejected` when the evaluator called `reject` first and `Expired` when the client called `claimRefund` first.

The [published matrix](study/evidence/upstream-table.md) at [a67d73a](https://github.com/vijaygopalbalasa/judge-protocol/tree/a67d73a4892abdaf87a5087b0a74ae90080bf720) matched [our measurements](study/results/matrix.csv) in all 570 cells, including 411 passes, 132 failures and 27 inapplicable results. We reused Vijay Gopal’s adapters and added an [observer](study/checks/observe.sol.inc) that restored the same funded snapshot before each call order. Five targets used local deployments and five used local forks. No public transactions were sent.

## What changed in the ERC draft?

We compiled the Solidity blocks in both revisions of [ERCs #2439](https://github.com/ethereum/ERCs/pull/2439#issuecomment-8188126211) and tested both call orders at every second from three seconds before expiry to three seconds after.

| Reference | Timestamps with different terminal states | Proposed checks passed |
| --- | ---: | ---: |
| [ba3ec88](https://github.com/ethereum/ERCs/blob/ba3ec88fc267618bbb06c9b055c230bd56bdf1bd/ERCS/erc-8183.md) | 4/7 | 7/8 |
| [9c6e8dd](https://github.com/ethereum/ERCs/blob/9c6e8dd3594362ca961bfdc5cb839ea4527f2f2e/ERCS/erc-8183.md) | 0/7 | 8/8 |

The other 56 cells were unchanged. This result applies to the reference code. The ten-target table retains its original revision. Credit to [achemperety](https://github.com/ethereum/ERCs/pull/2439#issuecomment-8185608123) for the Funded case.

## Reproduce the result

Run `python3 -I -B verify.py` inside `study/` or the extracted ZIP folder to check the saved evidence offline. [Replay instructions](study/REPLAY.md) also cover fresh Solidity runs. The [generator patch](study/patches/pin-fork-heights.patch) records fork heights before Forge starts and passes them to the adapters. Replaying the four printed block numbers produced the same Markdown byte for byte on the review date. The patch includes no change to production contracts. [Six tests](study/checks/pin-check.mjs) cover height selection.

Original review material follows the repository’s [CC0 dedication](../LICENSE.md). Judge Protocol code and patch context retain Vijay Gopal’s [license](study/UPSTREAM-LICENSE.txt) and [notice](study/UPSTREAM-NOTICE.txt).
