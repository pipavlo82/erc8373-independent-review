# Proposed combined request-binding profile

Profile name: `erc8004.request-binding.combined-v0`  
Status: **proposed local model only; not adopted ERC-8004 text and not deployed**.

## Intended security invariant

The registry identity and the validator's interpreted payload must identify the same request subject and domain. A copied hash must not block the intended agent, and a validator must not record a response when the document names a different agent, chain or validator.

## Proposed rules

1. Store and look up a request by `(agentId, requestHash)`. The request event, response event, status lookup and validator queue must carry the agent identity needed to address that key.
2. Define a canonical request-document profile. The document MUST contain `agentId`, `chainId` and `validatorAddress`; `requestHash` MUST be Keccak-256 of the exact UTF-8 bytes of that document.
3. Before responding, every conforming validator MUST compare all three payload fields with the registry key, the execution chain ID and its own address. Any absence, parse failure or mismatch means **no response transaction**; it must not be converted to response `0`.
4. The registry MUST still enforce the existing owner/operator authorization and response validator authorization rules.
5. A response is counted only for the exact `(agentId, requestHash)` key that passed the checks.

Rules 1–3 deliberately strengthen PR #2314's `SHOULD`/`MAY` language for this named profile. They are not claims about the current ERC-8004 standard or the frozen repository.

## Independent model result

The isolated Python model reproduced the supplied results for all three existing columns (7/7 each) and evaluated the combined profile independently on all seven vectors (7/7 model scenarios). The combined outcomes are: copied records remain separate; copied documents are refused for agent mismatch; valid owner requests are answered; missing agent ID, wrong chain ID and wrong validator are refused without a counted response.

## Compatibility and assumptions

This profile is not wire-compatible with the current reference registry because the key and several read/write functions change. An adapter or versioned registry would be required. Every validator and indexer must understand the canonical payload and the new key. The profile assumes the fetched document bytes are the bytes hashed by `requestHash`; it does not itself provide URI availability, content authenticity beyond the hash, validator independence, truth of the validated work, or protection against a deliberately nonconforming validator.

Acceptance for a future implementation would require: exact normative text, canonical serialization rules, a versioned interface, independent registry and validator implementations, positive/negative vectors, malformed-document controls, migration tests, and live/deployed evidence kept separate from this model result.
