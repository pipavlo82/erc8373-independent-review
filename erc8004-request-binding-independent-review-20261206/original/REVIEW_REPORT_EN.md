# ERC-8004 Request-Binding Conformance Review

## Scope and verdict

This is a separate, read-only public-source review of `achemperety/exactzk-zk-inference-escrow` frozen at `3814e28f9b3038896ead3af796a6d5f66f1c9a49`, corpus `docs/test-vectors/erc8004-request-binding`. The review read the complete corpus README, all seven JSON vectors, the Foundry harness and both local architecture helpers, the repository's request-hash note and reproduction, the pinned ERC-8004 reference contracts, the frozen ERC text, and PR #2314's exact normative diff.

Scoped verdict: **MODEL_CONFORMANT / IMPLEMENTATION_NOT_ESTABLISHED**.

The independent Python reference model reproduced the supplied expected fields for all seven vectors under each existing architecture column: control 7/7, payloadBinding 7/7, and keyedRegistry 7/7. It independently evaluated a fourth combined model—registry key `(agentId, requestHash)` plus validator-side payload binding—and obtained the intended security behavior on all seven scenarios and six positive controls. The original Solidity harness was **NOT_RUN** because `forge` is unavailable. No live system, blockchain, deployment or upstream repository was changed.

## Source integrity and provenance

The full reference registry commit corresponding to the corpus's `b9e466c` is `b9e466c250744a7e06b13dff9d3c2844ed64f825`, resolved from the frozen submodule gitlink and checked out locally. The pinned ERC specification is `ethereum/ERCs@503591a6e80e6e1affdd6403341e25269141f046`. PR #2314 is open, documentation-only, and its full head is `9880bf4e14c03f02990620b8fbc3e06ee9b0b094`, parent `fb579ff3c954072309a3bccf4dcd211e3217207e`.

The PR adds a payload `SHOULD` for `agentId`, conditional `MAY` fields for chain ID and validator address, a validator `SHOULD` comparison, and `SHOULD NOT respond` behavior on missing or mismatched fields. It does not alter the registry interface. The exact source and Git blob/SHA-256 pins are in `SOURCE_PINS.json`; the exact normative diff is in `PR2314_DIFF.patch`.

The seven copied corpus files are byte-identical to the frozen Git objects and to `provenance/TEST_VECTORS.sha256`. The original repository corpus was not edited.

## Independent derivation and replay

The Python model is a separate implementation. It recomputes each document's Keccak-256 request hash, models identity registration and operator authorization, applies request uniqueness and validator authorization, processes queue order, and computes final request/list/summary projections. It derives these observations before reading the vector's `expect` and `final` fields for comparison. The result is 7/7 matches in each supplied column.

The three columns mean different things:

- **control:** pinned reference registry keyed by `requestHash`; no payload check;
- **payloadBinding:** same registry plus the PR #2314 validator-side checks;
- **keyedRegistry:** corpus-only local model keyed by `(agentId, requestHash)` with no payload check.

The model confirms the corpus's separation of collision prevention from validator-side attribution/domain checks. It does not treat the corpus-only Solidity helper as an audited or deployed implementation.

## Fourth architecture

The proposed `erc8004.request-binding.combined-v0` model keys requests by `(agentId, requestHash)` and requires every conforming validator to check canonical payload fields for agent, chain and validator before responding. Under that model:

- copied hashes are separate records and do not block the intended agent;
- copied documents are refused for `agent-mismatch`;
- missing `agentId` remains pending rather than being converted to response `0`;
- wrong chain and wrong validator fields remain pending and are refused;
- valid owner/operator requests are answered and counted for the intended agent.

All seven scenarios pass this model. Therefore the combined approach satisfies the declared identity, attribution and domain-binding behavior **at model level for conforming validators**. It does not establish a deployed guarantee. The profile strengthens PR #2314's `SHOULD`/`MAY` language into profile-local requirements, so it must not be presented as adopted ERC-8004 text.

## Compatibility and limits

The combined profile changes the registry key and therefore interface, event/indexer and adapter assumptions. A versioned registry or migration is required. It also requires a canonical document schema and universal validator adoption. A nonconforming or deliberately self-serving validator can ignore the checks; the profile cannot make such a validator honest.

The corpus does not establish off-chain URI availability or authenticity, validator independence, truth of the validated work, reputation quality, payment authorization, reorg/finality behavior, migration safety, parser ambiguity resistance, or universal ERC-8004 conformance. No live deployment or external validator was tested. Authenticated request-history completeness is **NOT_ESTABLISHED**.

## Execution record

`forge test --match-path 'test/erc8004-request-binding/*' -vv` was attempted and is recorded as `NOT_RUN` because the executable is unavailable. The independent model and six positive controls were run with Python 3 and PyCryptodome Keccak. `replay_results.json` contains the machine-readable per-step and final-state observations; `REPRODUCE.md` contains exact commands. The extracted ZIP's manifest and every SHA-256 entry were recomputed successfully.
