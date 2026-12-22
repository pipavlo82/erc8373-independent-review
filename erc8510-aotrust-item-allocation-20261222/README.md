# One payment, two items, three independent checks

Synthetic inputs for [Pavlo's proposal in #49](https://ethereum-magicians.org/t/erc-8510-inference-receipts/30464/49) and [AOTrust's reply in #51](https://ethereum-magicians.org/t/erc-8510-inference-receipts/30464/51). This exercise uses a standalone encoding for a hypothetical item reference. It makes no changes to ERC-8510 or the existing 239-byte PDR. There are no real transactions.

## Read the signed bytes

All inputs are in `vectors.json`. Decode each `bytes_hex` as hex and verify the detached `signature_hex` over those exact bytes with pure Ed25519. Each key is a raw 32-byte public key in hex. Each signature is 64 bytes in hex. There is no prehash, prefix, BOM, trailing newline or envelope. Do not sign or verify the outer JSON or the hexadecimal characters.

This fixture uses two independent test keys to separate the payment allocator from the receipt issuer. Use `keys.allocation_ed25519_hex` only for `allocation` and `keys.issuer_ed25519_hex` for all three receipts. Treat these keys as fixed inputs for this exercise. They carry no claim about real identities.

The messages use compact UTF-8 JSON. The fixed field order is `transaction, total, items` for the allocation, `item_id, amount` for each allocation item, and `transaction, item_id, amount` for receipts. All strings are plain ASCII and all amounts are positive integers in synthetic units. The supplied bytes are authoritative. The outer `case` and fresh `receipt_id` are labels only. Neither is a signed assertion or a settlement key.

## Evaluate each case separately

Verify the allocation signature once. Confirm that A and B are distinct, total 10 units, and receive 5 each. The unsigned snapshot is a fixed test assumption. It names the same transaction, records A as settled for 5 and leaves 5 available. Stop and report an input problem if the allocation or snapshot is inconsistent.

Start each case from the same snapshot. Never carry changes from one case to another.

- `signature_valid` uses only the receipt bytes, the receipt signature and the issuer public key. It has no dependency on the snapshot.
- `item_eligible` uses the receipt's transaction, item ID and amount plus the verified allocation and the snapshot. Require the same transaction, an exact item and amount match in the allocation, enough remaining units and an unconsumed pair of transaction and item ID. Compute eligibility independently of the receipt signature verdict. No payout is executed.

Please return one row for each of A, B and C with `signature_valid`, `item_eligible` and a short reason, plus the SHA-256 of the input file you used. The expected outcomes have already been discussed publicly. This is an independent implementation check with known expectations.
