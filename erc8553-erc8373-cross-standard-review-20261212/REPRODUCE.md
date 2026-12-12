# Offline replay

Use a new extraction directory with short paths. Keep any new files and logs outside the tree. Python 3.12 with SQLite and Node.js 20.19.5 or 22.15.0 suffice. The JavaScript dependency closure, module descriptors and MIT notices are included. No npm install, pip, private checkout, wallet, key, chain endpoint or environment configuration is required. Inspect the code and verify the ZIP digest against a separate trusted record first.

Run these commands in the directory containing this document. On Windows replace python3 with python.

    python3 -B derive.py
    python3 -B run.py

The first command compares the manual derivation against the frozen corrected table. The second enforces exact SHA256SUMS inventory, including the initial derivation files, and replays the baseline, alternative selection policy, actual SQLite allocation controls and all changed programs. The outer candidate inventories the ZIP and BASE_AT_PREPARATION.json as well. The ZIP independently inventories its own payloads. Do not unpack it into the same directory.

Expected observations include the initial 102/103, the historical 104/104, and the repaired total of 146/146. Look for 51 calls, 42 SEMANTIC_KILL, 2 CRASH and REPLAY_MATCH. The unchanged historical program has 11 disagreements on the 42 additional cases. The repaired program has 28 revoked queries with no calls and 14 active queries with one call each. The two crashes are recorded separately. Run python3 -B boundary.py for an additional check on the recorded path data.

## Audit procedure

1. Match source Git blob IDs and SHA-256 in SOURCE_PINS.json. The public assets in sources/ are reference texts. They are never executed.
2. CASES.json supplies unsigned synthetic facts and the identifiers of detached signatures in COMPANIONS.json. The manual assignments in derive.py read case IDs, positions and key identifiers. They do not call model.py. The initial snapshot, correction and local freeze limitations are documented in history/ and AUTHORSHIP_AND_PROVENANCE.md.
3. For each run, run.py places model.py, execute.py, the two input files, verify.mjs and the required Noble modules in a disposable directory. The worker has no table of expected verdicts. Python invokes Node through a local pipe. Each completed cryptographic operation produces exactly one numbered row with the attempted key, public-key fingerprint, digest, signature hash and result. The procedure consumes only synthetic public data. It never signs.
4. The parent verifies the imported file digest, compares exact ID sets and recursively type-sensitive observations including the ordered list of calls. It verifies the full traces against frozen bytes. Null state marks an excluded or unresolved candidate. It cannot be interpreted as a revocation. The second run sets --skip for unresolved precedence. Only early_unknown and pending_before_known change selection. A supplied pending position is never directly ordered.
5. The abstract signer exercises state transitions, including loss and retry. A separate disposable SQLite run checks the allocation predicates with eight threads, stale copies and one opaque cached response. The one-winner observation is independent of the abstract race label.
6. changes.py lists individual source replacements. The runner requires exactly one matching source site, writes a distinct program to disk, runs python -B execute.py and compares every result with the independent expectations. It reconstructs every unified diff. A failed subprocess is a crash. A completed subprocess can exit zero and still produce a semantic detection by the parent. Each designated case and changed assertion is in PHYSICAL_MUTATION_REPORT.json. Minimal witnesses reference the corresponding single CASES.json row and the shared public signature table. In the crash records, executed_rows counts completed rows before termination.
7. To verify archival integrity without replay, compare SHA-256 for every line of SHA256SUMS and require the exact set of files minus that outer file. To run the offline checks, use the two commands above. The internal --record option is for building fresh research records only and must not be used for verification.

The run also executes the frozen parent model on all 146 inputs, verifies the original 104-row transcript digest and rebuilds the four-row counterexample and recovery table. The global_lift_regression program must match every parent execution row and fail all eleven designated comparisons in the same way. The 104-row prefix digests are in history/parent104/DERIVATION_LOCK.json. Inspect history/parent104/repair.diff and diffs/global_lift_regression.diff for the two directions.

An optional secondary check uses python3 -B verify_secondary.py with an existing pyca/cryptography 51.0.1 installation supporting ML-DSA. Compare counts and records_sha256 in SECONDARY_CRYPTO_CHECK.json. Backend version strings depend on the installation. This dependency is outside the self-contained replay. Historical private auxiliary tools were not rerun on the 42 new cases. No live data or software was required to validate the two recorded draft identities.
