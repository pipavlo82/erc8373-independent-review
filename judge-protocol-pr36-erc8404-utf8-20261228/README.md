# ERC-8404 · Same decision, different evidence hashes

Pavlo Tvardovskyi (@pipavlo82) with AI assistance · [Judge Protocol PR #36](https://github.com/vijaygopalbalasa/judge-protocol/pull/36) · [Reviewed commit](https://github.com/vijaygopalbalasa/judge-protocol/commit/004494a32f6e7f5aae93caafd0fff37c95ecef21)

**The judge and the Python adapter both returned a score of 50 against a threshold of 100. Both returned `pass = false`. They disagreed on `criteriaHash` and `evidenceHash`.** The first difference was `generated 3` in the 400-case test. Its criteria contain the Roman numeral `Ⅻ` (U+216B).

[Report](study/README.md) · [14 runs and exact outputs](study/results.json) · [One-line patch](study/child-utf8.patch) · [Reproduce](study/REPRODUCE.md) · [Download ZIP](Judge-Protocol-PR36-ERC8404-20261228-EN.zip?raw=true) · [ZIP checksum](Judge-Protocol-PR36-ERC8404-20261228-EN.zip.sha256)

## What changed the result?

The test sends UTF-8 JSON. On the Windows host Python read redirected input as `cp1251` with `surrogateescape`. The same bytes then described different text to each implementation. The same mismatch occurred with the parent's pipe and the new file input. All seven recorded rulings passed in both versions.

| Environment | Before the patch at `004494a` | With the patch |
|---|---|---|
| Windows, observed default | 3/4 | 4/4 |
| Ubuntu on WSL, UTF-8 locale | 4/4 | 4/4 |
| Ubuntu on WSL, Windows decoding reproduced | 3/4 | 4/4 |

These counts refer to the four Node subtests. A failed comparison stops at its first difference. The [full matrix](study/README.md#results-by-environment) also covers the parent commit, UTF-8 controls and strict cp1251 decoding.

## Suggested change

Set `PYTHONIOENCODING: "utf-8"` in the Python child's environment in [the test helper](https://github.com/vijaygopalbalasa/judge-protocol/blob/004494a32f6e7f5aae93caafd0fff37c95ecef21/judge-service/test/rvr-crosscheck.test.js#L43-L58). This leaves the temporary file, 60-second timeout and adapter unchanged. All five patched runs passed all four subtests, including the full 400-case comparison.

The [single saved request](study/generated-3.json) lets a reader repeat the two Python evaluations without Node. The full JavaScript comparison uses the upstream in-memory test harness. This review covers test I/O only. It leaves the original macOS hang, dependency changes and production behavior untested.

Original review materials follow the repository's [CC0 dedication](../LICENSE.md). The patch context and generated fixture come from Vijay Gopal's [Judge Protocol](https://github.com/vijaygopalbalasa/judge-protocol/tree/004494a32f6e7f5aae93caafd0fff37c95ecef21). See the [upstream license](study/UPSTREAM-LICENSE.txt) and [notice](study/UPSTREAM-NOTICE.txt).
