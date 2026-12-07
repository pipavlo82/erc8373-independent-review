# Replay the frozen evidence

Run commands from this directory. Python 3 for the host runner, Docker with a Linux amd64 engine and Node 22 for the second crypto implementation were used. The observed versions were Docker 28.5.1, container Python 3.12.16, Node v22.15.0, npm 10.9.2 and Git 2.54.0.windows.1. Use the local Docker image with ID `sha256:44cf1793efa7c7a476bb0f2cff81443f4a072c90c1cb127e2924933daa3e8c64` (`python:3.12-slim-bookworm` at capture). The replay disallows pulling or substituting an image.

Before running code, verify archive CRC and exact manifest coverage. The archive includes the full upstream evidence subset as original Git blobs and separate copies of four initially transformed bytes used only for negative controls.

```powershell
python -B archive_evidence.py verify ERC8547_REAL_WORLD_EVIDENCE_AUDIT_CE98C4E_FINAL.zip
```

From a fresh extraction, prepare dependencies with network access or seed `deps-wheels/` from the lock. PyPI wheel bytes are checked against `DEPENDENCY_LOCK.json`. npm uses pinned release and integrity entries. Dependency installation is the only network step for replaying the frozen evidence.

```powershell
python -B prepare_dependencies.py --download
npm ci --ignore-scripts --no-audit --no-fund
python -B verify_provenance.py
python -B replay_all.py
```

`replay_all.py` creates logs under a new directory. The publisher, independent Python verifier, historical RPC reconstruction and physical mutation campaign run with networking disabled, read-only bind mounts and filesystem, a nonroot user, dropped capabilities and a temporary scratch mount. The local Node process reads frozen files only. The interval fixture evaluates the pinned written requirement locally.

The replay compares fresh outputs for the pinned publisher, independent, public RPC, mutation, interval, and Node runs. These contain 107, 164, 48, 26, 16 and 24 scoped rows respectively. The only comparison exclusions are the random scratch-directory name in the publisher's trailing-OTS-byte traceback and the informational Node version. Original raw logs retain both. The publisher's transformed input and missing dependency controls rerun too. Publisher output locations and initial discrepancies are recorded under `logs/`. There is no live-query dependency in verification. To recapture the initial set of public observations into a separate working copy, run `python -B capture_public.py`. The raw live requests and their outcomes are already saved under `public/`. Pinax, Thirdweb, adjacent Bitcoin headers and GitHub metadata were supplementary requests, identified individually in the recorded request files.

To verify source provenance against Git separately, fetch `https://github.com/alextitonis/flyai-sdk` at `ce98c4e03fd70c9670ce5eefd3b5b66ea922926e`. List `evidence/2026-12-04` with `git ls-tree -r`, then use `git cat-file blob <sha>` for raw bytes. Compare all identities and run the publisher's SHA-256 manifest on those bytes. Copying text through a checkout or an editor may change line endings. The container runs unmodified `source/verify.py`.

Run `python -B replay_all.py --help` for options. The exact Docker arguments from the initial and final runs are in the JSON command logs. The assertion matrix is evaluated by `audit_assertions.py` against the independently listed expected identities and the executed results.
