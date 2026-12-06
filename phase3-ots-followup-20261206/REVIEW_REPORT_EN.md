# ERC-8547 × ERC-8373 — Phase 3 Bitcoin/OpenTimestamps Follow-up

**Frozen predecessor:** `ERC8547_ERC8373_PHASE3_INDEPENDENT_PRODUCTION_EVIDENCE.zip`, SHA-256 `30a252d7e016d4f97cb2544002648ca680d6b7ab47b1a56131d1a7b8549a7c6b`.

**Previous published commit:** `7df46814d48d556e7d4a8a77e517d351d887e835`.

**Overall status:** **ITERATE / Production HOLD**.

## Scope and provenance

This read-only follow-up examines only the newly supplied detached OpenTimestamps artifact and its Bitcoin binding. Phase 1, Phase 2 and Phase 3 artifacts were not rewritten. The public forum source is preserved as `raw/forum-post-78078-response.json`, with the raw post text, URL, author and timestamp recorded in `raw/forum-post-78078-metadata.json`.

The author’s Base64 was decoded from the public post, never transcribed from a screenshot. The decoded bytes are 2,648 bytes and hash to `a79d0bd6b8fcd780c9013685397bffa56bec64e5d4d0b588311403cfc8dbfbcd`.

## Independent replay

The saved log is 259 bytes and hashes to `e41ca42af4125d4617d813dc90f9da8325505d92ed5074d2f0d0c7a2c4049c6e`. Parsing with `opentimestamps-client` 0.8.0 / `opentimestamps` 0.5.0 gives a detached SHA-256 file digest identical to that log hash. A local recursive replay recomputed every serialized append, prepend and SHA-256 edge; no edge diverged.

The proof contains four calendar branches. The parser exposes six terminal attestations: four pending calendar attestations and two `BitcoinBlockHeaderAttestation(979011)` records. The two Bitcoin records are the terminal continuation of two branches that also contain a pending calendar node. Thus the forum wording “two of its four calendar paths end in a Bitcoin attestation” is compatible with the parsed tree; counting terminal records alone yields 2 Bitcoin + 4 pending.

Both saved Blockstream and Mempool responses agree on height 979011, the 80-byte header, the block identifier and merkle root. Parsing the header with `python-bitcoinlib` and independently double-SHA256 hashing it gives:

- block hash: `000000000000000000002d1c39cd11460cd0e703e721b2863bc06d035fed1403`;
- header merkle root (display order): `7d3619f7603c32d6a05af53edcb47a9a3941e142b9681fdfca19c07f25c5d5fa`;
- internal little-endian merkle-root bytes used by the header verifier: `fad5c5257fc019cadf1f68b942e141399a7ab4dc3ef55aa0d6323c60f719367d`.

The reference attestation verifier accepts both saved headers, and the replayed OTS commitment path reaches those internal merkle-root bytes. This establishes a scoped cryptographic binding from the log digest to the observed Bitcoin block header.

## Exact pin discrepancy

The block hash literal in the requested task is preserved verbatim and has length 63: `00000000000000000002d1c39cd11460cd0e703e721b2863bc06d035fed1403`. The actual provider height responses and header recomputation contain the 64-character hash with one additional leading zero. This mismatch is reported, not normalized. It is an input-pin defect/ambiguity, while the OTS/header replay against the actual 64-byte-derived value is successful.

## Evidence-chain boundary

The OTS timestamps the SHA-256 digest of `2026-12-04.txt`. That file contains the daily root `0xecf21339c70a6513982909fd1ee46343866fe1e2647c062ffdcf02cf5f6b6214`, the 24-leaf declaration and the V1 anchor reference. The timestamp therefore binds the log bytes, not the truth of its trades, the completeness of its activity source, or the historical authority of its signer. The V1 anchor evidence remains event/receipt evidence; the historical `rootOf` state remains pruned. No claim of Bitcoin consensus finality is made from two HTTP providers and a header alone.

## Six outputs

`SIX_OUTPUT_VERIFICATION_MATRIX.json` preserves the prior separation. Integrity remains `VERIFIED_SCOPED` with the OTS delta included. Completeness, historical attribution, action-time authority, anchor-time authority and current authority remain `NOT_ESTABLISHED`. The timestamp does not upgrade any of those outputs. The historical Phase 1 `UNEXPLAINED_SURVIVOR` remains preserved without an exact mutation replay claim.

## Reproduction

Run with Python 3.12 and the pinned reference packages:

```powershell
$env:PYTHONPATH = '.\\deps'
python .\\verify_ots.py
python .\\verify_ots.py
python -O .\\verify_ots.py
```

The three runs produced byte-identical `results/runtime-*.json` outputs in this workspace. See `REPRODUCE.md` for the exact files and hashes.

## Final conclusion

**VERIFIED_SCOPED:** the supplied 2,648-byte OTS artifact is authentic as a detached timestamp for the preserved log digest, and two Bitcoin terminal paths independently verify against the saved block-979011 headers.

**UNVERIFIABLE / NOT_ESTABLISHED:** consensus finality, historical block state beyond the saved observations, global completeness, factual correctness, authenticated ownership epochs and all authority outputs.

The research gate remains **ITERATE** and **Production HOLD**.
