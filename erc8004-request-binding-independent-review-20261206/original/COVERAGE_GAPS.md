# Coverage gaps and unresolved guarantees

## Execution boundary

The repository's documented Foundry command was attempted, but `forge` is unavailable in the review environment. Therefore the original Solidity harness was **NOT_RUN**. The seven vectors were independently replayed with a separate Python reference model that does not import the Foundry harness or repository Solidity. This is model-level conformance, not deployed bytecode execution.

No live chain, RPC, testnet, transaction, deployment, validator contract, or external URI was used.

## Specification and profile gaps

- PR #2314 uses `SHOULD`/`SHOULD NOT` for payload binding; it does not turn the behavior into a registry-enforced `MUST`.
- The PR does not fix a canonical request-document format. This review's model parses the JSON shape used by the corpus.
- Chain ID and validator address are optional in PR #2314. A payload that omits them cannot receive the corresponding domain-binding protection. The proposed combined profile strengthens these fields to required profile inputs; that is a proposal, not adopted ERC text.
- A validator that does not implement the payload check remains outside the validator-side guarantee. The combined model assumes every validator in the profile is conforming.
- A validator-controlled policy can still answer its own requests if it intentionally ignores the profile. The profile cannot make a nonconforming validator honest.

## Registry and compatibility gaps

- Keying by `(agentId, requestHash)` changes `validationResponse`, `getValidationStatus`, `getValidatorRequests`, events/indexer assumptions and adapter interfaces. No migration or compatibility implementation was tested.
- The local `KeyedValidationRegistry.sol` is corpus-only, explicitly unaudited and undeployed. It is not evidence of an ERC-compatible production implementation.
- No upgrade, proxy storage, historical state, reorg, replay, concurrency, mempool ordering or cross-chain deployment behavior was tested.

## Data and attribution gaps

- The corpus verifies the supplied UTF-8 document bytes against the supplied request hashes; it does not prove that an off-chain URI serves those bytes, remains available, or is authenticated by a content-addressed transport.
- No malformed JSON, parser ambiguity, duplicate-field, Unicode normalization, URI substitution, or document-fetch failure campaign was run.
- Identity registration coverage is limited to the seven sequences. Transfer, approval revocation, agent-wallet metadata, and registry replacement are not covered.
- The model demonstrates declared identity/attribution/domain behavior for the seven scenarios. It does not establish truth of validation results, validator independence, reputation quality, payment authorization or general ERC-8004 conformance.
