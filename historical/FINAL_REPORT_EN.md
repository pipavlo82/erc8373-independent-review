# ERC-8373 holder-cutoff independent review

Reviewed 2026-12-04. **ITERATE** at `e4507e22fad73d57d9ac2ec7e7dca99812a1e96d`. Production HOLD.

This is an AI-assisted independent normative and executable review by Pavlo with Codex. It is not a security certification, proof of source authenticity, or deployment approval. Jimmy supplied the holder-date direction; Federico supplied the independent holder vectors and implementation; Merlini integrated and discussed the changes. Their findings and assets remain attributed, with original bytes retained. This review does not activate leanSPHINCS admission.

## Pins and provenance

The GitHub API reported ethereum/ERCs#2304 OPEN, unmerged, head `e4507e22fad73d57d9ac2ec7e7dca99812a1e96d`, base `86e8345e4dd42b583fefe93f970da0b88764eb01`. Echo-Merlini/ERCs#1 is MERGED, head `97a22125ed67887f80a460e80bbdb9a0d76b81d8`, base `487d13f49012f0d5a6be75949c9c4b05088b5262`, merge commit equal to the reviewed head. Raw responses and comments are in provenance/. Exact source archive and extracted sources are retained. A shared-clone fetch failed with unresolved deltas; no original checkout was repaired or modified. HTTPS exact-commit retrieval replaced that acquisition method.

## Independently reproduced

| Check | Result | Boundary |
|---|---|---|
| Holder vectors | 13/13 | Supplied temporal inputs |
| Historical cutoff/rotation/revocation | 41/41, 7/7, 6/6 | Original vector bytes unchanged against pre-merge base |
| Historical output compatibility | 54/54 old output fields equal | New C/H/C_eff output fields are additive |
| Independent applicability oracle | 1500/1500 | H absent, earlier/equal/later C; own-anchor and artifact-anchor boundaries |
| Independent state/cutoff oracle | 1200/1200 | Rotation, revocation, multiple dates, cutoff boundaries; no companion |
| Independent admission negative controls | 13/13 | Recovery model evidence enums, not crypto verification |
| Existing recovery classes/precedence/transitions | 73/73 | Python model |
| Physical holder mutations | 6/6 KILLED, 0 SURVIVED, 0 CRASHED | Five requested operators plus display-only operator |
| Existing Solidity tests | 33/33 | Foundry with mock anchor/verifier substrates |
| New Solidity gap witness | 1/1 observed expected legacy ADMIT | Confirms missing H capability, not new-profile conformance |

The original recovery CLI run failed because Windows cp1251 cannot print U+2192. Both stdout/stderr remain. Re-running unchanged code with Python `-X utf8` passed 73/73. This execution failure is not a mutation kill. Forge dependency provenance is a locally available forge-std source snapshot; its bytes are packaged, but its original Git commit was unavailable. Forge 1.7.1 commit `4072e48705af9d93e3c0f6e29e93b5e9a40caed8` was used.

## Findings

### F1 — holder_cutoff member-type gap: CONFIRMED

Normative **Binding statement / Member formats** requires integer Unix seconds for holder_cutoff. Canonicalization rejects bool/null/fraction as unsupported shape, duplicate keys and out-of-I-JSON integers as not canonical. However member_format_check.check validates bound_at and activated_at, not holder_cutoff. A canonical, otherwise well-formed statement with `"holder_cutoff":"500"` passes both canonicalization and member checks. holder_date then ignores the string. `results/wire.json` contains exact raw bytes and outputs. This is an implementation gap, not evidence that an authenticated production path accepts the malformed statement.

The standalone holder_date uses isinstance(int) and accepts bool at small anchor times, but the complete canonicalization layer rejects bool. Do not present that helper-only behavior as an end-to-end bypass. Negative integers are admitted by the generic wire profile and may describe pre-epoch seconds; the specification supplies no non-negative restriction for timestamps (unlike rotation_index). H earlier than its own anchor is ignored. Safe integer range is explicitly bounded to ±(2^53−1). Negative-time alignment with Solidity's uint64 is not established.

Suggested narrow repair: add holder_cutoff to the strict integer member-validation loop, with canonical string and nested-object negative controls; keep raw historical statements and identities unchanged.

### F2 — interpretation of historical opaque members: CONFIRMED compatibility change

The previous temporal implementation ignores holder_cutoff. Current text exempts it from the opaque-extra-member rule and current code enforces it under the v1-labeled enforcement profile. For the same statement bytes, anchor100, H500, C1000, artifact600 without companion, the prior implementation ADMITs and current code REJECTs. Schema remains opaque and is not an opt-in flag. Content identity can remain identical while meaning changes. The synthetic example in results/compatibility.json demonstrates this; no claim is made that an actual prior signed statement with these exact bytes was located.

No complete normative v2 profile exists at the reviewed head. A v2 comparison is therefore a **proposed compatibility policy**, not an executed v2 implementation comparison. Isolating holder semantics under a new consumer profile can preserve historical v1 interpretation, but needs an explicit policy for interpreting existing statements containing formerly opaque members. Merely changing a statement schema label cannot resolve this while schema remains opaque. Historical 54 vectors do not cover that case and all still pass.

