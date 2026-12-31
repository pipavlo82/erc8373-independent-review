#!/usr/bin/env python3
"""Derive the inputs of C to H from the frozen A/B packet beside this directory, and check the files that are here.

    python3 make_cases.py            compare inputs/ with what the steps below give
    python3 make_cases.py --write    write inputs/

Python 3.8 or later, standard library, no network. Every step starts from the frozen bytes, whose hashes are checked first.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FROZEN = os.path.join(HERE, "..", "nosai-kvrm-receiptos-n3-review-20261227", "packet")
IN_ID = ("receipt_version", "decision", "state_snapshot", "registry", "runtime_config", "candidates", "gate_trace", "verdict",
         "execution")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def compact(o):
    return json.dumps(o, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(",", ":")).encode("ascii")


def indented(o):
    """The form in which the frozen packet holds its receipts."""
    return (json.dumps(o, sort_keys=True, ensure_ascii=True, allow_nan=False, indent=2) + "\n").encode("ascii")


def frozen():
    files = {}
    with open(os.path.join(FROZEN, "SHA256SUMS"), encoding="ascii") as f:
        for line in f:
            h, name = line.split()
            with open(os.path.join(FROZEN, name), "rb") as g:
                files[name] = g.read()
            if sha(files[name]) != h:
                raise SystemExit("the frozen packet has changed: " + name)
    return files


def config_digest(block):
    """Rule 5: everything in the block except the top-level config_digest."""
    return sha(compact({k: v for k, v in block.items() if k != "config_digest"}))


def cases():
    p = frozen()
    a = json.loads(p["inputs/A/receipt.json"])
    if indented(a) != p["inputs/A/receipt.json"]:
        raise SystemExit("the frozen receipt is not in the form that this program writes")

    def changed(refresh=False, **members):
        r = json.loads(p["inputs/A/receipt.json"])
        r["runtime_config"].update(members)
        if refresh:
            r["runtime_config"]["config_digest"] = config_digest(r["runtime_config"])
        r["receipt_id"] = "kvrx-" + sha(compact({k: r[k] for k in IN_ID if r.get(k) is not None}))
        return indented(r)

    of_half = config_digest(dict(a["runtime_config"], threshold=0.5))
    receipts = {
        "C": p["inputs/A/receipt.json"],
        "D": changed(refresh=True, threshold=0.5),
        "E": changed(threshold=0.5),
        "F": changed(config_digest=of_half),
        "G": changed(threshold_override=0.5),
        "H": changed(refresh=True, calibrator=dict(a["runtime_config"]["calibrator"], version="1.0.1")),
    }
    out = {}
    for name, receipt in receipts.items():
        claim = dict(json.loads(p["claim.json"]), receiptId=json.loads(receipt)["receipt_id"])
        evidence = json.loads(p["inputs/B/evidence.json"])
        for m in evidence["members"]:
            if m["id"] == "receipt":
                m.update(digest=sha(receipt), byteLength=str(len(receipt)))
        out[name] = {"claim.json": compact(claim), "config.json": p["inputs/B/config.json"], "evidence.json": compact(evidence),
                     "receipt.json": receipt, "registry.json": p["inputs/B/registry.json"]}
    if out["C"]["claim.json"] != p["claim.json"]:
        raise SystemExit("the claim of C is not the frozen claim")
    return out


def main(argv):
    bad = 0
    for name, files in cases().items():
        d = os.path.join(HERE, "inputs", name)
        if argv == ["--write"]:
            os.makedirs(d, exist_ok=True)
        for fn, data in files.items():
            path = os.path.join(d, fn)
            if argv == ["--write"]:
                with open(path, "wb") as f:
                    f.write(data)
            with open(path, "rb") as f:
                same = f.read() == data
            bad += not same
            if not same:
                print("differs: inputs/%s/%s" % (name, fn))
    print("inputs of C to H follow from the frozen packet: %s" % ("yes" if not bad else "NO"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
