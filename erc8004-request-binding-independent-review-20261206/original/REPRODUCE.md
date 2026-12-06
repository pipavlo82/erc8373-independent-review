# Reproduction instructions

All source work is read-only and uses the isolated workspace:

`D:\PAVLO HQ\Workspaces\erc8004-request-binding-independent-review-20261206`

Frozen repository checkout:

`achemperety/exactzk-zk-inference-escrow@3814e28f9b3038896ead3af796a6d5f66f1c9a49`

Reference registry submodule:

`erc-8004/erc-8004-contracts@b9e466c250744a7e06b13dff9d3c2844ed64f825`

PR #2314 normative source:

`ethereum/ERCs@9880bf4e14c03f02990620b8fbc3e06ee9b0b094` (`ERCS/erc-8004.md`)

## Independent model replay

```powershell
Set-Location 'D:\PAVLO HQ\Workspaces\erc8004-request-binding-independent-review-20261206\review'
python -B -X utf8 .\replay_models.py > .\replay_results.json
```

The model validates the seven document Keccak-256 request hashes, executes the seven step sequences under `control`, `payloadBinding`, `keyedRegistry`, and the proposed `combined` profile, derives results before comparing the supplied expected fields, and runs six positive controls.

Expected model summary:

```text
control: 7/7 supplied expected fields matched
payloadBinding: 7/7 supplied expected fields matched
keyedRegistry: 7/7 supplied expected fields matched
combined: 7/7 model-level scenarios passed
positive controls: 6/6
```

## Original Foundry harness

The repository README command was attempted from `repo`:

```powershell
Set-Location 'D:\PAVLO HQ\Workspaces\erc8004-request-binding-independent-review-20261206\repo'
git submodule update --init --force lib/erc-8004-contracts lib/forge-std lib/openzeppelin-contracts lib/openzeppelin-contracts-upgradeable
forge test --match-path 'test/erc8004-request-binding/*' -vv
```

Result: **NOT_RUN**, because the `forge` executable is not installed in the environment. No dependencies were changed upstream and no replacement execution is mislabeled as a Solidity harness run.

## Integrity checks

`SOURCE_PINS.json` records full commits, Git blobs, and SHA-256 values. `SHA256SUMS` covers every deliverable and copied public corpus file. The ZIP was extracted into a clean temporary directory; manifest coverage and every listed digest were recomputed.
