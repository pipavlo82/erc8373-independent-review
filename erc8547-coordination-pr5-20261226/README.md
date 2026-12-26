# ERC-8547 · What happens when a coordination record is missing?

[Full report](REPORT.md) · [PR #5](https://github.com/alextitonis/ERCs/pull/5) · [Replay ZIP](ERC8547-PR5-08aba5cc-Independent-Review.zip?raw=true) · [ZIP SHA-256](ERC8547-PR5-08aba5cc-Independent-Review.zip.sha256) · [File checksums](SHA256SUMS)

**The Python fix at [08aba5cc](https://github.com/KBryan/ERCs/commit/08aba5cca8117ce1b8b3c8565f9a4ce40fe957fd) passed all 1,056 whole-record substitutions in this review.** In each trial, Python and JavaScript produced the same full result as deleting the affected record. A separate profile reader agreed.

Case AD illustrates why this matters. Two intents in one transaction request payments on identical terms. Remove the evidence for one intent and its status becomes `unknown`. The other intent stays `confirmed`, but its payment effect changes from `observed` to `ambiguous`. [Compare both omissions](results/absence-controls.json)

| Question | Result |
|---|---|
| Did the published suite still pass? | [70/70](results/cli.json) in Python and Node 24 and 26, including ML-DSA-65. |
| What explains 600 versus 800 baseline exceptions? | [50 of 66 positions](results/counts.json) threw for each non-object value. Our 16 non-object values caused 800. A separate [12 + 4 mix](results/composition.json) yielded 600. The author's precise mix is unknown. |
| Did the signatures verify? | [Both coordination signatures](results/signatures.json) and all 10 distinct signed messages across the JSON corpus, including those two, verified under one public test key. |
| Did the saved network findings hold? | [7/7 Base Sepolia outcomes](results/base-summary.json) reproduced. Six intent executions were confirmed. The remaining citation points to acceptance only. The payment effects remain unread. |

**Scope.** This is a functional review of the optional coordination profile and its public examples. The profile can confirm execution without establishing authorization or payment settlement. The public test key establishes no real-world signer identity.

**Provenance.** Pavlo Tvardovskyi (@pipavlo82), 26 December 2026. AI assistance was used to develop the checks, run the comparisons and prepare the report. Alexandros Titonis authored the [ERC-8547 draft](https://github.com/KBryan/ERCs/blob/08aba5cca8117ce1b8b3c8565f9a4ce40fe957fd/ERCS/erc-8547.md). Kwame Bryan authored the [coordination profile](https://github.com/KBryan/ERCs/tree/08aba5cca8117ce1b8b3c8565f9a4ce40fe957fd/assets/eip-8547/coordinations) and [ERC-8001](https://github.com/KBryan/ERCs/blob/08aba5cca8117ce1b8b3c8565f9a4ce40fe957fd/ERCS/erc-8001.md). Upstream source files retain their original notices and bytes. [Source pins](pins/pins.json) · [Asset inventory](pins/asset-index.json) · [CC0](https://github.com/pipavlo82/erc8373-independent-review/blob/8384709076f13f9677d462964dcb7ef461083a5c/LICENSE.md)

## Offline replay

The original run used CPython 3.12.10 on Windows x64, cryptography 51.0.1 with OpenSSL 4.1.1, Node 24.24.0 with OpenSSL 3.5.10 and Node 26.13.1 with OpenSSL 3.5.9. The [dependency pins](requirements.txt) include the Python packages used by all five checks. Use a recent Node.js with ML-DSA-65 JWK import and verification support.

1. Extract the ZIP to a short path. Compare the ZIP SHA-256 with the separately supplied digest. For a local integrity check run `sha256sum -c SHA256SUMS` if available.
2. Prepare a Python environment with [requirements.txt](requirements.txt). If dependencies are missing, installation is a separate step that may require a network connection. No installation takes place during replay.
3. From the extracted directory run the commands below. Point both environment variables at installed Node executables to compare every result file byte for byte.

```powershell
$env:NODE24 = 'C:\path\to\node24\node.exe'
$env:NODE26 = 'C:\path\to\node26\node.exe'
python -IB -X utf8 reproduce.py
```

```sh
NODE24=/path/to/node24 NODE26=/path/to/node26 python3 -IB -X utf8 reproduce.py
```

If only one recent Node is available, set one variable or leave both unset and put that executable on PATH. The offline runner checks the SHA-256 file list, runs the programs in order and compares fresh outputs to the reference files. A single-Node replay explicitly omits the other runtime's columns and logs. Runtime labels identify slots. Check the versions printed at launch.

The runner uses a fresh temporary directory and leaves the pinned materials and saved results untouched. It requires no wallet, access token, RPC connection or private key. The upstream scripts read unmodified public data. The public test seed inside the original core fixture is unused.

## Evidence map

| Location | What it contains |
|---|---|
| [Source status](pins/status.json) and [patch](pins/change.diff) | PR state, head and parent, tree identities, other PR relationship, reported counts and exact changed lines |
| [Pins](pins/pins.json), [asset index](pins/asset-index.json) and [ERC-8001 pin](pins/erc8001-pin.json) | Paths, SHA-256 and Git blob identifiers. File names are relative to the specified source tree |
| [Original profile](pins/head/assets/eip-8547/coordinations/README.md) | Optional profile and decision priority |
| [Replay harness](review/replay.py) and [JS adapter](review/node-grid.mjs) | Runs unmodified upstream checkers, then replaces one record at a time |
| [Replacement choices](review/replacements.json), [counts](results/counts.json), [complete matrix](results/matrix.json) | Each original slot, each variant and hashes of full response objects. The response dictionary holds the corresponding JSON |
| [Omissions](results/absence-controls.json) and [sensitivity study](results/composition.json) | Deletion controls and a separately labelled post hoc reconstruction of aggregate numbers |
| [Standalone profile reader](review/profile_reader.py) and [output](results/profile-reader.json) | Separate implementation for these fixtures, including the three payload encodings and transaction effects |
| [Signature checks](review/signatures.py) and [output](results/signatures.json) | Full-width signature inventory, rebuilt roots, message and key digests, five runtime results for each variation |
| [Public RPC snapshot](pins/base-sepolia-rpc.json), [chain replay](review/base_replay.py), [summary](results/base-summary.json) | Selected RPC fields, independent calldata decoding and cross-checks against both upstream readers |
| [Original tests](results/cli.json) | Ten CLI run summaries. Normalized LF transcripts are in the cli directory |

## Optional new observation

The offline command never runs [fetch_base.py](review/fetch_base.py). That separate tool makes only public read requests for the seven pinned citations and associated events. To record a later sample, choose a new destination outside this directory and run `python -IB review/fetch_base.py ../fresh-public-rpc.json`. Endpoint availability, timestamps and the finalized height can change. Keep the original snapshot unchanged. A later capture needs a separate comparison.

The fixed SHA-256 list detects file changes relative to its contents. The package carries no third-party certification. Its public source references allow separate provenance checks.
