# ReceiptOS N3 · Rule 5, draft 2

[Record schema](record.schema.json) · [Cases C to H](inputs) · [Expected records](expected) · [Reader in Python](readers/read_draft2.py) · [Reader in JavaScript](readers/read_draft2.mjs)

This continues the [frozen A/B packet](../nosai-kvrm-receiptos-n3-review-20261227), which stops at rule 4. Draft 2 says what a reader records when rule 5 passes or fails, and gives six inputs for it. The wording was settled in [TSUNAGI #69](https://github.com/ogasurfproject-jpg/tsunagi/issues/69) by @pipavlo82, @fed8eb-arch and @ogasurfproject-jpg. A and B are not changed, and neither are the three v1 cases.

## Check it

```text
python3 check.py
```

Python 3.8 or later and Node.js 16 or later, nothing to install, no network. It checks the hashes, derives C to H again from the frozen packet, runs both readers on all of it and compares their output with `expected/` byte for byte. It also runs A and B, which have to stop where they stopped before.

One reader alone: `python3 -I readers/read_draft2.py CLAIM CONFIG EVIDENCE RECEIPT REGISTRY`, and the same arguments for `node readers/read_draft2.mjs`.

## Rules

1. Check the evidence set against the three present files, by decimal byte length and lowercase SHA-256. The runtime is withheld by design. A file that does not match gives a transfer report, not a record. Ask for a clean copy.
2. Copy `receiptId` from the claim. Set `evidenceSetDigest` to the SHA-256 of the exact bytes of the evidence set. The four checks start at `never_ran`, both computed identities and both booleans of `configurationBinding` at `null`, and `selectorInvoked` at `false`. Every stop below gives a record, and what was not reached stays as it is.
3. Compare the SHA-256 of the raw external configuration with the pin `1aa7dea3e0fdfca1f30415f1d5f57acea82c5b5d9c9980364e5371bb59b133c7`. If it differs, stop with `UNVERIFIABLE` and `CONFIG_PIN_MISMATCH`.
4. Compute the receipt ID as in draft 1. If `receipt_version` is not the string `0.1`, or the ID is not both the stored one and the claim's, `receipt_digest` is `failed`. Stop with `REFUTED` and `RECEIPT_MISMATCH`. Otherwise it is `passed`.
5. Remove only the top-level `config_digest` from the receipt's `runtime_config`. Everything that is left counts, extra and nested members included.
   - `embeddedEqualsPinned`: it equals the parsed pinned configuration.
   - `storedDigestEqualsRecomputed`: the stored `config_digest` is the SHA-256 of what is left, in the compact encoding of draft 1.

   Record both. If one of them is false, stop with `REFUTED` and `CONFIG_BINDING_MISMATCH`. If both are true, this draft ends: `NOT_DECIDED` and `DRAFT_SCOPE_ENDED`.

`NOT_DECIDED` says that the draft has no further rule. It does not say that anything was missing, and it is no verdict on the claim.

## The six inputs

All of them use B's external configuration and B's registry. Each has a claim that names its own receipt, and an evidence set that describes its own bytes. Only `runtime_config` of A's receipt changes, and the receipt ID with it.

| Case | What differs from A's receipt | Embedded equals pinned | Stored digest equals recomputed | Ends at | From |
| --- | --- | --- | --- | --- | --- |
| C | nothing | yes | yes | `NOT_DECIDED` | @pipavlo82 |
| D | threshold 0.5, with the digest that belongs to it | no | yes | `REFUTED` | @pipavlo82 |
| E | threshold 0.5, with the old digest | no | no | `REFUTED` | @ogasurfproject-jpg |
| F | only the digest: the one that belongs to 0.5 | yes | no | `REFUTED` | @fed8eb-arch |
| G | one more member, `"threshold_override": 0.5`, with the old digest | no | no | `REFUTED` | @ogasurfproject-jpg |
| H | `calibrator.version` 1.0.1, with the digest that belongs to it | no | yes | `REFUTED` | @ogasurfproject-jpg |

Each of them is there for a reader that does less than rule 5 asks:

| A reader that compares only | lets pass, beside C |
| --- | --- |
| the values with the pinned ones | F |
| the stored digest with the recomputed one | D, H |
| the stored digest with that of the pinned configuration | E, G |
| the threshold, and the stored digest with the recomputed one | H |
| the three named members, and a digest over those three | G |

## The order of the rules

`check.py` runs the receipt of F three times. It is 2,548 bytes long, which is also the length that B's descriptor names, so the length alone shows nothing.

| Evidence set | Claim | First stop |
| --- | --- | --- |
| B's, unchanged | original | rule 1, digest of the receipt: transfer report |
| F's | original | rule 4, `RECEIPT_MISMATCH` |
| F's | F's | rule 5, `CONFIG_BINDING_MISMATCH` |

## Records

Compact JSON, keys sorted, ASCII, no newline at the end. The schema label is `receiptos.n3.configuration-reading.draft2`. Compared with the C record that @pipavlo82 posted on 28 December (`2a9e954f...`), only `configurationBinding` and the label are new. Without them it is that record, byte for byte, and `check.py` tests it.

## Two details that a reader can get wrong

- **Numbers.** The encoding is Python's. `1.0` and `1e-07` come out differently in other languages, and `0.60` is not what gets hashed. The files here have no such number. Both readers refuse a number that is not in the one spelling both languages write, instead of guessing.
- **Member names.** A name that stands twice in one object is refused.

## Limits

These are synthetic inputs, all derived from one receipt. No selector ran, and nothing here says that a decision was right. The readers were written by one person's project from this text, one in Python and one in JavaScript, without common code. They are two readings, not two parties. The cases were discussed before they were written down, so nothing here was read blind.

## Credit and licence

KVRM fixture material: Robert Price, [MIT license](KVRM-MIT.txt). ReceiptOS and drafts 1 and 2 of the rules: @pipavlo82. Case F, and the check of all IDs from the pinned packet: @fed8eb-arch. This directory was put together by Toshikatsu Oga (@ogasurfproject-jpg) and is under CC0 like the rest of this repository.
