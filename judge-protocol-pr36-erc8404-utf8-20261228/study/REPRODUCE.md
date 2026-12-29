# Reproduce the ERC-8404 input comparison

Run from this directory with Python 3.12. Use a fresh disposable checkout for the patch. Keep the package outside that checkout.

## Check the saved results

```sh
python3 -B verify.py
```

This verifies the package checksums, the request bytes and the recorded comparison. The local TAP hashes in `results.json` identify the original logs. The logs contain machine-specific paths and timings and remain local.

## Replay one request with Python

```sh
pkg="$PWD"
git -c core.autocrlf=false clone https://github.com/vijaygopalbalasa/judge-protocol.git judge
git -C judge checkout --detach 004494a32f6e7f5aae93caafd0fff37c95ecef21
python3 -B verify.py --judge "$pkg/judge"
```

The script runs the pinned adapter twice with the same [request](generated-3.json) on stdin. It compares the complete outputs with the recorded cp1251 and UTF-8 results. The input is one synthetic job (`700003`) captured from the upstream generator seeded with `8404`. It contains no trailing newline. Every byte of this single request decodes under strict cp1251. The full 400-request batch contains an additional byte that causes a strict decoding error, so use `cp1251:surrogateescape` below to reproduce the Windows comparison.

## Run the Node comparison before and after the patch

In the same shell, use Node 22 with `python3` on PATH. The tested Ubuntu environment used Node 22.24.0 and Python 3.12.3.

```sh
cd "$pkg/judge/judge-service"
npm ci --ignore-scripts --no-audit --no-fund
PYTHONIOENCODING=cp1251:surrogateescape node --test --test-timeout=60000 test/rvr-crosscheck.test.js
```

Expect a nonzero exit with `generated 3` as the first difference, three passes and one failure. Then run the UTF-8 control and apply the patch.

```sh
PYTHONIOENCODING=utf-8 node --test --test-timeout=60000 test/rvr-crosscheck.test.js
cd ..
git apply --check "$pkg/child-utf8.patch"
git apply "$pkg/child-utf8.patch"
cd judge-service
PYTHONIOENCODING=cp1251:surrogateescape node --test --test-timeout=60000 test/rvr-crosscheck.test.js
PYTHONIOENCODING=utf-8 node --test --test-timeout=60000 test/rvr-crosscheck.test.js
```

Each of these three runs should pass 4/4 with zero skipped. The patch changes one line in `judge-service/test/rvr-crosscheck.test.js`. The original and patched file SHA-256 values are in [results.json](results.json).

The package includes Vijay Gopal's [MIT license](UPSTREAM-LICENSE.txt) and [notice](UPSTREAM-NOTICE.txt) for upstream material. Original review work by Pavlo Tvardovskyi with AI assistance uses CC0 1.0.
