# ERC-8547 Independent Normative Conformance Corpus

**Reviewed PR:** ethereum/ERCs #2319 at `f02f728049cc1ff2458564741e8c243630d6a1db`  
**Base / merge-base:** `82c4965764958e97a2d8bcd67e347d8c964bd4f3`  
**Discussion:** <https://ethereum-magicians.org/t/erc-8547-post-quantum-agent-attestations/30655>  
**Review state:** read-only, local, no upstream changes or external publication.

## Executive result

The independent normative corpus passes its scoped controls: **24/24 independently derived controls**, **4/4 supplied public hash/tree fields**, and the independent `EMPTY_ROOT` computation matches the new f02f728 vector. This is `PASS_SCOPED_CORPUS_AGREEMENT`, not a claim of full deployed conformance or security certification.

The research gate remains **ITERATE / Production HOLD** because registry payload enforcement, registration freshness, authenticated ownership epochs and global completeness are not established. Eleven specification ambiguities are recorded separately rather than counted as implementation failures.

## Source freeze

GitHub metadata reports PR #2319 open, 15 commits ahead and 0 behind its base. The exact three-dot file set is only:

- `ERCS/erc-8547.md`
- `assets/eip-8547/test-vectors.json`

The current PR head is `f02f728049cc1ff2458564741e8c243630d6a1db`. ERC-8373 and ERC-8004 are pinned to Ethereum/ERCs master `82c4965764958e97a2d8bcd67e347d8c964bd4f3`. Raw source hashes and captured topic metadata are in `SOURCE_PINS.json`.

Alex's acceptance post 78089 explicitly added: optional `postQuantum.binding`; registration-only keys establish current authority only; six report outputs with `responseURI`/`responseHash` recommendations; source-relative completeness fields; and optional empty days using `EMPTY_ROOT = keccak256(0x02)`. The independent corpus was generated from those normative passages and the pinned ERC text, not from implementation output fields.

## Independent derivation and replay

`independent_conformance.py` contains the isolated oracle. It imports no ERC-8547 implementation and uses the supplied vector file only after deriving its own expected outcomes.

- Derived obligation vectors: **24/24 PASS**.
- Existing public vector fields: **4/4 MATCH** (entriesRoot, messageLeaf, day-tree root, emptyRoot).
- Empty root: Ethereum Keccak-256 of one byte `0x02` is `f2ee15ea639b73fa3db9b34a245bdfa015c260c598b211bf05a1ecc4b3e3b4f2`; NIST SHA3-256 is deliberately different (`0a1e2736…`) and is not used.
- Existing public vectors were compared only after independent derivation.

The complete machine output is `independent-results.json`. Repeat and `python -O` are covered by `REPRODUCE.md`; no unavailable execution mode is counted as a pass.

## Key lifecycle and authority

The current draft makes a registration-file key (including `previousKeys`) sufficient for **current** authority only. Action-time and anchor-time authority remain `unknown` unless key history comes from an immutable source such as an authenticated ERC-8373 binding and anchor. NFT owner, `agentWallet` and PQ signing key are separate authorities. A transfer is not PQ revocation. Rotation and revocation remain ERC-8373 transitions, not inferred from a valid signature.

The independent controls cover registration-only, anchored binding, previous key, agentWallet-only, transfer and incomplete ownership history. They do not claim that production registration history or ownership epochs are authenticated.

## Six-output validator report

The draft requires six independently readable values: `true`, `false` or `unknown`. The corpus checks all six keys and allowed tokens, plus the distinction between a canonical report commitment and a scalar registry response. `responseURI` and `responseHash` are `SHOULD`, not `MUST`, and canonical JSON serialization is not fixed. This is recorded as `SPEC_AMBIGUITY`; the local stronger profile is not retroactively imposed on the draft.

No deployed combined request-binding conformance is claimed.

## Source-relative completeness

The corpus derives controls for `source`, `from`, `to`, `wallets`, `rules`, `exclusions`, `evidence` and `missing`. Available complete evidence can yield `true`; an in-scope missing action yields `false`; partial, unavailable or unchecked evidence yields `unknown`. “Complete” never means global completeness, and activity outside the declared source is outside the claim.

## Empty-day attestations

The f02f728 vector's `emptyRoot` matches the independent Ethereum Keccak calculation. A signed empty log produces integrity `true` but completeness `unknown` unless an independently checked declared source establishes absence. Partial/unavailable sources and missing attestations remain unknown. No empty-day case proves global inactivity.

## Classification summary

- `NORMATIVE_CONFORMANT`: 24/24 derived controls, 4/4 public hash/tree comparisons.
- `SPEC_AMBIGUITY`: report canonicalization, SHOULD-level report commitments, source identity, interval semantics, missing-member shape, registration freshness, previous-key boundaries, owner-proof transport, registry projection and empty-day wire details.
- `NOT_ESTABLISHED`: deployed registry enforcement, production ownership epochs, global completeness, full cross-language/ Solidity conformance and consensus/factual guarantees.
- `IMPLEMENTATION_DIVERGENCE`: none in the independently executed scoped corpus.
- `NOT_RUN`: live systems, blockchain transactions, private keys and unavailable production historical sources.

## Final verdict

**PASS_SCOPED_CORPUS_AGREEMENT / ITERATE / Production HOLD.** The corpus supports the narrow normative boundaries above. It does not authorize integration, deployment, publication of new upstream changes or a claim of full ERC-8547/8373/8004 conformance.

