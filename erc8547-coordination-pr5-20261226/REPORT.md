# ERC-8547 coordination PR #5 · Independent verification

**26 December 2026 · Independent technical review · PASS within the tested scope**

The Python correction resolves the reported whole-record exception. Every tested replacement produced the same complete output as JavaScript and as removing the affected key. The two signed coordination examples verify. Providing the author's original replacement list would make the historical crash count exactly reproducible.

[Pavlo Tvardovskyi](https://github.com/pipavlo82) · [Attribution and AI disclosure](README.md) · [Replay instructions](README.md#offline-replay)

## What was checked

[PR #5 in alextitonis/ERCs](https://github.com/alextitonis/ERCs/pull/5) was open and unmerged at 15:58 UTC. GitHub returned zero check runs for the head in both repositories and zero target status entries. The results below come from local execution. [The upstream ERC draft PR](https://github.com/ethereum/ERCs/pull/2319) still pointed at the base. [Source snapshot](pins/status.json)

| Revision | Git commit |
|---|---|
| Parent and base | [3cef97959411148287cd1e0c48e0318b4953ca01](https://github.com/alextitonis/ERCs/commit/3cef97959411148287cd1e0c48e0318b4953ca01) |
| Reviewed head | [08aba5cca8117ce1b8b3c8565f9a4ce40fe957fd](https://github.com/KBryan/ERCs/commit/08aba5cca8117ce1b8b3c8565f9a4ce40fe957fd) |

The two complete Git trees each contain 3,169 file entries. Only [check.py, lines 158–164](https://github.com/KBryan/ERCs/blob/08aba5cca8117ce1b8b3c8565f9a4ce40fe957fd/assets/eip-8547/coordinations/check.py#L158-L164) changed. The helper now returns an unavailable intent and payload when a record is missing or has a non-object JSON type. The profile, JavaScript, signature code and test vectors are unchanged. [Exact diff](pins/change.diff)

## 1 · Regression and decision semantics

The [original report](https://ethereum-magicians.org/t/30655/69) identified the Python exception. [The author's follow-up](https://ethereum-magicians.org/t/30655/70) reported agreement on 1,056 replacements. The PR body also reports 600 baseline exceptions and a skipped signature check. The sensitivity run below reproduces the aggregate count under one possible mix. The exact replacement list was absent from the PR and its patch.

The unmodified Python CLI with cryptography, optimized Python, Node 24 and Node 26 each passed **70/70** on both revisions. The Python run without site packages passed **69/69** and explicitly skipped ML-DSA-65. The 70 checks consist of 65 cases and five supporting checks, including one signature verification for case A. [Transcripts](results/cli.json)

The [independent reader](review/profile_reader.py) applied the written priority rules, EIP-712 and ABI encodings and payment effect logic to the supplied evidence. It produced **65/65** expected cases with 72 entries, comprising 35 confirmed, 21 unknown, 10 refuted and 6 malformed. The evaluator takes no case ID or expected result. The published expectations and upstream code were visible during this review, so this is an open comparison.

| Trial set | Inputs | Base Python exceptions | Head exceptions | Head = JS = independent reading |
|---|---:|---:|---:|---:|
| Primary, 16 non-object values per record | 1,056 | 800 | 0 | 1,056 |
| Empty object | 66 | 0 | 0 | 66 |
| Omitted key | 66 | 0 | 0 | 66 |
| Post hoc, 12 non-objects and 4 incomplete objects | 1,056 | 600 | 0 | 1,056 |

The two 1,056-input sets overlap. Each uses the same 66 record positions. In the base code, 50 positions raised `AttributeError` for every non-object replacement. Earlier decisions or unrelated records kept the other 16 from that path. Hence 50 × 16 = 800, while 50 × 12 = 600. Changing one value to an empty object gave 750. These counts demonstrate sensitivity to composition. The original replacement list remains unverified. [Values](review/replacements.json) · [Per-value counts](results/counts.json) · [Alternative mix](results/composition.json)

**Why a complete output comparison matters.** Removing one record changed 47 of 66 position-specific results. S, BL and BM already lacked usable intent evidence. In AD, one entry became `unknown / intent_not_available`, while the other remained `confirmed` and its payment effect changed to `ambiguous`. AF retained `sameAs: 0` for the duplicate. Earlier evidence-based reasons stayed intact. [All omission controls](results/absence-controls.json)

## 2 · ML-DSA-65 and signed content

Both coordination attestations pass with the published 1,952-byte key and their 3,309-byte signatures. I rebuilt each canonical UTF-8 message from its fields, including the ordered entries, recursively derived Merkle root and wallet set. Verification used the original message bytes in pure mode with an empty context, as specified by [the pinned ERC draft](pins/head/ERCS/erc-8547.md) and [NIST FIPS 204](https://csrc.nist.gov/pubs/fips/204/final).

| Signed example | Entries | Message bytes | Original signature | Reconstructed message |
|---|---:|---:|---|---|
| Coordination case A | 1 | 308 | Valid | Identical |
| Base Sepolia example | 7 | 305 | Valid | Identical |

The wider scan covered all 15 JSON files under the head's ERC-8547 assets. **13 full-size signature occurrences represent 10 distinct signed messages with one public test key.** The core v1 signature also appears in R0, R1 and R2. Four 8-byte placeholders in the anchor-order example are excluded.

- All 13 occurrences verified over the supplied message bytes with Python cryptography, pqcrypto, dilithium-py and Node.js 24 and 26. These are five runtime paths. Node and cryptography share the OpenSSL family.
- Each path rejected **39/39** negative controls across 13 occurrences. Each occurrence was checked with an appended line feed, a changed signature byte and another fixture's signature. Repeated records count again in this denominator.
- **12/13** reconstructed messages matched the enclosed records. R1 deliberately drops the third entry. Its original signature still verifies over the supplied three-entry message. All paths rejected the rebuilt two-entry message. R2 retains a valid inner signature while the outer request uses a numeric agent ID where a decimal string is required. [Request fixtures](pins/additional/assets/eip-8547/request-vectors.json)

The case A report bytes were also reconstructed. The Keccak-256 digest is `0x69cfb67a5d5f318113a50282203c750de07693779baa4613fdc6d416c018abd3`. [Per-record and control results](results/signatures.json) · [Python API](https://cryptography.io/en/stable/hazmat/primitives/asymmetric/mldsa/) · [Node crypto API](https://nodejs.org/api/crypto.html)

## 3 · Historical Base Sepolia replay

Between 15:53:53 and 15:53:57 UTC I read Base Sepolia (84532) through the public Tenderly gateway. [Base's public endpoint](https://docs.base.org/get-started/connect-to-base) returned the same selected receipt fields and logs for all seven citations. It reported pruned history for an old block request, so the full replay used Tenderly for block metadata, history and proposal calldata. The comparison across endpoints covers the seven cited receipts only.

The capture contains **19 transaction receipts**, including the seven cited transactions and twelve earlier proposal and acceptance receipts. I decoded six proposal calls, recomputed the six intent and payload hashes, and compared the resulting records with the upstream JavaScript decoder. The separate reader and both upstream languages agreed on all seven outcomes. [Captured evidence](pins/base-sepolia-rpc.json) · [Replay summary](results/base-summary.json)

| Entries, zero-based | Result | Evidence boundary |
|---|---|---|
| 0–4 and 6 | 6 confirmed executions | All six payload effects are `unread / format_not_listed`. Payment effects remain unverified. |
| 5 | 1 refuted, `not_executed` | [The cited transaction](https://sepolia.basescan.org/tx/0x2b0989c0f2a39905ff06e3114058bfce590fd15c755bcd6efa23e73a48ccb0f0) records acceptance and lacks an execution event for the intent. |

The only change in the new report was `source.finalizedBlock`, from 75,195,808 to 76,887,305. Using the original height as a separate serialization control reproduced the published file byte for byte, including its trailing LF. The live-height report remains separate. [Published report](pins/head/assets/eip-8547/coordinations/runs/base-sepolia.report.json) · [Fresh report](results/base-current.report.json)

The log was created retrospectively with a public test key and placeholder registry identity. The signature establishes consistency with the supplied key and bytes. The review leaves the signer’s real identity, mandate, payment settlement and the general security of the algorithm outside scope. Chain evidence is an RPC observation without a consensus proof. The regression exercise concerns whole records in the existing evidence map.

## Replay and provenance

[Offline instructions](README.md) · [Checksum list](SHA256SUMS) · [Source pins](pins/pins.json) · [Reproduction runner](reproduce.py)

| Material | SHA-256 |
|---|---|
| Coordination vectors | `aa09e062e2aae86b760d46096f6b1a82c331d0a09f4233bca86c86ba56e33a8b` |
| Reviewed check.py | `3e044a96a685f79797056718530c1d8c9fe2ef4bd095f0d2d8c08366d3e1ebba` |
| Independent replacement definitions | `8f6292e180d613c79cb5aa2e607acdd8bef91e5f12f9944f6c826a9cc3953b01` |
| Public-key bytes | `d3a1e51ecf491b79ca7691bd269271f8d8e8d94313a6abcc6c8ae8bc34b5f9aa` |
| RPC field capture | `29f8e1fb0e2700e5c1152fc77e287f95317b6e1220b095852b6160b68adb19d5` |
