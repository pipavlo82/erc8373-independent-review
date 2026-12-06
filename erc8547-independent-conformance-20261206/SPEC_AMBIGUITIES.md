# Specification Ambiguities and Open Normative Questions

These are not silently converted into implementation failures.

1. **Report canonicalization.** The draft defines a JSON report shape and recommends `responseHash = keccak256(report bytes)`, but does not select a canonical JSON serialization (key order, whitespace, Unicode escaping or number form). Two conforming validators can therefore commit different bytes for the same semantic report. Classification: `SPEC_AMBIGUITY`.
2. **SHOULD versus MUST for report discovery/commitment.** `responseURI` SHOULD point to the report and `responseHash` SHOULD commit to its bytes. The text does not make these fields mandatory for a consumer that wants six-output interoperability. Classification: `SPEC_AMBIGUITY`; the local oracle treats missing commitments as a profile divergence, not as a retroactive defect in the draft.
3. **Unchecked evidence encoding.** `completeness.evidence` is enumerated as `available`, `partial` or `unavailable`, while the prose also requires no source checked to be `unknown`. The wire representation for “unchecked” is not explicitly fixed. Classification: `SPEC_AMBIGUITY`.
4. **Source identity and coverage commitment.** `source` is described by examples, but no URI/chain/provider syntax or canonical source commitment is prescribed. Classification: `SPEC_AMBIGUITY`.
5. **Interval representation.** `from` and `to` may be block numbers or UTC times, but inclusivity, timezone normalization and mixed block/time rejection are not fully specified. Classification: `SPEC_AMBIGUITY`.
6. **`missing` member schema.** The draft requires actions found without entries to be listed, but does not define whether members are transaction hashes, canonical action objects or references. Classification: `SPEC_AMBIGUITY`.
7. **Registration-file freshness.** The draft correctly says a registration file can be rewritten and therefore cannot establish historical authority by itself, but it does not prescribe how a consumer authenticates the current file, resolves URI history or handles an unavailable file. Classification: `SPEC_AMBIGUITY` / `NOT_ESTABLISHED` for production.
8. **`previousKeys.until` boundary.** Earlier keys are recommended as `{publicKey, until}`, but the inclusive/exclusive boundary and authentication of the historical list are not specified. Classification: `SPEC_AMBIGUITY`.
9. **Owner-at-binding proof transport.** `postQuantum.binding` identifies an ERC-8373 binding whose classical key must be the owner at binding time, but the report does not prescribe the exact owner/transfer proof carried with the reference. Classification: `SPEC_AMBIGUITY`.
10. **Registry response projection.** ERC-8004's scalar `response` reflects validation steps, while the six report outputs are separate. The draft does not require a deterministic mapping between each output and scalar response beyond the stated distinction. Classification: `SPEC_AMBIGUITY`.
11. **Empty-day source status.** The semantic distinction is clear (signed empty log is not proof of inactivity), but the wire form for an independently checked empty source is not specified. Classification: `SPEC_AMBIGUITY`.

The `EMPTY_ROOT` formula itself is not ambiguous in the current text: the independent oracle interpreted `0x02` as one byte and matched the supplied vector using Ethereum Keccak-256, not NIST SHA3-256.

