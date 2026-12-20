# ASIN-HHC case 810 · Independent offline replay

[Download the replay ZIP](ASIN-HHC-case-810-replay-20261220.zip) · [Read the full method and inputs](evidence/README.md) · [Inspect the Python code](evidence/replay.py) · [See the results](evidence/result.json)

**The public packets reproduce the result-hash mismatch at ledger entry 810 and the match at 811.** The recorded verdicts agree with these findings.

| Entry | Recorded verdict | Independent observation |
| --- | --- | --- |
| 810 | REJECT | The received result has a different digest. Omitting both `author` and `cycle_id` in addition to the usual exclusions reproduces the declared digest. Omitting either field alone still gives a mismatch. |
| 811 | ACCEPT | The received result reproduces the declared digest with the usual exclusions alone. |

The replay also checks all seven v1 entry hashes in the public range 807–813, all six internal links and the four ASNB/3 packets. The two cycles reference different sweep heads. The underlying snapshots were outside the public input set, so the full sweeps and their historical liveness remain unverified. Packet seals alone do not authenticate senders.

## Reproduce offline

Extract the ZIP or open the [evidence directory](evidence/). Run the following command there with Python 3.9 or later and compare its output with `result.json`.

    python -I -B replay.py

ZIP SHA-256

    d78f81fdf342daaccb38e6bffa3b1fefc2e6c51592bd9549abb0849cff653f5e

The [input manifest](evidence/inputs.json) pins the five response bodies captured at 2026-12-20T02:34:30Z. The ledger export timestamp changes between requests. Compare the entries array as described in the method.

## Scope and provenance

[ASIN-HHC](https://asin-hhc.org/case-810) published the ledger segment, packets, expected verdicts and reference verifier. This AI-assisted review used a separate Python implementation after reading the published format and expected results. The reference verifier was not executed.

This is the reciprocal check agreed in the [ERC-8004 discussion](https://ethereum-magicians.org/t/erc-8004-trustless-agents/25098/547) and [follow-up](https://ethereum-magicians.org/t/erc-8004-trustless-agents/25098/553). It makes no conformance claim for ERC-8004, ERC-8404 or the historical RVR package.
