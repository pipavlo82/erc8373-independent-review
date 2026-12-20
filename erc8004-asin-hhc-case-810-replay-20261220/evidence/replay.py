"""Offline ASIN-HHC case 810. Requires Python 3.9+, only the standard library."""
import hashlib
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parent
TIP = "7079612e5c248d4347be4457b182f4aa536225a81f3b34e0096145c1c1e7ffd0"
ENTRIES = "a2868c5cdf5a1c5e19a28aa255bdfc55176bf7762062354798f0a54a7c10289f"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(obj, ascii_only=True):
    return json.dumps(obj, ensure_ascii=ascii_only, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf8")


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def parse(text):
    return json.loads(text, object_pairs_hook=unique)


def packet(blob, role, number, previous):
    header, payload, footer = blob.decode("utf8").splitlines()
    match = re.fullmatch(
        r"⟦ASNB/3⟧ glyph=(▲|●) hz=([0-9]+) seq=([0-9]+) prev=([0-9a-f]{16}) seal=([0-9a-f]{16})",
        header)
    require(match and footer == "⟦/ASNB⟧", "packet framing")
    glyph, hz, seq, prev, seal = match.groups()
    require(glyph == {"builder": "▲", "verifier": "●"}[role], "role glyph")
    require(seq == str(number) and prev == previous, "per-role sequence")
    require(hz == str(432 + int(sha(payload.encode())[:2], 16) % 144), "hz")
    require(sha("".join((glyph, hz, seq, prev, payload)).encode())[:16] == seal,
            "packet seal")
    body = parse(payload)
    require(body["author"] == role, "role")
    return body, seal


def result(body, omit=()):
    ignore = {"proposals", "result_sha256", *omit}
    return sha(encode({k: v for k, v in body.items() if k not in ignore}, False))


def replay(root=ROOT):
    manifest = parse((root / "inputs.json").read_bytes())
    names = ["ledger-807-813.json"] + [
        f"{role}-{i:06d}.packet"
        for i in (1, 2) for role in ("builder", "verifier")]
    blobs = {}
    for name in names:
        raw = (root / name).read_bytes()
        pin = manifest["inputs"][name]
        require(len(raw) == pin["bytes"] and sha(raw) == pin["sha256"], name)
        blobs[name] = raw

    rows = parse(blobs[names[0]])["entries"]
    require([x["seq"] for x in rows] == list(range(807, 814)), "range")
    require(sha(encode(rows)) == manifest["entries_sha256"] == ENTRIES, "entries")
    require(rows[-1]["hash"] == TIP, "published tip at 813")
    ledger = {}
    for row in rows:
        n = row["seq"]
        require(row["canon"] == "v1" and type(row["payload"]) is str, "v1 format")
        core = {k: row[k] for k in ("actor", "ts", "kind", "payload", "prev_hash")}
        require(sha(encode(core)) == row["hash"], f"v1 hash at {n}")
        if n > 807:
            require(ledger[n - 1]["hash"] == row["prev_hash"], f"link at {n}")
        ledger[n] = row

    previous = dict.fromkeys(("builder", "verifier"), "0" * 16)
    cycles = {}
    for i in (1, 2):
        n = 809 + i
        bodies = {}
        for role in previous:
            body, seal = packet(blobs[f"{role}-{i:06d}.packet"], role, i, previous[role])
            previous[role] = seal
            bodies[role] = body
        b, v = bodies["builder"], bodies["verifier"]
        rec = parse(ledger[n]["payload"])
        require(ledger[n]["kind"] == "neuralese_cycle", "entry kind")
        require(b["cycle_id"] == v["cycle_id"] == rec["cycle_id"] ==
                f"cycle-{i:04d}-ledger-sweep", "cycle")
        require(b["task_kind"] == rec["task_kind"] == "ledger_sweep", "task")
        require(previous["builder"] == rec["packet_seal"] == v["packet_seal"]
                and previous["verifier"] == rec["verdict_seal"], "seals vs ledger")
        require(b["sweep"]["head_seq"] == rec["sweep_head_seq"] == n - 1
                and b["sweep"]["head_hash"] == ledger[n - 1]["hash"], "sweep head")
        declared = b["result_sha256"]
        require(declared == v["result_sha256"] == rec["result_sha256"], "declared digest")
        actual = result(b)
        ok = actual == declared
        projected = result(b, ("author", "cycle_id"))
        expected = "ACCEPT" if ok else "REJECT"
        flags = v["checks"]
        require(flags["result_hash_match"] is ok, "hash flag")
        require(flags["replay_match"] is all(x is True for k, x in flags.items()
                                             if k != "replay_match"), "flag consistency")
        require(flags["replay_match"] is ok and rec["verdict"] == v["verdict"] ==
                expected, "published verdict consistency")
        require(ok == (n == 811), "case expectation")
        if n == 810:
            require(projected == declared, "pre-enrichment representation")
            require(all(result(b, (k,)) != declared for k in ("author", "cycle_id")),
                    "single omission controls")
        cycles[str(n)] = dict(cycle_id=b["cycle_id"], declared=declared, recomputed=actual,
                              without_author_and_cycle_id=projected, result_hash_match=ok,
                              verdict_consistent_with_result_hash=expected,
                              entry_hash=ledger[n]["hash"])
    return dict(range=[807, 813], entries_sha256=ENTRIES, head_at_813=TIP,
                hashes_verified=7, internal_links_verified=6, packet_seals_verified=4,
                cycles=cycles, scope="Public segment and packets only. No original snapshots, full sweep, independent anchor or sender authentication.")


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
