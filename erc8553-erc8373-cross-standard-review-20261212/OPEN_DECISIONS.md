# Decisions that remain with the authors

## O1 · Earlier unresolved eligibility

See ERC-8553 lines 312–327 and ERC-8373 lines 202–213, 297, 332. A resolution failure excludes that announcement from use. It can still leave a consumer unable to prove the negative proposition that no earlier qualifying announcement exists.

The early_unknown fixture supplies a complete synthetic enumeration. Candidate p is at block 20 and its binding evidence is unavailable for the evaluation. Candidate q is at block 22 with independently supplied evidence under B. The fixture abstracts per-artifact proof availability. It does not demonstrate two such proof views on a deployed registry. No companion is attempted for p. The conservative branch withholds selection. The alternative ignores p and selects q. Under invalid_then_good, p is definitively invalid and both branches select q. In held_then_later the unresolved rotation persists, so neither candidate is eligible. A later signature cannot cure a held chain.

**Suggested wording for discussion.** Require an authenticated complete range and a conclusive disposition for every potentially earlier candidate before reporting an immutable origin. If any such disposition remains unavailable, report unannounced with a separate unresolved-priority reason. Alternatively define provisional selection, checkpoint scope and replacement rules explicitly. Both branches leave signing authority unchanged.

The pending_before_known stress fixture models a supplied record with an unestablished position. The conservative branch blocks selection without ordering that position. This is a disputed view, not an example of a normal finalized canonical prefix containing an earlier nonfinal block. An unfinalized checkpoint itself fails outright.

## O2 · Time and position

See ERC-8553 lines 312, 320–322 and 8373 lines 188–211, 291. State explicitly that ranking competing announcements uses log order while binding state uses the 8373 temporal rules. Declare how terminal events in later logs at the same timestamp affect the announcement. The tested interpretation follows inclusive terminal time.

## O3 · Authoritative read and encoding

See ERC-8553 lines 301–305, 318–326 and 8373 lines 97–109. Identify the binding profile, anchor contract and any upgrades, authenticated identity association, history start position, event encoding and evidence of an exhaustive query. A valid event log proof establishes membership only. Specify a carrier profile or a deterministic artifact identifier and field encoding. The lab uses one ASCII-only object profile, SHA-256 and explicit fixture scope. An anchor underlying the identity may be on another substrate. Define a defensible mapping of the start boundary onto the named chain or require coverage from an earlier established point.

## O4 · Non-adjacent compromised key material

See ERC-8373 lines 219, 247–251 and 269. The explicit inequality in step 7(i) is against the immediate predecessor. same_material refuses that match. In old_material_return, the preceding key is B, and C refers to the older A key. The tested predicates allow the reuse. The compromise annotation is external information, unseen by the modeled equality test. This illustrates the limit of that test alone. No claim is made that a conforming full recovery must accept known-compromised material. Clarify whether an application must maintain an authenticated exclusion set, and which party establishes material freshness.

## O5 · Signer policy

See ERC-8553 lines 234–244, 260–278, 402–414. State what proves freshness following a restore, who serializes competing reservations and what happens if a response is lost. The draft permits the same digest again under appropriate facts. Restricting retries to previously cached exact bytes is a stricter laboratory policy. If the digest changes, including through a signed fee change, the old one-time key must stay spent. The model's A₀ → B₁ → A₂ example concerns underlying material and a reused context. Its generation is an application label. A conforming account recovery increments its index. The example makes no claim that the account can legitimately reset it.
