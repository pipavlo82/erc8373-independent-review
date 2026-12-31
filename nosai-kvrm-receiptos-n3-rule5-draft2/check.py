#!/usr/bin/env python3
"""Check everything in this directory. Python 3.8 or later; Node.js 16 or later for the second reader. No network.

    python3 check.py
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import make_cases as M      # noqa: E402

FILES = ("claim.json", "config.json", "evidence.json", "receipt.json", "registry.json")
bad = []


def say(ok, what):
    print("%s  %s" % ("ok " if ok else "BAD", what))
    if not ok:
        bad.append(what)


def data(path):
    with open(path, "rb") as f:
        return f.read()


def run(reader, paths):
    p = subprocess.run(reader + paths, capture_output=True)
    return p.returncode, p.stdout


def main():
    node = shutil.which("node")
    if not node:
        raise SystemExit("Node.js is needed for the second reader")
    readers = {"Python": [sys.executable, "-I", os.path.join(HERE, "readers", "read_draft2.py")],
               "JavaScript": [node, os.path.join(HERE, "readers", "read_draft2.mjs")]}

    listed = {}
    with open(os.path.join(HERE, "SHA256SUMS"), encoding="ascii") as f:
        for line in f:
            h, name = line.split()
            listed[name] = h
    here = sorted(os.path.relpath(os.path.join(b, x), HERE).replace(os.sep, "/") for b, _, xs in os.walk(HERE) for x in xs if "__pycache__" not in b)
    say(sorted(listed) + ["SHA256SUMS"] == sorted(here, key=lambda x: (x == "SHA256SUMS", x))
        and all(hashlib.sha256(data(os.path.join(HERE, n))).hexdigest() == h for n, h in listed.items()), "every file is the one that SHA256SUMS lists")
    say(M.main([]) == 0, "C to H follow from the frozen A/B packet, byte for byte")

    case = {}
    for c in "CDEFGH":
        case[c] = [os.path.join(HERE, "inputs", c, n) for n in FILES]
        want = data(os.path.join(HERE, "expected", c + ".json"))
        for name, reader in readers.items():
            say(run(reader, case[c]) == (0, want), "%s: the %s reader gives the expected record" % (c, name))

    # The frozen inputs still stop where they stopped. Only the version and the two empty booleans are new.
    old = {"A": "f2f3a964fb921d3e9d1cc1baf9f0cb5e5f6227acfe16ed68a97a2a473326b4d0", "B": "ae989ec32ef84ae57fb303196e52079dadb2c8abf7aac96905476437cf59cc72"}
    for c, h in old.items():
        paths = [os.path.join(M.FROZEN, "claim.json")] + [os.path.join(M.FROZEN, "inputs", c, n) for n in FILES[1:]]
        for name, reader in readers.items():
            code, out = run(reader, paths)
            r = json.loads(out)
            none = r.pop("configurationBinding") == {"embeddedEqualsPinned": None, "storedDigestEqualsRecomputed": None}
            r["schema"] = "receiptos.n3.configuration-reading.draft1"
            say(code == 0 and none and hashlib.sha256(M.compact(r)).hexdigest() == h, "%s: the %s reader stops as in draft 1" % (c, name))
    r = json.loads(data(os.path.join(HERE, "expected", "C.json")))
    del r["configurationBinding"]
    r["schema"] = "receiptos.n3.configuration-reading.draft2-proposal"
    say(hashlib.sha256(M.compact(r)).hexdigest() == "2a9e954f9805f9e21bf2dbc82301c5efdf1260e9ac291a4193392a31ab118242",
        "C without the two booleans is the proposal that was saved before the readings were compared")

    # What a reader that does less than rule 5 asks lets pass, beside C. This is the second table of the README.
    pinned = json.loads(data(case["C"][1]))
    block = {c: json.loads(data(case[c][3]))["runtime_config"] for c in "CDEFGH"}
    rest = {c: {k: v for k, v in b.items() if k != "config_digest"} for c, b in block.items()}
    three = {c: {k: b[k] for k in pinned} for c, b in block.items()}
    own = {c: block[c]["config_digest"] == M.config_digest(block[c]) for c in block}
    partial = {
        "the values with the pinned ones": ("F", lambda c: rest[c] == pinned),
        "the stored digest with the recomputed one": ("DH", lambda c: own[c]),
        "the stored digest with that of the pinned configuration": ("EG", lambda c: block[c]["config_digest"] == M.config_digest(pinned)),
        "the threshold, and the stored digest with the recomputed one": ("H", lambda c: block[c]["threshold"] == pinned["threshold"] and own[c]),
        "the three named members, and a digest over those three": ("G", lambda c: three[c] == pinned and block[c]["config_digest"] == M.config_digest(three[c]))}
    for what, (passes, test) in partial.items():
        say("".join(c for c in "CDEFGH" if test(c)) == "".join(sorted("C" + passes)), "a reader that compares only %s lets pass: C, %s" % (what, ", ".join(passes)))

    # The order of the rules, on one receipt: F, 2,548 bytes, as long as the receipt that B's descriptor names.
    f, frozen_b = case["F"], os.path.join(M.FROZEN, "inputs", "B", "evidence.json")
    original = os.path.join(M.FROZEN, "claim.json")
    for name, reader in readers.items():
        code, out = run(reader, [original, f[1], frozen_b, f[3], f[4]])
        say(code == 3 and json.loads(out) == {"transfer": "damaged", "member": "receipt", "differs": ["digest"]},
            "F under B's descriptor: the %s reader stops at rule 1 and gives no verdict" % name)
        code, out = run(reader, [original] + f[1:])
        say(code == 0 and json.loads(out)["reasonCode"] == "RECEIPT_MISMATCH", "F under the original claim: the %s reader stops at rule 4" % name)
        code, out = run(reader, f)
        say(code == 0 and json.loads(out)["reasonCode"] == "CONFIG_BINDING_MISMATCH", "F under its own claim: the %s reader stops at rule 5" % name)

    # The length counts too. C with one figure changed: the receipt and its digest stay, and only the byteLength of the receipt says 2549.
    told, one_more = data(case["C"][2]), None
    if told.count(b'"byteLength":"2548"') == 1:
        one_more = told.replace(b'"byteLength":"2548"', b'"byteLength":"2549"')
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "evidence.json")
        with open(path, "wb") as out:
            out.write(one_more or b"")
        for name, reader in readers.items():
            code, got = run(reader, case["C"][:2] + [path] + case["C"][3:])
            say(one_more is not None and code == 3 and json.loads(got) == {"transfer": "damaged", "member": "receipt", "differs": ["byteLength"]},
                "C with a receipt length one too high: the %s reader stops at rule 1 and gives no verdict" % name)
    print("%s" % ("all of it holds" if not bad else "%d of these do not hold" % len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
