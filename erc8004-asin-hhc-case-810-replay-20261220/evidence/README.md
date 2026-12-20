# ASIN-HHC case 810 | Independent offline replay

The published [case](https://asin-hhc.org/case-810) and the agreed scope in [ERC-8004 post 547](https://ethereum-magicians.org/t/erc-8004-trustless-agents/25098/547) identify ledger records 807 through 813 and four public packets. The two builder packets describe different sweep heads.

## Result

| Check | Observed |
| --- | --- |
| v1 entry digests | 7 of 7 match |
| Internal predecessor links | 6 of 6 match |
| ASNB/3 packet frequencies and seals | 4 of 4 match |
| Within-role links from sequence 1 to 2 | Both match |
| 810 | REJECT consistent with the result digest mismatch |
| 811 | ACCEPT consistent with the result digest match |

The disagreement at 810 is the expected finding. All three records for each cycle carry the same declared result hash. Both verifier verdicts agree with their ledger entries.

| SHA-256 input | Digest |
| --- | --- |
| 810 declared | c70ab185e48ec058d47aa1ece60d9d530f99961dfabb3a47c387ffa326151552 |
| 810 recomputed from received object | 7f57f7a14e5b2e453aedec0b5c0b87a2d3ddf32ff10dd4264b5416541f0f03df |
| 810 additionally excluding author and cycle_id | c70ab185e48ec058d47aa1ece60d9d530f99961dfabb3a47c387ffa326151552 |
| 811 declared and recomputed | 80c05e22f793d34782cfbda2297435359c118fa9bd2c9d5f1bb27206d2347b96 |

Removing just one of the two fields at 810 did not reproduce the declaration. This is consistent with a digest taken before adding both fields. The original builder's sequence of operations is outside this replay.

## Reproduce

Extract the folder and run this command from it with Python 3.9 or newer. The original run used Python 3.12.10.

    python -I -B replay.py

Compare the printed JSON with result.json. The script uses only the standard library, reads local files and makes no requests. It checks each frozen file against inputs.json before parsing. A failed check stops the run. The upstream script was read for format details. No upstream code ran.

## Inputs

Captured 2026-12-20T02:34:30Z. Each digest below covers the raw response body.

| Input | Bytes | SHA-256 |
| --- | ---: | --- |
| [ledger-807-813.json](https://asin-hhc.org/ledger/range?from=807&to=813) | 6831 | eb89a559876cb2ad34853c99871eec6808c01312fbcb4afe8e0085717a21386b |
| [builder-000001.packet](https://asin-hhc.org/case-810/builder-000001.packet) | 885 | dbd1de05bae931b9d1b823923247d41daaf753768e9f65ef07c0c5029434e21a |
| [verifier-000001.packet](https://asin-hhc.org/case-810/verifier-000001.packet) | 478 | abd4b2cf3d575351a52ca5fe6ac52cca763e9fac04a47bb11ac4a6c54ae82c54 |
| [builder-000002.packet](https://asin-hhc.org/case-810/builder-000002.packet) | 885 | 7b7fb422ff62bd50ba4e182c1836bd9cfb40c1731a3f874a0cb50d3956789067 |
| [verifier-000002.packet](https://asin-hhc.org/case-810/verifier-000002.packet) | 476 | d4d1dfe8ec57147be4201421b900c63866ca0e616b475761465275464972ed35 |

The export timestamp changed on a repeat fetch. The seven entries were identical. For comparison across fetches, serialize only the entries array in order with Python json.dumps, sort_keys=True, separators=(',', ':'), ensure_ascii=True, encoded as UTF-8 with no final newline. Its SHA-256 is a2868c5cdf5a1c5e19a28aa255bdfc55176bf7762062354798f0a54a7c10289f.

The historical entry hash at 813 is 7079612e5c248d4347be4457b182f4aa536225a81f3b34e0096145c1c1e7ffd0.

## Procedure and limits

1. Recompute the v1 hashes over actor, kind, payload, prev_hash and ts with the same JSON settings. Preserve payload as the exact JSON string. Check the six internal links and the published entry hash at 813.
2. For each packet, compute hz from the first SHA-256 byte of the UTF-8 payload line modulo 144 plus 432. Compare the first 16 hex digits of SHA-256 of concatenated glyph, hz, seq, prev and payload with the seal. Confirm sequence and predecessor links separately for builder and verifier.
3. Bind the cycle IDs, seals, declarations and sweep heads to records 809 through 811. Recompute each builder result over sorted compact UTF-8 JSON, ensure_ascii=False, excluding proposals and result_sha256. Compare with the declaration and the verifier packet. At 810 also compare the additional field omissions shown above.
4. Compare the derived hash finding with the verifier flags, their reported conjunction and the ledger verdict. No separate proof of the other verifier checks follows from this comparison.

The original snapshot files were not among these inputs. The two full sweeps and their historical liveness were not independently verified. These unkeyed checks establish internal consistency only. They do not authenticate the sender, prove ledger completeness or establish an independent external anchor. Neither 812 nor 813 has its own packet pair in this bundle.
