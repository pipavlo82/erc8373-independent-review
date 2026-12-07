# Reproduce the dd70b89 targeted follow-up

Work from the extracted evidence root. Python and Git verify source objects and the exact patch. The container runs with networking disabled, a read-only root and bind mounts, no capabilities and a nonroot user. Only a temporary mount is writable. The replay uses the existing pinned Linux image `sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64`.

1. Verify CRC, exact manifest coverage and safe member paths with `python -B verify_zip.py <zip>` before extracting.
2. Use the existing verified dependency directory or stage the Linux wheels in `DEPENDENCY_LOCK.json` with `python -B prepare_dependencies.py --download`. Wheel acquisition is outside the network-disabled verifier runs.
3. Run `python -B verify_sources.py` and `python -B evidence_tables.py`. The source check applies the exact upstream patch to scratch with LF conversion disabled, then compares resulting bytes. The tables are deterministic and can be written in a disposable copy when preserving the extracted archive.
4. Run the restricted replay with an empty output directory.

```powershell
python -B run_followup.py --deps deps --output clean-replay-logs --compare baseline historical extras crypto gate
```

Every lane emits raw child stdout, stderr and actual exit codes. The outer Docker commands use placeholders for host bind paths. The combined clean replay compares the complete per-lane output bytes against `logs/initial`. Scratch paths inside the container are deterministic.

The historical mutation definitions are copied from the previous independent review. The old publisher and both candidate lanes use the same mutated evidence bytes. One candidate lane keeps the authentic manifest and the other updates only targeted entries on disposable copies. Supplemental and source-fault results retain separate denominators. The pinned Git trees under `inputs/` are mounted read-only.
