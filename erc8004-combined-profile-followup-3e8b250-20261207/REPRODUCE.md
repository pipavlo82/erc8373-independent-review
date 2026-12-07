# Reproduction instructions

All commands below are read-only with respect to the upstream repository. Use a new disposable directory. Do not run them in the preserved source checkout or in a historical evidence extraction.

## 1. Pin the source

```sh
git clone https://github.com/achemperety/exactzk-zk-inference-escrow.git source
cd source
git checkout --detach 3e8b2502406c28e6120c1ed7fb8196e8225630ed
git submodule update --init --force lib/erc-8004-contracts lib/forge-std lib/openzeppelin-contracts lib/openzeppelin-contracts-upgradeable
```

The top-level `lib/commerce-payments` checkout is not needed by the focused request-binding tests. If a full repository build is attempted, initialize the exact submodule commit in `SOURCE_PINS.json` and its own dependencies separately.

## 2. Foundry focused replay

The recorded environment was:

```text
ghcr.io/foundry-rs/foundry:stable@sha256:043752653d5be351c71709091b3db97c4421c907eb40ea294195e7f532aadf46
forge Version: 1.5.1-stable
Forge commit: b0a9dd9ceda36f63e2326ce530c10e6916f4b8a2
solc selected by Foundry: 0.8.28
```

On Windows PowerShell, bind the disposable checkout as `/repo`:

```powershell
docker run --rm --mount "type=bind,source=$PWD,target=/repo" -w /repo --entrypoint bash ghcr.io/foundry-rs/foundry:stable -lc 'forge test --match-path test/erc8004-request-binding/RequestBindingVectors.t.sol -vvv'
```

Expected result: `21 passed, 0 failed, 0 skipped`.

## 3. Independent model

```powershell
python oracle/independent_v1_oracle.py C:\path\to\source
```

Expected result: seven supplied v1 control decisions match; fourteen additional boundary fixtures are printed. The script is a model oracle only and does not import repository Solidity.

## 4. Integrity mutation replay

Apply one mutation at a time in a disposable checkout, append a single ASCII space (`0x20`) to `docs/test-vectors/erc8004-request-binding/01-copied-hash-same-validator.json`, then run the focused Forge command. The exact source diffs are `diffs/RB24_lf.diff`, `diffs/RB25_lf.diff`, and `diffs/RB26_lf.diff`.

- RB24 removes only the `_runVector` `vectorSha256` assertion.
- RB25 removes only the provenance-manifest comparison.
- RB26 removes both assertions.

For the static check, an autocrlf-enabled Windows checkout needs a disposable LF-normalized script stream because `scripts/hygiene_scan.sh` itself is not marked `-text`:

```sh
sed 's|^ROOT=.*|ROOT=/repo|' scripts/hygiene_scan.sh | tr -d '\r' | bash
```

The normal clean LF checkout returns `hygiene scan: OK (303 files scanned, 55 pinned files verified)`. RB24, RB25 and RB26 return a pinned-vector failure. RB26’s Forge runtime pass is therefore not a semantic kill; the static integrity path is the detecting oracle.

## 5. Historical counterexample replays

The exact legacy source diffs used for RB11, RB12, RB14, RB21 and RB22 are retained as `diffs/original_*.diff`. RB23 is an untracked `combined-v0/zz-extra.json` fixture containing `{}`. Each was applied and reverted in `source-lf`; the raw Forge and hygiene output is under `logs/original_*`. The source tree was returned to the pinned baseline after each run.

## 6. Byte-stability replay

Create two fresh clones with `core.autocrlf=true`, one in native Windows Git and one inside WSL. Hash these twelve paths:

```text
docs/test-vectors/erc8004-request-binding/01-copied-hash-same-validator.json
...
docs/test-vectors/erc8004-request-binding/07-mismatched-validator.json
docs/test-vectors/erc8004-request-binding/combined-v0/combined-v0-controls.json
docs/test-vectors/erc8004-request-binding/combined-v0/combined-v0.json
docs/test-vectors/erc8004-request-binding/combined-v1/combined-v1-controls.json
docs/test-vectors/erc8004-request-binding/combined-v1/combined-v1.json
provenance/TEST_VECTORS.sha256
```

Compare the native hashes with the WSL `sha256sum` output. The recorded result is 12/12 identical. `git ls-files --eol` shows `attr/-text` for the target vectors and provenance file; shell and Solidity files are CRLF when autocrlf is enabled.

## 7. Evidence verification

After extracting the ZIP into a new empty directory, verify its `SHA256SUMS` against the extracted files, check ZIP entry CRCs with a standard ZIP reader, and compare the manifest path set exactly with the ZIP entry path set. The package deliberately excludes full checkouts, submodules, Docker layers, secrets, and unrelated research.
