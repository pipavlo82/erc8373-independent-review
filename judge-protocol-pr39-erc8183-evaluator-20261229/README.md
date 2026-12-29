# Judge Protocol PR #39 · Checking the recipients of a completed job

[Review](study/README.md) · [Reproduce](study/REPRODUCE.md) · [Test patch](study/checks/profile-credits.patch) · [Adapter examples](study/checks/example-credits.patch) · [ZIP](Judge-Protocol-PR39-20261229-EN.zip) · [SHA-256](Judge-Protocol-PR39-20261229-EN.zip.sha256)

Pavlo Tvardovskyi (@pipavlo82) · 29 December 2026 UTC · AI-assisted local review

The local JudgeEvaluator passed 10/10. When the reference escrow also paid the platform 2%, the same evaluator scored 4/10. In a 1,000,000-unit job the provider received 970,000, the evaluator held 10,000 and the treasury received 20,000. Six tests used a common assertion that counted only the first two recipients.

| Six local configurations | Passed | Failed |
| --- | ---: | ---: |
| Original profile | 41/58 | 17 |
| Optional hook, no declarations | 41/58 | 17 |
| Hook with expected recipient amounts | 58/58 | 0 |

The [recorded payments](study/evidence/fees.csv) reconciled in all six configurations. The [seven controls](study/evidence/master/controls.log) include an incorrect allocation with the right total. All [20 deadline rows](study/evidence/timing.csv) matched with and without the patch.

Reproduced on [the PR revision](https://github.com/vijaygopalbalasa/judge-protocol/pull/39) and [master at 8c1fd841](https://github.com/vijaygopalbalasa/judge-protocol/tree/8c1fd8418a6c19785ffaa6fcc0a6a2a77aa9cba4). Project suites kept the same outcomes. PR head had 448 passes and 330 skips. Master had 612 passes and 405 skips. No live forks or real payments were used.

Run `python3 -IB checks/verify.py` inside `study/` or the extracted package. The proposal changes tests and documentation only.

Original review text follows this repository’s [CC0 dedication](../LICENSE.md). The additional Solidity fixtures carry MIT identifiers. Vijay Gopal’s Judge Protocol code and patch context retain the [upstream license](study/UPSTREAM-LICENSE.txt) and [notice](study/UPSTREAM-NOTICE.txt).
