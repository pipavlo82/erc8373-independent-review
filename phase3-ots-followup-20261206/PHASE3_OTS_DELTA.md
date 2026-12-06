# Phase 3 OTS Follow-up Delta

This is an additive follow-up to the frozen Phase 3 package. The prior package and its published commit (`7df46814d48d556e7d4a8a77e517d351d887e835`) are preserved byte-for-byte.

## New evidence

The original public forum response is post 505 by Alextitonis at [Ethereum Magicians topic 25098](https://ethereum-magicians.org/t/erc-8004-trustless-agents/25098/505), created `2026-12-06T19:42:41.687Z`. Its raw JSON response and raw post text are preserved. The complete fenced Base64 block decodes to 2,648 bytes with SHA-256 `a79d0bd6b8fcd780c9013685397bffa56bec64e5d4d0b588311403cfc8dbfbcd`.

The detached timestamp parses with the reference `opentimestamps-client` 0.8.0 / `opentimestamps` 0.5.0 implementation. Every serialized commitment edge was recomputed. The detached file digest equals the independently preserved Bitcoin log SHA-256 `e41ca42af4125d4617d813dc90f9da8325505d92ed5074d2f0d0c7a2c4049c6e`.

The OTS tree has four calendar branches and six terminal attestations: two Bitcoin block-header attestations at height 979011 and four pending calendar attestations. Two branches continue from a pending calendar commitment to the Bitcoin header; the four pending terminal records therefore do not contradict the four-branch description in the forum post.

Both saved Blockstream and Mempool responses agree. Recomputing the raw 80-byte header gives block hash `000000000000000000002d1c39cd11460cd0e703e721b2863bc06d035fed1403` and merkle root `7d3619f7603c32d6a05af53edcb47a9a3941e142b9681fdfca19c07f25c5d5fa`. The OTS operation path reaches the header's internal little-endian merkle-root bytes, and the reference attestation verifier accepts both headers.

## Pin discrepancy

The block-hash literal in the Phase 3 request is preserved exactly as supplied: `00000000000000000002d1c39cd11460cd0e703e721b2863bc06d035fed1403`. It is 63 hex characters. The provider responses, the header recomputation, and the Phase 3 raw height files all contain the 64-character value with one additional leading zero. This is recorded as an input-pin mismatch, not silently corrected. The OTS cryptographic replay itself is successful against the 64-character value actually returned and recomputed.

## What changed and what did not

Only the Bitcoin timestamp guarantee is upgraded to `VERIFIED_SCOPED`: the log digest is bound through the OTS commitment path to the block-979011 header observed by two providers. This does not establish Bitcoin consensus finality, historical RPC state, global completeness, factual correctness of the trades, or any ownership/authority output. The six verification outputs remain separate; the Phase 1 `UNEXPLAINED_SURVIVOR` remains preserved without an exact replay claim.

Overall research status remains **ITERATE / Production HOLD**.
