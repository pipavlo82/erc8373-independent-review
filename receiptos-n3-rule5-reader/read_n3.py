"""ReceiptOS N3 Rule 5 draft 2. Five local paths in, one compact record out.

A standalone adaptation of the post-disclosure observer used for the December
2026 review. This reader stops at rule 5. It never runs a selector.
"""
import hashlib
import json
from pathlib import Path
import sys

PIN = "1aa7dea3e0fdfca1f30415f1d5f57acea82c5b5d9c9980364e5371bb59b133c7"
PATHS = ("claim", "config", "evidence", "receipt", "registry")
FIELDS = (
    "receipt_version", "decision", "state_snapshot", "registry", "runtime_config",
    "candidates", "gate_trace", "verdict", "execution",
)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def compact(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("ascii")


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON member")
        obj[key] = value
    return obj


def number(text):
    # Only ordinary, unambiguous decimal spellings within this fixture profile.
    if "e" in text.lower() or text in {"Infinity", "-Infinity", "NaN"}:
        raise ValueError("unsupported number")
    val = float(text) if "." in text else int(text)
    if isinstance(val, float) and val.is_integer():
        raise ValueError("ambiguous integral float")
    if abs(val) > 2**53 - 1 or compact(val) != text.encode("ascii"):
        raise ValueError("unsupported number spelling")
    return val


def parse(raw):
    data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                      parse_int=number, parse_float=number, parse_constant=number)
    if not isinstance(data, dict):
        raise ValueError("expected a JSON object")
    return data


def check_transfer(packet):
    members = parse(packet["evidence"])["members"]
    by_id = {m["id"]: m for m in members}
    if len(members) != 4 or set(by_id) != {"config", "receipt", "registry", "runtime"}:
        raise ValueError("unexpected evidence member list")
    if (by_id["runtime"]["status"] != "UNAVAILABLE" or
            by_id["runtime"]["reasonCode"] != "WITHHELD_BY_DESIGN"):
        raise ValueError("runtime outside the draft 2 fixture profile")
    for name in ("config", "receipt", "registry"):
        meta, data = by_id[name], packet[name]
        if meta["status"] != "PRESENT":
            raise ValueError("expected a present evidence member")
        wrong = []
        if meta["byteLength"] != str(len(data)):
            wrong.append("byteLength")
        if meta["digest"] != digest(data):
            wrong.append("digest")
        if wrong:
            return {"transfer": "damaged", "member": name, "differs": wrong}
    return None


def read(packet):
    problem = check_transfer(packet)
    if problem:
        return 3, problem

    claimed = parse(packet["claim"])["receiptId"]
    if not isinstance(claimed, str):
        raise ValueError("expected a receipt ID string")
    flags = {"embeddedEqualsPinned": None, "storedDigestEqualsRecomputed": None}
    checks = {name: "never_ran" for name in
              ("receipt_digest", "registry_binding", "gate_trace", "selector_scores")}
    record = {
        "schema": "receiptos.n3.configuration-reading.draft2",
        "receiptId": claimed,
        "computedReceiptId": None,
        "evidenceSetDigest": digest(packet["evidence"]),
        "checks": checks,
        "configurationBinding": flags,
        "computedRegistryDigest": None,
        "selectorInvoked": False,
    }

    def stop(outcome, reason):
        return 0, dict(record, outcome=outcome, reasonCode=reason)

    if digest(packet["config"]) != PIN:
        return stop("UNVERIFIABLE", "CONFIG_PIN_MISMATCH")

    receipt = parse(packet["receipt"])
    selected = {k: receipt[k] for k in FIELDS if receipt.get(k) is not None}
    computed = "kvrx-" + digest(compact(selected))
    record["computedReceiptId"] = computed
    if receipt.get("receipt_version") != "0.1" or not (
            computed == claimed == receipt.get("receipt_id")):
        checks["receipt_digest"] = "failed"
        return stop("REFUTED", "RECEIPT_MISMATCH")
    checks["receipt_digest"] = "passed"

    embedded = receipt["runtime_config"]
    if not isinstance(embedded, dict):
        raise ValueError("expected an embedded configuration object")
    raw = compact({k: v for k, v in embedded.items() if k != "config_digest"})
    flags["embeddedEqualsPinned"] = raw == compact(parse(packet["config"]))
    flags["storedDigestEqualsRecomputed"] = embedded.get("config_digest") == digest(raw)
    if all(flags.values()):
        return stop("NOT_DECIDED", "DRAFT_SCOPE_ENDED")
    return stop("REFUTED", "CONFIG_BINDING_MISMATCH")


def main(argv):
    if len(argv) != len(PATHS):
        print("usage: read_n3.py CLAIM CONFIG EVIDENCE RECEIPT REGISTRY", file=sys.stderr)
        return 2
    try:
        code, answer = read({k: Path(p).read_bytes() for k, p in zip(PATHS, argv)})
        sys.stdout.buffer.write(compact(answer))
        return code
    except (ValueError, KeyError, TypeError, OSError, RecursionError, OverflowError) as err:
        print("outside supported input profile:", type(err).__name__, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
