# Judge Protocol PR 56 · Windows and Linux reproduction

**Pavlo Tvardovskyi (@pipavlo82) · 2026-12-30 UTC · Local review**

[PR 56](https://github.com/vijaygopalbalasa/judge-protocol/pull/56) fixes the two hook classifications reported in [PR 53](https://github.com/vijaygopalbalasa/judge-protocol/pull/53). A separate Windows issue affects the new test harness. The included patch changes only `conformance/test/check.test.mjs`. All observed outcomes below are local unless explicitly attributed to upstream.

| Environment | Base | PR as submitted | PR with test patch |
|---|---:|---:|---:|
| Windows 11, Node 22.15.0, Foundry 1.5.1 | — | 41/42 | 42/42 |
| Windows 11, Node 22.15.0, Foundry 1.7.1 | 36/38 | 41/42 | 42/42 |
| Windows 11, Node 22.15.0, Foundry 1.10.1 | — | 41/42 | 42/42 |
| Windows 11, Node 22.15.0, Foundry 1.11.0 | 38/38 | 41/42 | 42/42 |
| Ubuntu 24.04.2 under WSL, Node 20.19.5, Foundry 1.7.1 | — | 42/42 | 42/42 |

Dash means untested. No cases skipped. Each checkout used the repository's dependency pins and solc 0.8.28. The base was `a64a28bf38d40e76ac31180b1b39a5654b5eb29a`. The reviewed PR was [57d5a636a10228b69bf2a7b8f7d9e2833f92d079](https://github.com/vijaygopalbalasa/judge-protocol/commit/57d5a636a10228b69bf2a7b8f7d9e2833f92d079). The author's [Ubuntu CI logs](https://github.com/vijaygopalbalasa/judge-protocol/actions/runs/52659634697) also show 42/42 on each of those four versions, including 1.11.0 as stable.

## What happened

On the Windows base with 1.7.1, cases 17 and 18 returned exit 1 for an unused hook and a refused hook. The PR distinguishes the two correctly. An unused hook is inapplicable, exit 0. Refusing the test hook leaves the hook measurement unknown, exit 2, with the 29 required rules still passing.

The sole failure on the unmodified Windows PR was [case 33](https://github.com/vijaygopalbalasa/judge-protocol/blob/57d5a636a10228b69bf2a7b8f7d9e2833f92d079/conformance/test/check.test.mjs#L339-L372). The test writes a file named `forge` with a Unix shebang and prepends its directory with a colon. It expects exactly one storage read. The tool returned exit 2 and `measured: false` as expected. The recorded method was `eth_getBlockByNumber` instead of `eth_getStorageAt`.

The separate lookup probe explains this. With the configured binary directory first on PATH, the colon caused selection of the home installation (1.7.1) in all four Windows configurations. With the platform delimiter, the real selected binary ran. Neither Windows variant selected the stand-in. On Ubuntu both variants selected it. The four version labels identify the configured tools for each suite. They do not imply four distinct binaries were used by that one misconfigured subprocess.

The proposed test patch runs the stand-in with Node using a preload scoped to the CLI child. It substitutes only the Forge test invocation. It keeps the real CLI and RPC relay, checks the request ID, method and parameters, and preserves the original outcome assertions. The checker and public command line stay unchanged.

## Independent RPC controls

On each Windows version, `one-read.mjs` ran eight checks against a new local Anvil instance with the project's local fixtures and real Forge. The unmodified PR passed all 32. The changed responses below apply only to the second storage read, once per affected run. All other requests go to local Anvil.

| Control | Observed result | Exit |
|---|---|---:|
| Ordinary conforming fixture | 29/29 | 0 |
| Known difference in the published reference fixture | 25/29 | 1 |
| A stored hook never called | Inapplicable, 29/29 | 0 |
| Test hook refused | Hook unmeasured, core 29/29 | 2 |
| One HTTP 500 | Whole run unmeasured | 2 |
| One null storage result | Whole run unmeasured | 2 |
| One temporary HTTP 429 | Recovery, 29/29 | 0 |
| One HTTP 500 on the reference fixture | Whole run unmeasured | 2 |

A separate test-sensitivity check on Windows 1.11.0 used a disposable copy with the patch. Suppressing the relay's failure notification made the focused test detect an incorrect exit 0 with `measured: true` for HTTP 500. Restoring the exact original checker made the test pass again. The control change is absent from the patch.

## Reproduction

Run these steps from a disposable checkout of the pinned revision. Keep this evidence directory outside it. Use a matching Forge and Anvil pair, Node and solc 0.8.28. Initialize the pinned submodules first. Set EVIDENCE in your shell to the absolute bundle directory. The commands below use Bash syntax.

```bash
git rev-parse HEAD
git status --short
forge --version
anvil --version
node --version
node --test --test-reporter=tap conformance/test/check.test.mjs
node "$EVIDENCE/lookup.mjs"
node "$EVIDENCE/one-read.mjs"
git apply --check "$EVIDENCE/windows-quiet-forge.patch"
git apply "$EVIDENCE/windows-quiet-forge.patch"
git diff --check
node --test --test-reporter=tap conformance/test/check.test.mjs
```

The original Windows run is expected to exit 1 in the described setup. Use a separate clean base checkout for the 38-test suite. The additional local script requires a clean PR checkout, a fresh loopback chain with ID 31337 and an initial block of 0. To reproduce the negative control in a disposable patched copy, temporarily disable just the line `if (answer.gaveOut) gaveOut(answer.gaveOut);` in `conformance/check.mjs`, run the test matching `^a forge that keeps quiet`, then restore the original checker and repeat.

Run `python -B verify.py` in this directory to check the saved evidence without any network or toolchain. Filenames starting with b, h and p indicate base, head and patched head. Version suffixes omit dots. TAP logs have only local path prefixes normalized. The JSON files capture independent outputs. SHA256SUMS covers all files except itself.

**Scope.** No live network escrow, production traffic or external transactions were used. This sample covers four Windows versions and one local Ubuntu version. It does not reproduce the author's nine-version, every-read experiment. No upstream branch was modified. OpenAI Codex assisted with execution and reporting.

