# Does a signed PASS establish independent evaluation?

**Independent offline check · 25 December 2026 · Ethereum Magicians [proposal #4](https://ethereum-magicians.org/t/30939/4), [scope #6](https://ethereum-magicians.org/t/30939/6) and [follow-up #10](https://ethereum-magicians.org/t/30939/10)**

A valid evaluator signature was present in all four synthetic cases. **Only the two cases with a trusted, action-specific attestation satisfied the fixed independence rule.** Without that attestation, control of the evaluator remains unknown. This result gives no evidence that either party actually controls the evaluator.

| Draft | Available evidence | Receipt signature | Independence under the fixed rule |
| --- | --- | --- | --- |
| v1, 16 fields | A · signed PASS alone | Valid | NOT_ESTABLISHED |
| v1, 16 fields | B · identical signed PASS plus attestation | Valid | SATISFIED |
| v2, 17 fields | A · signed PASS alone | Valid | NOT_ESTABLISHED |
| v2, 17 fields | B · identical signed PASS plus attestation | Valid | SATISFIED |

The result concerns one consumer requirement. It makes no decision about payment, execution, full conformance or real-world ownership.

## What stayed fixed

The original V01 inputs supply an evaluator address and a declared signer, with no signature bytes or control attestation. For each draft I copied V01, replaced only the evaluator field with the same synthetic signer and obtained a new [EIP-712](https://eips.ethereum.org/EIPS/eip-712) signature offline. The untouched source digests are checked separately. The two drafts have different schemas and signatures. **Within each pair A and B use the same signed bytes**, the same test clock and the same policy. V2 includes the signed criteria hash from example A. V1 has no such field.

- Evaluator used in the experiment — `0xaa41acbe99564a495ca0ae115e61683dfa5fb1fc`
- Trusted attester pinned in [policy.json](policy.json) — `0xf6b21db32d696624db30361313460f9130103261`
- Simulated time from V01 — `1798023600` (2026-12-23 11:00 UTC)
- Policy SHA-256 — `dcec67a9a0d93b06a5e632bb3ef17ec2f78c46e3a30ccf82b6b66695869c99c2`

The consumer requires a fresh, valid, correctly bound PASS, a nonzero evaluator distinct from the client and provider, and the signed disclosure `INDEPENDENT`. A separately trusted signer must confirm that neither party controls that evaluator for this job. The confirmation binds the policy, full receipt digest, job, evaluator, two control claims and a validity window inclusive at the start and exclusive at the end. Its domain and schema are local to this experiment. The attester serves as a synthetic trust assumption. A signature cannot establish the truth of its statement.

Both signatures use disposable test identities. No private keys are included. No production wallet, transaction, RPC call, on-chain registry or ERC-1271 implementation was used for the experiment.

## What the draft could clarify

In v1 the consumer may require extra evidence. This check opts in. In v2 the [independence rule](https://github.com/minikwave/erc-xxxx/blob/8d3c9e94580fd8ac3a0f5c08507b8094c2e96dfc/package/erc-xxxx.md#L86) and [consumer procedure](https://github.com/minikwave/erc-xxxx/blob/8d3c9e94580fd8ac3a0f5c08507b8094c2e96dfc/package/erc-xxxx.md#L244) require a separate attestation when policy requires independence. The [registry description](https://github.com/minikwave/erc-xxxx/blob/8d3c9e94580fd8ac3a0f5c08507b8094c2e96dfc/package/erc-xxxx.md#L434) explicitly limits its check to addresses and self-disclosure.

[V2 V01](https://github.com/minikwave/erc-xxxx/blob/8d3c9e94580fd8ac3a0f5c08507b8094c2e96dfc/package/test-vectors/verdict-vectors.json#L93-L152) sets `requireIndependentForAction=true`, expects `EXECUTE` and counts an independent quality signal. Its inputs leave the external attestation unspecified. A reader can reproduce the address test, but cannot establish the stronger policy result from those inputs alone.

**Suggested clarification.** Label which result comes from the registry. For the consumer result, either state that a valid attestation was already checked or add A and B with separate expectations for signature validity and independence. V14 and V15 address different questions about the evaluator's address and disclosure.

## Reproduce the experiment

Use Python 3.12 with the two packages in [requirements.txt](requirements.txt). From this directory, run the following commands once dependencies are available. No network is required by the checks.

```text
python -B check.py
python -B -m unittest -v test_cases
```

[results.json](results.json) records every outcome, digest and policy identifier. The test suite compares a fresh run against the saved results. [v1.json](v1.json) and [v2.json](v2.json) each store one signed receipt, one signed confirmation and 13 signed controls. Controls include a different job, receipt, evaluator or policy, an untrusted signer, evaluator self-attestation, incomplete control claims, time boundaries, self-report, stale receipt and mismatched binding. All 26 were insufficient. The tests also reject altered bytes and cross-version reuse.

The policy identifier hashes compact ASCII JSON with sorted keys, no whitespace or trailing newline. The signed-receipt comparison hashes the same encoding of the array of type string, domain and signed envelope. These comparison hashes differ from the raw file checksums in MANIFEST.sha256. EIP-712 digests use Keccak-256.

## Independent comparison of the source data

| Source | ZIP bytes | Manifest files | EIP-712 digests | Compared fields |
| --- | ---: | ---: | ---: | ---: |
| [Original v1 announcement](https://ethereum-magicians.org/t/30939/10) · [audit](audit-v1.json) | 32,778 | 7/7 | 10/10 | 50/50 |
| [Public v2-draft release](https://github.com/minikwave/erc-xxxx/releases/tag/v2-draft) · [audit](audit-v2.json) | 45,965 | 7/7 | 18/18 | 90/90 |

Compared each row's digest, structural validity, binding, address predicate and freshness. The source field `isIndependent` denotes only the address predicate. The v2 check also recomputed criteria examples A and B and confirmed that the paired input under V11 repeats V01. The source checks do not establish all expected dispositions, signature validity on the original unsigned examples or registry state transitions. No upstream verifier was executed.

| Pin | Value |
| --- | --- |
| v1 ZIP SHA-256 | `b57ba3272e1b4ff14ed47af4bb43ab1cf5cce9e620910b2b5a43bf0932aa9db4` |
| v1 computed type hash | `0xebdeb6cc4c5b7a889499990fe8a4c28c19ec36b10149bdbdaa89ef39bae6570d` |
| v2 ZIP SHA-256 | `a3e4debb474930d3b352347c921a5a975ce3eeaebf64c770ae604f441908298f` |
| v2 computed type hash | `0xb63ce326116ae2433be180da4359ed10402eb1df680d332553f96e63c816ea86` |
| v2 tag commit | [8d3c9e94580fd8ac3a0f5c08507b8094c2e96dfc](https://github.com/minikwave/erc-xxxx/tree/8d3c9e94580fd8ac3a0f5c08507b8094c2e96dfc/package) |

All eight v2 files, including the manifest, match the tagged tree. Neither original ZIP is redistributed here. To repeat the optional input checks, supply the corresponding original archive separately. The checker validates the exact archive pin before reading members in memory.

```text
python -B audit_packages.py path/to/original-v1.zip
python -B audit_packages.py path/to/original-v2.zip
```

The fixture builder used eth-account 0.13.7 locally. This independent replay uses the supplied public signatures, explicit typed encoding, PyCryptodome and libsecp256k1 through coincurve. The signed input files are immutable for this run.
