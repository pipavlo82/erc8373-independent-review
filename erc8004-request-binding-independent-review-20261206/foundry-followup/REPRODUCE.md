# Reproduction Instructions

All commands below are read-only with respect to upstream. The working project is an isolated copy under `follow-up-foundry-20261206/solidity-harness`; the source harness and seven vector files are byte-preserved copies of the frozen checkout.

## Pins

- Repository: `achemperety/exactzk-zk-inference-escrow`
- Repository commit: `3814e28f9b3038896ead3af796a6d5f66f1c9a49`
- Reference registry: `b9e466c250744a7e06b13dff9d3c2844ed64f825`
- Foundry release: v1.10.1, commit `7c15a1dd0ca75f2b4d6d7961ac55aacbe5cf6378`
- Compiler: `solc 0.8.28`, from the unchanged `foundry.toml`

## Linux/WSL full harness

From PowerShell:

```powershell
wsl.exe bash -lc "cd '/mnt/d/PAVLO HQ/Workspaces/erc8004-request-binding-independent-review-20261206/follow-up-foundry-20261206/solidity-harness'; export FOUNDRY_DIR='/mnt/d/PAVLO HQ/Workspaces/erc8004-request-binding-independent-review-20261206/follow-up-foundry-20261206/foundry-home-linux'; '/mnt/d/PAVLO HQ/Workspaces/erc8004-request-binding-independent-review-20261206/follow-up-foundry-20261206/foundry-bin-linux/forge' test --match-path 'test/erc8004-request-binding/*' -vv"
```

Expected final result:

```text
8 tests passed, 0 failed, 0 skipped
EXIT_CODE=0
```

The exact captured output is `logs/forge-linux-original-vv-clean.txt`.

With the isolated compiler/dependency cache already populated, the network-independent check is:

```text
forge test --offline --match-path 'test/erc8004-request-binding/*' -vv
```

It also returned `8 tests passed, 0 failed, 0 skipped` with exit code 0. The captured output is `logs/forge-linux-offline-vv.txt`.

## Windows diagnostic run

```powershell
$env:FOUNDRY_DIR = 'D:\PAVLO HQ\Workspaces\erc8004-request-binding-independent-review-20261206\follow-up-foundry-20261206\foundry-home'
Set-Location 'D:\PAVLO HQ\Workspaces\erc8004-request-binding-independent-review-20261206\follow-up-foundry-20261206\solidity-harness'
& 'D:\PAVLO HQ\Workspaces\erc8004-request-binding-independent-review-20261206\follow-up-foundry-20261206\foundry-bin\forge.exe' test --match-path 'test/erc8004-request-binding/*' -vv
```

Observed result: 7 vector tests passed; the folder-coverage guard failed because its slash-sensitive filename check did not match Windows `vm.readDir` paths. See `logs/forge-windows-minimal-vv-pass2.txt`.

## Python comparison

The copied independent model is intentionally separate from Solidity imports. From the review directory:

```powershell
python -B -X utf8 .\replay_models.py > .\replay_results.recomputed.json
```

The model derives outcomes before comparing supplied expected fields. The preserved reference output is `replay_results.json`; the model source is `replay_models.py`.

## Verification expectations

The Linux Solidity run must pass all eight tests. The three named Solidity columns must each account for seven vector executions. The Python summary must report 7 for `control`, `payloadBinding`, and `keyedRegistry`, with no vector mismatch. The combined model is not a Solidity harness column and must remain classified as model-level evidence only.
