# ERC-8547 × ERC-8373 — Phase 3 Independent Production Evidence Replay

**Reviewed baseline:** `ethereum/ERCs#2319` at `e2a728ee048587b89f18f64aaeeb5c8c039f541b`; base and merge-base `82c4965764958e97a2d8bcd67e347d8c964bd4f3`.

**Verdict: ITERATE / Production HOLD.**

## What was independently established

The raw signed-day response was retrieved with HTTP 200 and its bytes match the supplied SHA-256 `f6e31b9046c98093dc79b004330187361d9ec1fc5f41f4de4131faf3a4e054d2`. The response contains three trade lines, an entries root, a legacy JSON message, an ML-DSA-65 public key/signature, a message leaf and five proof siblings. An independent Python implementation (`dilithium_py` plus PyCryptodome Keccak) and an independent Node implementation (`@noble/post-quantum` plus `@noble/hashes`) both verify the signature and recompute the entries root, leaf and expected 24-leaf daily root `0xecf21339c70a6513982909fd1ee46343866fe1e2647c062ffdcf02cf5f6b6214`. Modified message, signature, public key, trade list and proof controls are rejected.

The Bitcoin log bytes match `e41ca42af4125d4617d813dc90f9da8325505d92ed5074d2f0d0c7a2c4049c6e` and commit to the same daily root and 24 leaves. Two independent Bitcoin block-height APIs return the expected block-979011 hash `00000000000000000002d1c39cd11460cd0e703e721b2863bc06d035fed1403`. The raw OTS endpoint could not be retrieved because both attempts failed at TLS handshake; therefore OTS cryptographic verification is not established.

On Robinhood Chain (chain ID 4663), two independent RPCs agree on the V1 anchor receipt, V1 contract address, status `0x1`, anchor transaction block `130707976`, block hash `0x7e37b98d399797b380c138b29370fde4492ea78137b0253114fa3b1bd848ff62`, and event data containing the expected root and leaf count 24. Historical `eth_call(rootOf(20791))` is unavailable on both public RPCs because the requested state is pruned; the event is retained as the independently observed anchor evidence. The V2 proxy `0x934410886BAd7F8060813b42153EAE6914539c30` was queried separately and returned zero state for day 20791 with quorum 3; V1 evidence is not attributed to V2.

## What is not established

PR #2319’s new completeness rules are not satisfied by the production response: it does not identify a checked activity source or its coverage, and its completeness fields are null. The independent source-relative oracle demonstrates why a 3-line trade projection cannot be promoted to global completeness. Historical attribution, action-time authority, anchor-time authority and current authority remain unestablished because no authenticated ownership/epoch chain or registry history is included. `key_now == public_key` is only a field equality, not proof of prior authority.

The OTS artifact, OTS proof path, and Bitcoin confirmation/finality assumptions are not independently verified. RPC agreement, a successful receipt and a matching event are not consensus-finality proofs. Full 24-leaf enumeration and authenticated historical completeness are not available from the endpoint.

## Ownership epochs

The author explicitly states that production ownership epochs are not implemented. No synthetic epoch fixture is used to upgrade this status. The six-output matrix therefore keeps all authority outputs separate from integrity.

## Historical survivor

The Phase 1 `UNEXPLAINED_SURVIVOR` is preserved in the frozen Phase 2 archive. The original mutant bytes are not available in this workspace, so this package does not claim exact replay of that survivor.

## Next gate

ITERATE: add an authenticated source/coverage commitment, an authenticated ownership-epoch/authority profile, and a retrievable OTS artifact (or explicitly state those outputs as unknown). Production remains HOLD.
