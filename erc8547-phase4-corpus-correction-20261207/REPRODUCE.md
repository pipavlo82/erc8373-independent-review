# Reproduction

## Verify this publication

Use a clone with byte-preserving text checkout, or download the exact commit archive. From this directory run:

```sh
python -B verify_publication.py
```

The verifier checks complete path coverage and SHA-256 for the publication directory, the two standalone audit directories, and both evidence ZIPs. It also checks ZIP CRCs and exact equality of the separately readable assertion matrix and mutation reconciliation with their recorded copies. The `_LOCAL` filenames are the original frozen names.

## Replay the independent correction

Extract the [v2 evidence ZIP](ERC8547_PHASE4_CORPUS_CORRECTION_V2_LOCAL.zip) into an empty directory and run its commands. Python 3.12 and PyCryptodome 3.23.0 were used for the completed campaign. The historical leaf replay additionally uses `eth-hash`.

```sh
python -B derive_vectors.py expected-replay.json
python -B run_campaign.py replay
```

The derived vector file must match the frozen `VECTORS.json` by SHA-256. Compare the run summary, mutation ledger and assertion matrix with the saved files under `complete-run/`. The expected totals are 74 vectors, 250 field assertions, 54 physical kills, one survivor, and zero crashes.

The [original corpus audit](corpus-audit-followup-0c054d7/CORPUS_AUDIT_EN.md#replay) gives the command against the published original Git blobs. The [pre-publication audit](phase4-final-prepublication-audit/FINAL_PREPUBLICATION_AUDIT_EN.md#exact-command-and-artifacts) includes replay commands for the comparison probes and the source/diff/stdout reconciliation, without rerunning the full mutation campaign.

## Replay the separate comparative lane

Extract the [comparative ZIP](ERC8547_PHASE4_MERLINI_COMPARATIVE_REPLAY_LOCAL.zip) into an empty directory. Its `CORRECTED_REPORT_EN.md` records the exact Docker image ID and pinned Linux wheel. With that wheel and image available, execute:

```sh
python -B run_offline.py /path/to/verified-linux-wheel inputs/prior-independent-audit.json replay-logs
```

The container disables networking and mounts its inputs read-only. The original harness stdout must match Merlini's recorded replay. The corrected oracle must match the 17 comparative IDs and 24 pinned fields. Independently derived expectations remain in their own fixture file and are scored separately.
