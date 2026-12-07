#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import shutil
import sys
import zipfile
from pathlib import Path


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def main() -> int:
    zip_path = Path(sys.argv[1]).resolve()
    extract = Path(sys.argv[2]).resolve()
    if extract.exists():
        shutil.rmtree(extract)
    extract.mkdir(parents=True)
    with zipfile.ZipFile(zip_path) as z:
        bad = z.testzip()
        names = sorted(n for n in z.namelist() if not n.endswith("/"))
        z.extractall(extract)
    sums = extract / "SHA256SUMS"
    expected = {}
    for line in sums.read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        expected[name] = digest
    actual = sorted(p.relative_to(extract).as_posix() for p in extract.rglob("*") if p.is_file() and p.name != "SHA256SUMS")
    verified = {name: sha256(extract / name) == digest for name, digest in expected.items()}
    result = {
        "zip": str(zip_path),
        "crc_testzip": bad,
        "zip_payload_entries": len(names),
        "manifest_entries": len(expected),
        "exact_manifest_coverage": sorted(names) == sorted(list(expected) + ["SHA256SUMS"]),
        "extracted_payload_set_matches_manifest": actual == sorted(expected),
        "all_sha256_verified": all(verified.values()),
        "sha256_failures": [name for name, ok in verified.items() if not ok],
    }
    print(json.dumps(result, indent=2))
    return 0 if result["crc_testzip"] is None and result["exact_manifest_coverage"] and result["extracted_payload_set_matches_manifest"] and result["all_sha256_verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
