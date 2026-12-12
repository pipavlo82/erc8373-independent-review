# ERC-8553 × ERC-8373 | Decision summary

**Pavlo Tvardovskyi · 12 December 2026 · Supporting research · Production HOLD**

**Publication stopped pending review.** The initial model let a prior activation lift a later incident. We reproduced the error with the original program, paired each lift with its own admitted successor, and verified the repair against two and three recovery cycles. The original 104 cases could not detect the defect. [Correction and exact counterexample](RECOVERY_REPAIR.md) · [Before and after](RECOVERY_ACCEPTANCE_RESULTS.json) · [Original model](history/parent104/model.py).

Alexandros Titonis added two rules to ERC-8553. The link to an ERC-8373 identity is optional. A consumer relying on it must resolve the identity at the announcement anchor, verify a companion under the governing binding, and avoid predecessor fallback. An unannounced chain conveys no permission to sign. The two frozen drafts support those rules together.

**One question changes the selected key.** Suppose a complete event read contains p then q. The verifier cannot establish the binding for p. A subsequent independently admissible binding authenticates q. Ignoring p for the current evaluation selects q. Requiring proof that p could never qualify with the same anchored facts withholds a determination. Because the first qualifying announcement persists, specify what a later proof of p does to an earlier decision selecting q. The local conservative policy withholds the selection. Both interpretations are executable. The inability to read history at all has a separate, explicit unannounced outcome.

**A negative result can conceal an impermissible check.** In unverified_callpath, a held rotation forbids a predecessor attempt. A changed program tried the old key and reached exactly the same decision. Only the verifier transcript distinguished the programs.

**An empty announcement search cannot recover a signing index.** The same unannounced value occurs with fresh, already spent and unavailable signer histories. A restored snapshot and an independent clone each allowed another allocation locally. One simulated shared ledger allowed one reservation out of eight. A real offline device has no implicit access to that ledger.

The repaired comparison covers 121 announcement scenarios and 25 signer scenarios. The initial 104 cases reproduced unchanged. The parent program failed 11 of the 42 additional cases. The repaired program matched all 42. In 28 cases with unresolved incidents it made zero companion calls. The 14 active cases each verified once. OpenSSL agreed on the 51 calls in the full repaired suite. Of 44 local source variants, 42 triggered semantic or path assertions and two crashed. Deployed conformance, consensus history, hardware rollback resistance and production signing remain unestablished. The earlier unresolved candidate and non-adjacent material questions remain open.

**Decision requested from the authors.** Specify the treatment of an unresolved earlier candidate, profile and byte encoding, how to select the authoritative event source, and how a consumer should handle later evidence at a fixed checkpoint. Preserve the strict no-fallback and independent signing rules.
