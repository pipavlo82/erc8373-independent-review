# Foundry 1.10.1 Compatibility Findings (Separate Baseline)

This follow-up's mutations use the repository CI-pinned Foundry 1.7.1. Prior Foundry 1.10.1 compatibility findings remain separate from combined-v0 conformance: full-suite runs under 1.10.1 produced 75 gas/pin failures on each of Windows and WSL/Linux. These were compatibility/gas-baseline failures, not combined-v0 profile failures. The 1.7.1 combined-v0 baseline is 11/11 focused tests passing. Historical logs and the original final evidence ZIP remain unchanged; its SHA-256 is `7fd1d3c37445fb8f8b60f5bffbe2a0c2dd3072ae3464dac37dc49c3079044a50`.

No attempt was made here to reinterpret or repair those historical gas findings.
