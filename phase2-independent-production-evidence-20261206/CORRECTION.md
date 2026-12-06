# Correction to the Phase 1 PR comparison

The Phase 1 report compared an older ERC-8547 snapshot with a tree containing
ERC-8373 changes and attributed holder-cutoff changes to ERC-8547 PR #2319.
That attribution was incorrect.

At the current GitHub PR metadata, the exact three-dot comparison is:

- base: `82c4965764958e97a2d8bcd67e347d8c964bd4f3`;
- head: `f523e67b110417663d0f9cd3de337349e88791a2`;
- merge base: `82c4965764958e97a2d8bcd67e347d8c964bd4f3`;
- paths: `ERCS/erc-8547.md` and `assets/eip-8547/test-vectors.json` only.

The Phase 2 baseline was captured earlier at base `73ba690b...` and head
`33362d9d...`.  The live base subsequently advanced to the merged ERC-8373
commit.  The two added ERC-8547 paths are byte-identical at both heads (the
spec SHA-256 is `21f0c5cf...` and the vector SHA-256 is `9604b024...`), so the
cryptographic replay applies to the live head.  The live metadata and compare
responses are preserved in `raw/`.

The two-dot comparison from the old reviewed head `8227a8435a2a75b95fbb3184de063c470aedb20d`
to the current head includes unrelated ERC-8373 files.  That explains the old
holder-cutoff discrepancy.  The historical report and archive are frozen; this
file corrects the attribution without rewriting them.
