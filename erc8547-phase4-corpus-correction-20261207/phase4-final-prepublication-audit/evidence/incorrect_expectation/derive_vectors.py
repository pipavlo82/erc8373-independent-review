"""Build expected values from the pinned draft, without importing the subject."""

from copy import deepcopy
import json
from pathlib import Path

from keccak_reference import keccak256 as ref_k


def hexk(data):
    return ref_k(data).hex()


def p(block, tx=0, log=0):
    return [block, tx, log]


def q(block, time, tx=0, log=0):
    return {"pos": p(block, tx, log), "time": time}


def fields(action, anchor, current, attribution="true", integrity="true", complete="unknown"):
    return dict(actionTimeAuthority=action, anchorTimeAuthority=anchor, currentAuthority=current,
                historicalAttribution=attribution, integrity=integrity, completeness=complete)


def build():
    rows = []

    def case(identifier, obligation, category, input_, expected):
        rows.append(dict(id=identifier, obligation=obligation, category=category,
                         input=deepcopy(input_), expected=expected))

    a, b, c = "Alice", "Bob", "Carol"
    key = "pq-key-A"
    base = dict(registration_pos=p(1), initial_owner=a, history_read="complete", transfers=[],
                bindings={"a1": dict(owner=a, key=key, pos=p(2), activation=100, profile="pq_key_binding.v2")},
                binding_ref="a1", action=q(4, 100), anchor=q(5, 101),
                expected_owner=a, claimed_epoch=0, signing_key=key, registry_uri="https://example.invalid/current",
                registration=dict(uri="https://example.invalid/current", key=key),
                signature_valid=True, root_valid=True)

    def authority(id_, obligation, action_result, anchor_result, current="true", attribution="true",
                  integrity="true", **changes):
        case(id_, obligation, "authority", base | changes, fields(action_result, anchor_result, current, attribution, integrity))

    authority("A-ACTIVE", "AUTH-ACTIVATION", "true", "true")
    authority("A-BEFORE", "AUTH-ACTIVATION", "false", "true", action=q(3, 99))
    authority("A-ANCHOR-BEFORE", "AUTH-ANCHOR", "false", "false", action=q(2, 98), anchor=q(3, 99))
    first = dict(pos=p(5, 1, 1), sender=a, receiver=b)
    authority("A-PRE-LOG", "AUTH-TRANSFER", "true", "true", transfers=[first],
              action=q(5, 101, 1, 0), anchor=q(5, 101, 1, 0))
    authority("A-LATE-ANCHOR", "AUTH-ANCHOR", "true", "false", transfers=[first],
              action=q(5, 101, 1, 0), anchor=q(5, 101, 1, 2))
    authority("A-AT-TRANSFER", "AUTH-TRANSFER", "false", "false", transfers=[first],
              action=q(5, 101, 1, 1), anchor=q(6, 102), expected_owner=b, claimed_epoch=1)
    authority("A-AFTER-LOG", "AUTH-TRANSFER", "false", "false", transfers=[first],
              action=q(5, 101, 1, 2), anchor=q(6, 102), expected_owner=b, claimed_epoch=1)
    early = dict(pos=p(3), sender=a, receiver=b)
    authority("A-EARLY-TRANSFER", "AUTH-TRANSFER", "false", "false", transfers=[early],
              expected_owner=b, claimed_epoch=1)
    authority("A-BIND-OWNER-MISMATCH", "AUTH-BINDING", "unknown", "unknown",
              bindings={"a1": base["bindings"]["a1"] | {"owner": b}})
    authority("A-BIND-KEY-MISMATCH", "AUTH-BINDING", "unknown", "unknown",
              bindings={"a1": base["bindings"]["a1"] | {"key": "other"}})
    authority("A-UNKNOWN-PROFILE", "AUTH-BINDING", "unknown", "unknown",
              bindings={"a1": base["bindings"]["a1"] | {"profile": "unknown"}})
    authority("A-REGISTRATION-ONLY", "AUTH-BINDING", "unknown", "unknown", binding_ref=None)
    authority("A-BEFORE-BINDING", "AUTH-BINDING", "false", "true", action=q(2, 98),
              bindings={"a1": base["bindings"]["a1"] | {"activation": 98, "pos": p(2, 1)}})
    authority("A-MISSING-HISTORY", "AUTH-HISTORY", "unknown", "unknown", "unknown", "unknown",
              history_read="missing")
    competing = first | {"receiver": c}
    authority("A-COMPETING-HISTORY", "AUTH-HISTORY", "unknown", "unknown", "unknown", "unknown",
              transfers=[first, competing])
    authority("A-SAME-POSITION-CHAIN", "AUTH-HISTORY", "unknown", "unknown", "unknown", "unknown",
              transfers=[first, competing | {"sender": b}])
    authority("A-BROKEN-LINK", "AUTH-HISTORY", "unknown", "unknown", "unknown", "unknown",
              transfers=[first | {"sender": c}])
    authority("A-WRONG-EPOCH", "AUTH-ATTRIBUTION", "true", "true", integrity="false", claimed_epoch=1)
    authority("A-WRONG-OWNER", "AUTH-ATTRIBUTION", "true", "true", attribution="false", expected_owner=b)
    authority("A-INVALID-SIGNATURE-FACT", "AUTH-INTEGRITY", "true", "true",
              integrity="false", signature_valid=False)
    authority("A-INVALID-ROOT-FACT", "AUTH-INTEGRITY", "true", "true", integrity="false", root_valid=False)
    authority("A-CURRENT-UNREADABLE", "AUTH-CURRENT", "true", "true", "unknown", registration=None)
    authority("A-CURRENT-STALE-URI", "AUTH-CURRENT", "true", "true", "unknown",
              registration=base["registration"] | {"uri": "https://example.invalid/old"})
    authority("A-CURRENT-OTHER-KEY", "AUTH-CURRENT", "true", "true", "false",
              registration=base["registration"] | {"key": "new"})

    history = [first, dict(pos=p(7), sender=b, receiver=c), dict(pos=p(8), sender=c, receiver=a)]
    returned = dict(transfers=history, action=q(10, 106), anchor=q(11, 107), claimed_epoch=3)
    a2 = dict(owner=a, key=key, pos=p(9), activation=106, profile="pq_key_binding.v2")
    both = base["bindings"] | {"a2": a2}
    authority("A-RETURN-OLD", "AUTH-RETURN", "false", "false", **returned)
    authority("A-RETURN-OLD-REF", "AUTH-RETURN", "false", "false", **returned, bindings=both)
    authority("A-RETURN-NEW", "AUTH-RETURN", "true", "true", **returned, bindings=both, binding_ref="a2")
    authority("A-RETURN-NEW-PRE", "AUTH-RETURN", "false", "true", **(returned | {"action": q(9, 105)}),
              bindings=both, binding_ref="a2")
    authority("A-MID-EPOCH", "AUTH-ATTRIBUTION", "false", "false", transfers=history, action=q(7, 104),
              anchor=q(11, 107), claimed_epoch=2, expected_owner=c)
    authority("A-PREVIOUS-EPOCH-UNCHANGED", "AUTH-TRANSFER", "true", "false", transfers=history, anchor=q(6, 102))
    authority("A-REVOCATION", "AUTH-REVOCATION", "true", "false",
              bindings={"a1": base["bindings"]["a1"] | {"revoked_at": p(5)}})

    wallet, other = "0x" + "a" * 40, "0x" + "b" * 40
    h1, h2 = "0x" + "1" * 64, "0x" + "2" * 64
    scope = dict(chain="eip155:1", kind="transfer-from", start=10, stop=12, wallets=[wallet],
                 rules="outgoing transfer events", exclusions=["internal-move"])
    event = dict(chain="eip155:1", kind="transfer-from", wallet=wallet, block=10, tx=h1, activity="trade")
    lane = dict(scope=scope, read="available", source=["eip155:1", "transfer-from"], events=[event], logged=[h1])

    def coverage(id_, obligation, result, missing=(), **changes):
        case(id_, obligation, "completeness", lane | changes,
             {"completeness": result, "missing": list(missing)})

    coverage("C-COMPLETE", "COMP-AVAILABLE", "true")
    coverage("C-MISSING", "COMP-AVAILABLE", "false", [h1], logged=[])
    coverage("C-EMPTY-CHECKED", "COMP-AVAILABLE", "true", events=[], logged=[])
    coverage("C-UNCHECKED", "COMP-SOURCE", "unknown", scope=None)
    coverage("C-UNAVAILABLE", "COMP-EVIDENCE", "unknown", read="unavailable")
    coverage("C-PARTIAL-CLEAN", "COMP-EVIDENCE", "unknown", read="partial")
    coverage("C-PARTIAL-MISSING", "COMP-EVIDENCE", "false", [h1], read="partial", logged=[])
    coverage("C-WRONG-SOURCE", "COMP-SOURCE", "unknown", source=["eip155:2", "transfer-from"])
    coverage("C-OTHER-CHAIN", "COMP-SCOPE", "true", events=[event | {"chain": "eip155:2"}], logged=[])
    coverage("C-OTHER-KIND", "COMP-SCOPE", "true", events=[event | {"kind": "tx-from"}], logged=[])
    coverage("C-OTHER-WALLET", "COMP-SCOPE", "true", events=[event | {"wallet": other}], logged=[])
    coverage("C-BEFORE-RANGE", "COMP-INTERVAL", "true", events=[event | {"block": 9}], logged=[])
    coverage("C-AT-END", "COMP-INTERVAL", "true", events=[event | {"block": 12}], logged=[])
    coverage("C-MIXED-INTERVAL", "COMP-INTERVAL", "unknown", scope=scope | {"stop": "2026-12-07T00:00:00Z"})
    coverage("C-EXCLUDED", "COMP-SCOPE", "true", events=[event | {"activity": "internal-move"}], logged=[])
    coverage("C-MISSING-DISTINCT", "COMP-MISSING", "false", [h1, h2],
             events=[event | {"tx": h2}, event, event], logged=[])
    case("A-COMPLETENESS-INTEGRITY-SEPARATE", "AUTH-INTEGRITY", "authority",
         base | {"coverage": lane | {"logged": []}}, fields("true", "true", "true", complete="false"))

    # Independent preimages and an explicitly grouped three-leaf tree from the draft.
    msg, sig = "log-π", bytes.fromhex("1234")
    v1 = ref_k(b"\x00" + msg.encode())
    v2 = ref_k(b"\x03" + ref_k(msg.encode()) + ref_k(sig))
    first_leaf = ref_k(b"\x03" + ref_k(b"first") + ref_k(sig))
    last_leaf = ref_k(b"\x03" + ref_k(b"last") + ref_k(sig))
    left_pair = ref_k(b"\x01" + first_leaf + v2)
    root = hexk(b"\x01" + left_pair + last_leaf)
    args = {"message": msg, "signature": sig.hex(), "version": "pq-leaf-v2"}
    case("L-V1", "LEAF-FORMULA", "leaf", args | {"version": "pq-leaf-v1"}, {"digest": v1.hex()})
    case("L-V2", "LEAF-FORMULA", "leaf", args, {"digest": v2.hex()})
    case("L-V2-OTHER-MESSAGE", "LEAF-FORMULA", "leaf", args | {"message": "log-φ"},
         {"digest": hexk(b"\x03" + ref_k("log-φ".encode()) + ref_k(sig))})
    case("L-V2-OTHER-SIG", "LEAF-FORMULA", "leaf", args | {"signature": "1235"},
         {"digest": hexk(b"\x03" + ref_k(msg.encode()) + ref_k(bytes.fromhex("1235")))})
    case("L-UNKNOWN", "LEAF-FORMULA", "leaf", args | {"version": "unknown"}, {"digest": None})
    case("L-TREE-EMPTY", "LEAF-TREE", "tree", {"leaves": []}, {"digest": hexk(b"\x02")})
    case("L-TREE-ODD", "LEAF-TREE", "tree",
         {"leaves": [first_leaf.hex(), v2.hex(), last_leaf.hex()]}, {"digest": root})
    proof = dict(args, index=1, count=3, root=root,
                 siblings=[dict(hash=first_leaf.hex(), left=True), dict(hash=last_leaf.hex(), left=False)])
    for id_, changes in [
        ("L-PATH-OK", {}),
        ("L-PATH-ODD-CARRY", {"index": 2, "count": 3, "message": "last",
                              "siblings": [dict(hash=left_pair.hex(), left=True)]}),
        ("L-PATH-EMPTY-COUNT", {"count": 0}),
        ("L-PATH-INVALID-INDEX", {"index": 3}),
        ("L-PATH-WRONG-VERSION", {"version": "pq-leaf-v1"}),
        ("L-PATH-WRONG-DIRECTION", {"siblings": [proof["siblings"][0] | {"left": False}, proof["siblings"][1]]}),
        ("L-PATH-TRUNCATED", {"siblings": proof["siblings"][:1]}),
        ("L-PATH-EXTRA", {"siblings": proof["siblings"] + proof["siblings"][:1]}),
        ("L-PATH-WRONG-ROOT", {"root": "ab" * 32}),
        ("L-PATH-WRONG-SIG", {"signature": "1235"}),
    ]:
        case(id_, "LEAF-PROOF", "proof", proof | changes, {"valid": id_ in {"L-PATH-OK", "L-PATH-ODD-CARRY"}})
    two_leaf = proof | {"count": 2, "root": left_pair.hex(), "siblings": proof["siblings"][:1]}
    case("L-PATH-TWO", "LEAF-PROOF", "proof", two_leaf, {"valid": True})
    short = first_leaf[:31]
    case("L-PATH-SHORT-SIBLING", "LEAF-PROOF", "proof",
         two_leaf | {"root": hexk(b"\x01" + short + v2), "siblings": [dict(hash=short.hex(), left=True)]},
         {"valid": False})

    payload = b'{"v":1}'
    report = dict(payload=payload.hex(), uri="https://example.invalid/report", response_hash=hexk(payload))
    for id_, changes, answer in [
        ("R-COMMITMENT-OK", {}, True),
        ("R-COMMITMENT-MISSING", {"response_hash": None}, False),
        ("R-COMMITMENT-WRONG", {"response_hash": "ab" * 32}, False),
        ("R-COMMITMENT-OTHER-BYTES", {"payload": b'{ "v":1}'.hex()}, False),
    ]:
        case(id_, "REPORT-COMMITMENT", "report", report | changes, {"valid": answer})
    for id_, integrity, receipts, response in [
        ("R-SCALAR-OK", "true", [True], 100),
        ("R-SCALAR-INTEGRITY", "false", [True], 0),
        ("R-SCALAR-RECEIPT", "true", [False], 0),
    ]:
        case(id_, "REPORT-SCALAR", "scalar", {"integrity": integrity, "receipts": receipts, "currentAuthority": "unknown"},
             {"response": response})
    return rows


if __name__ == "__main__":
    import sys

    payload = (json.dumps(build(), indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
    with Path(sys.argv[1]).open("xb") as stream:
        stream.write(payload)
