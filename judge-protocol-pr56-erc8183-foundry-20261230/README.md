# Judge Protocol PR #56 · Foundry conformance on Windows and Ubuntu

[Full results](study/README.md) · [Test-only patch](study/windows-quiet-forge.patch) · [Anvil controls](study/one-read.mjs) · [Saved outputs](study/results) · [Download ZIP](Judge-Protocol-PR56-20261230-EN.zip) · [ZIP SHA-256](Judge-Protocol-PR56-20261230-EN.zip.sha256)

Pavlo Tvardovskyi (@pipavlo82) · 30 December 2026 UTC · Local reproduction with OpenAI Codex

**[PR #56](https://github.com/vijaygopalbalasa/judge-protocol/pull/56) fixes both hook classifications reported in [#53](https://github.com/vijaygopalbalasa/judge-protocol/pull/53).** On Foundry 1.7.1 the base failed tests 17 and 18. At [57d5a63](https://github.com/vijaygopalbalasa/judge-protocol/tree/57d5a636a10228b69bf2a7b8f7d9e2833f92d079), an unused hook is inapplicable (exit 0). Refusing the test hook leaves that measurement open (exit 2). Both cases still pass all 29 required rules.

| Local environment | As submitted | With the test patch |
|---|---:|---:|
| Windows 11, Node 22.15.0, Foundry 1.5.1 | [41/42](study/results/h-151.tap) | [42/42](study/results/p-151.tap) |
| Windows 11, Node 22.15.0, Foundry 1.7.1 | [41/42](study/results/h-171.tap) | [42/42](study/results/p-171.tap) |
| Windows 11, Node 22.15.0, Foundry 1.10.1 | [41/42](study/results/h-1101.tap) | [42/42](study/results/p-1101.tap) |
| Windows 11, Node 22.15.0, Foundry 1.11.0 | [41/42](study/results/h-1110.tap) | [42/42](study/results/p-1110.tap) |
| Ubuntu 24.04.2 on WSL, Node 20.19.5, Foundry 1.7.1 | [42/42](study/results/ubuntu-h-171.tap) | [42/42](study/results/ubuntu-p-171.tap) |

## Why Windows failed test 33

The test expected its stand-in to ask for `eth_getStorageAt`. In this setup it ran a real Forge binary, which asked for `eth_getBlockByNumber` first. The command correctly reported `measured: false` and exit 2. The assertion failed on the RPC method. [Changing the PATH delimiter alone](study/results/lookup-win.json) still selected a real executable on Windows.

The [patch](study/windows-quiet-forge.patch) changes one test file. It runs the stand-in through Node in the CLI child and checks the request ID, method and parameters. When I deliberately disabled the relay's failure notification in a disposable copy, the [test caught the false success](study/results/control-ignore.tap). It [passed again](study/results/control-restored.tap) after restoration.

## Independent controls

All **32 local Anvil checks** passed on the unmodified PR. A single HTTP 500 or null storage reply made the run unmeasured. A single HTTP 429 allowed a retry and recovery. These checks cover four Foundry versions and selected reads. I did not repeat the author's nine-version sweep.

For offline verification, run `python -I -B verify.py` inside `study` or the extracted ZIP directory. See the [replay steps](study/README.md#reproduction) for live local tests. No public transactions were sent.

Original review material follows the repository's [CC0 dedication](../LICENSE.md). Judge Protocol code and patch context retain Vijay Gopal's [MIT license](study/UPSTREAM-LICENSE.txt) and [notice](study/UPSTREAM-NOTICE.txt).