### F3 — stating C is not proof of earlier commitment: CONFIRMED normative overclaim

**The cutoff rule / A fixed cutoff** requires C fixed before evaluation and same C per configuration, then says reporting C lets a third party see it was not chosen after the artifact was seen. The latter conclusion does not follow. decide accepts C per invocation, has no persisted config identity, and can return ADMIT at C1000 and REJECT at C500 for the same artifact600, each with truthful reported C. That is a policy/configuration boundary, not a cryptographic forgery.

An externally pinned commitment to canonical configuration bytes (profile, C, identity/scope, version) can bind a configuration only if the verifier independently authenticates its pin and verifies that the pin preceded the required observation/decision boundary. A bare hash or self-reported timestamp does not. `results/controls.json` includes distinct reproducible config hashes, not a claimed live precommit proof. Recommend separating reproducibility from temporal commitment in the normative sentence and specifying what externally pinned evidence is required when prior fixation is claimed.

### F4 — authority and recovery integration: NOT_ESTABLISHED end to end

**Holder date condition (1)** requires an admitted statement in the identity's authenticated chain. cutoff_enforce is a temporal consumer and does not authenticate identity, predecessor, anchor proof, possession or continuity. Synthetic bad-authority metadata is ignored; this demonstrates a precondition boundary, not a production authorization bypass. Independent recovery-model controls do reject wrong identity, predecessor/orphan, competing successor, failed/unavailable anchor, possession, continuity, recovery authority, commitment and wrong recovery key/scope. Those model fields are supplied verified/refuted/unverifiable enums; no real cryptographic evidence was independently established in this campaign.

An attacker with only a compromised classical key cannot satisfy the normative predecessor-PQ/own-PQ requirements for ordinary rotation. Recovery substitutes predecessor continuity only, retains own possession and anchored designated authority, and terminal_owner cannot be lifted. Existing 73 recovery controls and our 13 controls support model behavior, not real compromised-key resistance. There is no combined authenticated admission→H-history integration proof here. Authentication and terminal history must be completed before passing records to the temporal helper.

### F5 — revoked dates and ordering: scoped behavior established; contract clarity needed

apply_revocations marks bindings; it does **not** remove them. H500 on a revoked predecessor remains applicable with a later in-force successor H800, preserving the tighter cutoff. Removing that predecessor from supplied history changes H to800. Thus pruning history is unsafe for the intended monotonic rule. Text says earliest applicable admitted statement in the chain; the PR discussion leaves revocation interpretation open. Make retention explicit, including recovery histories; never silently discard earlier admitted declarations.

H computation is permutation-invariant. Whole decide is not an unordered-record resolver: reversing a valid chain causes chain_malformed/anchor_not_forward. This is consistent with its documented linear-list input, not a proven storage-order-independent authenticated resolver. A caller must reconstruct the unique predecessor chain, reject orphans/competing branches, and preserve history. Sorting by date alone is insufficient authentication.

Strict statement-anchor < artifact-anchor prevents late statements affecting old artifacts; H < own anchor is ignored; equality H==own anchor applies only to later artifacts. The own-anchor rule allows H==t for a statement anchored earlier, correctly requiring PQ at t. Rotation/revocation never restore a predecessor's authority, and revocation ends authority at its anchor regardless of cutoff. These temporal properties are independently covered.

### F6 — Python/Solidity holder alignment: REFUTED in current scope

Solidity PQCutoffEnforcer stores immutable C and compares anchorTime<C. No holder_cutoff input/history exists. HolderGap.t.sol anchors a digest associated with H500 at100 and artifact600 with C1000; current Solidity returns ADMIT while Python's holder case returns REJECT. The mock substrate proves API behavior only; it does not authenticate the statement bytes or anchors. Existing 33 tests passing do not imply holder support. The report's verdict is ITERATE, not cross-language approval.

### F7 — route independence: limited, batch NOT_ESTABLISHED

Federico's route pair shows only that synthetic batch/direct labels are ignored given the same supplied anchor facts. No authenticated batch anchor contract/proof was defined or checked. Real direct Ethereum, OTS/Bitcoin and batch route equivalence is NOT_ESTABLISHED in this campaign. Do not promote route-label equality to authenticated proof equivalence.

## Mutation evidence

Physical source copies in mutants/: remove own-anchor bound (1 failing case), strict-before→inclusive (1), earliest→latest (1), ignore H (7), H replaces C (2), display H but pass C to admit (6). These reproduce the five reported behaviors and Merlini's additional sixth. Exact upstream mutant bytes were not provided; this is independent reconstruction of the operators, with exact local hashes. Failures are explicit BAD expected-verdict mismatches and exit1, not exceptions. No survivors in this six-operator campaign; this is not exhaustive mutation coverage.

## Acceptance and limits

ITERATE until member validation, profile/legacy interpretation, and the prior-C-fixation claim are resolved. Explicitly document admitted history retention and the temporal consumer's authenticated-input boundary. Scope any approval to Python temporal behavior until Solidity and authenticated route integration actually implement the new semantics. No upstream change, publication, push, merge, automatic comment or leanSPHINCS action occurred. Production HOLD.
