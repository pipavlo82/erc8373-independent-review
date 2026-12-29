# Judge Protocol PR 36 · ERC-8404 cross-check

**Setting UTF-8 for the Python child restored agreement in all five patched runs.** The Windows difference was present in both the pipe and file versions. The seven recorded rulings matched throughout. The only failing test group was the one with 400 generated cases.

[Commit 004494a](https://github.com/vijaygopalbalasa/judge-protocol/commit/004494a32f6e7f5aae93caafd0fff37c95ecef21) changes the test helper to pass a temporary JSON file as stdin and adds a 60-second timeout. Its parent is [d6fd172](https://github.com/vijaygopalbalasa/judge-protocol/commit/d6fd172cdde9195f4d180e5be0ad37bb3379a122). Both carry the same profile tree as [RVR at 7d5ca09](https://github.com/pipavlo82/recomputable-verification-receipts/tree/7d5ca0975cf7bb17a2ed995127e6b6b8bc37b864/profiles/judge-protocol-rvr-v0). The adapter reads text from `sys.stdin`. The test writes UTF-8 JSON and Node reads process output as UTF-8. Python still selects its own input decoding.

## Results by environment

Each cell counts passing Node subtests out of four. No tests were skipped. A dash marks an untested combination. The patched column uses the file version with one extra setting in the child environment.

| Host and inherited Python I/O | Parent | File version | Patched |
| --- | --- | --- | --- |
| Windows, default `cp1251:surrogateescape` | 3/4 | 3/4 | 4/4 |
| Windows, `PYTHONIOENCODING=utf-8` | 4/4 | 4/4 | — |
| Windows, `PYTHONUTF8=1` | 4/4 | 4/4 | — |
| Windows, explicit `PYTHONIOENCODING=cp1251` | — | — | 4/4 |
| Ubuntu on WSL, `LANG=C.UTF-8` | — | 4/4 | 4/4 |
| Ubuntu on WSL, `PYTHONIOENCODING=cp1251:surrogateescape` | — | 3/4 | 4/4 |
| Ubuntu on WSL, `PYTHONIOENCODING=cp1251` | — | 3/4 | 4/4 |

The Windows default and the matching Ubuntu override produced the same first difference at `generated 3`. In a separate diagnostic copy I saved that generated request and passed identical bytes to the adapter under both encodings. The criterion contains `Ⅻ` (U+216B). The two checks, score of 50, threshold of 100 and false outcome were identical. Only `criteriaHash` and `evidenceHash` differed. Python in UTF-8 mode matched JavaScript. The explicit strict cp1251 run on Ubuntu instead stopped while decoding the batch (byte `0x98`). A failing comparison stops at its first mismatch, so the total number of affected generated cases is unknown.

## Repeat on Ubuntu

Check out `004494a32f6e7f5aae93caafd0fff37c95ecef21` in a disposable copy of [Judge Protocol](https://github.com/vijaygopalbalasa/judge-protocol/pull/36). With Node 22.24.0 and Python 3.12.3, run from `judge-service`.

```sh
npm ci --ignore-scripts --no-audit --no-fund
PYTHONIOENCODING=cp1251:surrogateescape node --test --test-timeout=60000 test/rvr-crosscheck.test.js
PYTHONIOENCODING=utf-8 node --test --test-timeout=60000 test/rvr-crosscheck.test.js
```

The first command after installation should show the hash mismatch. The second should pass. To test [the one-line patch](child-utf8.patch) in a disposable checkout, apply it from the repository root and repeat both commands. Both should pass. Windows used Node 22.15.0 and Python 3.12.10. Ubuntu patch tests ran under a separate test filename with the exact patched contents.

[Machine-readable results](results.json) include 14 focused runs, tool versions, file digests, and the two outputs of the separate single-request probe. Raw test logs remain local. All runs used the upstream in-memory test harness. This check covers the JS/Python test boundary. The original macOS hang, live chain behavior, and the dependency updates were outside scope.
