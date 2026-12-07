"""Independent verifier for the frozen historical evidence format."""
import argparse
import hashlib
import io
import json
import re
from pathlib import Path

from dilithium_py.ml_dsa import ML_DSA_65
from opentimestamps.core.notary import BitcoinBlockHeaderAttestation, PendingAttestation
from opentimestamps.core.op import OpSHA256
from opentimestamps.core.serialize import DeserializationError, StreamDeserializationContext
from opentimestamps.core.timestamp import DetachedTimestampFile

from chain_codec import k256, raw_hex, receipt_bytes, transaction, unhex

DAY = "2026-12-04"
DAY_NUMBER = 20791
COUNT = 24
CHAIN = 4663
CONTRACT = "0xd73082220034a009f51408d902bb0de7416644e1"
ANCHOR_BLOCK = 130707976
CALL_BLOCK = 132432703
BITCOIN_HEIGHT = 979011
BITCOIN_HASH = "000000000000000000002d1c39cd11460cd0e703e721b2863bc06d035fed1403"
# Frozen topic0. The ABI-compatible topic/data layout is asserted separately.
EVENT_TOPIC = "0x82e8e67be9e3deee44ce4d86f652a88bba40b9c2726e3ff2ad58ac96de00beb5"
RECORD_IDS = (2, 34, 85, 95, 96, 126, 137, 392, 472, 483, 496, 502, 565, 615, 716, 720, 805, 820, 839, 849, 911, 963, 968, 988)

ANCHOR_IDS = ("transaction.hash", "transaction.sender", "transaction.call", "receipt.binding", "receipt.payload",
              "event.topic_emitter_day", "event.root_count", "event.position", "state.call_binding", "state.result")
BITCOIN_IDS = ("statement.binding", "header.identity", "header.metadata", "header.pow", "ots.document",
               "ots.attestations", "ots.roots")


def loads(data):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate member: {key}")
            result[key] = value
        return result

    def reject_constant(value):
        raise ValueError(f"invalid JSON constant: {value}")

    return json.loads(data.decode("utf-8"), object_pairs_hook=unique, parse_constant=reject_constant)


def read_json(root, name):
    return loads((root / name).read_bytes())


def json_values_equal(expected, observed):
    """Compare decoded JSON values without numeric type coercion."""
    if type(expected) is not type(observed):
        return False
    if isinstance(expected, dict):
        return expected.keys() == observed.keys() and all(
            json_values_equal(value, observed[key]) for key, value in expected.items()
        )
    if isinstance(expected, list):
        return len(expected) == len(observed) and all(
            json_values_equal(left, right) for left, right in zip(expected, observed)
        )
    return expected == observed


class Ledger:
    def __init__(self):
        self.rows = {}

    def same(self, name, expected, observed):
        if name in self.rows:
            raise ValueError(f"duplicate assertion {name}")
        self.rows[name] = {"expected": expected, "observed": observed, "pass": json_values_equal(expected, observed)}


def expected_ids():
    return ({"records.ids", "tree.order", "tree.root", *ANCHOR_IDS, *BITCOIN_IDS}
            | {f"fly.{fly}.{item}" for fly in RECORD_IDS for item in ("entry_root", "message", "signature", "leaf", "proof_path", "proof_root")})


def leaf(message):
    return k256(b"\x00" + message)


def merge(left, right):
    return k256(b"\x01" + left + right)


def levels(values):
    if not values:
        raise ValueError("no leaves")
    tree = [values]
    while len(tree[-1]) > 1:
        current = tree[-1]
        tree.append([merge(current[i], current[i + 1]) if i + 1 < len(current) else current[i] for i in range(0, len(current), 2)])
    return tree


def proof(tree, position):
    result = []
    for level in tree[:-1]:
        other = position ^ 1
        if other < len(level):
            result.append({"hash": raw_hex(level[other]), "left": other < position})
        position //= 2
    return result


def verify_records(root, ledger):
    records = read_json(root, "attestations.json")
    ledger.same("records.ids", list(RECORD_IDS), sorted(row["fly"] for row in records))
    advertised = read_json(root, "day-tree.json")
    ledger.same("tree.order", ["pq-leaf-v1", *RECORD_IDS], [advertised["leaf_format"], *[r["fly"] for r in advertised["leaves"]]])
    index = {row["fly"]: row for row in advertised["leaves"]}
    reconstructed = []
    for row in sorted(records, key=lambda row: row["fly"]):
        fly = row["fly"]
        key = f"fly.{fly}."
        trades = row["trades"]
        if type(fly) is not int or not isinstance(trades, list) or not all(isinstance(line, str) for line in trades):
            raise ValueError("invalid historical attestation shape")
        entry_leaves = [leaf(entry.encode("utf-8")) for entry in trades]
        entry_root = raw_hex(levels(entry_leaves)[-1][0]) if entry_leaves else raw_hex(leaf(b"fly.ai empty day"))
        ledger.same(key + "entry_root", entry_root, row["root"])
        fields = dict(v=1, kind="fly.ai trade log", fly=fly, day=DAY, trades=len(trades), root=entry_root)
        message = json.dumps(fields, ensure_ascii=False, separators=(",", ":"))
        ledger.same(key + "message", [DAY, message], [row["day"], row["message"]])
        valid = row["alg"] == "ML-DSA-65" and ML_DSA_65.verify(
            unhex(row["public_key"], 1952), message.encode("utf-8"), unhex(row["signature"], 3309), ctx=b"")
        ledger.same(key + "signature", True, valid)
        reconstructed.append(leaf(message.encode("utf-8")))
        ledger.same(key + "leaf", raw_hex(reconstructed[-1]), index[fly]["leaf"])
    tree = levels(reconstructed)
    computed = tree[-1][0]
    ledger.same("tree.root", raw_hex(computed), advertised["root"])
    for position, row in enumerate(sorted(records, key=lambda row: row["fly"])):
        key = f"fly.{row['fly']}."
        supplied = index[row["fly"]]["proof"]
        ledger.same(key + "proof_path", proof(tree, position), supplied)
        result = reconstructed[position]
        for step in supplied:
            if type(step["left"]) is not bool:
                raise ValueError("nonboolean proof direction")
            sibling = unhex(step["hash"], 32)
            result = merge(sibling, result) if step["left"] else merge(result, sibling)
        ledger.same(key + "proof_root", raw_hex(computed), raw_hex(result))
    return computed


def word(value):
    return value.to_bytes(32, "big")


def committed_call(signature, args):
    return k256(signature.encode("ascii"))[:4] + args


def verify_anchor(root, ledger, daily):
    tx = read_json(root, "anchor/tx.json")
    receipt = read_json(root, "anchor/receipt.json")
    block = read_json(root, "anchor/block.json")
    call = read_json(root, "anchor/rootOf-call.json")
    raw, sender = transaction(tx)
    ledger.same("transaction.hash", raw_hex(k256(raw)), tx["hash"])
    ledger.same("transaction.sender", sender, tx["from"])
    expected_call = raw_hex(committed_call("post(uint32,bytes32,uint32)", word(DAY_NUMBER) + daily + word(COUNT)))
    ledger.same("transaction.call", [hex(CHAIN), CONTRACT, "0x0", "0x2", expected_call],
                [tx["chainId"], tx["to"].lower(), tx["value"], tx["type"], tx["input"]])
    ledger.same("receipt.binding",
                [tx["hash"], block["hash"], hex(ANCHOR_BLOCK), tx["transactionIndex"], "0x1", CONTRACT, sender,
                 block["hash"], hex(ANCHOR_BLOCK), block["timestamp"], tx["type"], None, hex(ANCHOR_BLOCK)],
                [receipt["transactionHash"], receipt["blockHash"], receipt["blockNumber"], receipt["transactionIndex"],
                 receipt["status"], receipt["to"], receipt["from"], tx["blockHash"], tx["blockNumber"], tx["blockTimestamp"],
                 receipt["type"], receipt["contractAddress"], block["number"]])
    try:
        encoded_receipt = receipt_bytes(receipt)
    except ValueError:
        encoded_receipt = None
    ledger.same("receipt.payload", True, encoded_receipt is not None)
    event = receipt["logs"][0]
    ledger.same("event.topic_emitter_day", [1, CONTRACT, [EVENT_TOPIC, raw_hex(word(DAY_NUMBER))]],
                [len(receipt["logs"]), event["address"], event["topics"]])
    ledger.same("event.root_count", raw_hex(daily + word(COUNT)), event["data"])
    ledger.same("event.position",
                [block["hash"], block["number"], tx["hash"], tx["transactionIndex"], block["timestamp"], "0x2", False],
                [event["blockHash"], event["blockNumber"], event["transactionHash"], event["transactionIndex"],
                 event["blockTimestamp"], event["logIndex"], event["removed"]])
    state_selector = committed_call("rootOf(uint32)", b"")
    ledger.same("state.call_binding",
                [CONTRACT, CHAIN, "rootOf(uint32)", raw_hex(state_selector), DAY_NUMBER, raw_hex(state_selector + word(DAY_NUMBER)), CALL_BLOCK],
                [call["contract"].lower(), call["chainId"], call["function"], call["selector"], call["day"], call["calldata"], call["block"]])
    ledger.same("state.result", raw_hex(daily), call["result"])


def b256(data):
    return hashlib.sha256(hashlib.sha256(data).digest()).digest()[::-1]


def bitcoin_target(header):
    bits = int.from_bytes(header[72:76], "little")
    exponent, mantissa = bits >> 24, bits & 0x007fffff
    if exponent < 3 or bits & 0x00800000 or not mantissa:
        raise ValueError("unexpected compact target")
    return mantissa << (8 * (exponent - 3))


def decode_ots(data):
    context = StreamDeserializationContext(io.BytesIO(data))
    detached = DetachedTimestampFile.deserialize(context)
    context.assert_eof()
    return detached


def timestamp_paths(node, prefix=()):
    for attestation in sorted(node.attestations, key=str):
        yield prefix, node.msg, attestation
    for operation, child in sorted(node.ops.items(), key=lambda pair: str(pair[0])):
        yield from timestamp_paths(child, (*prefix, str(operation)))


def verify_bitcoin(root, ledger, daily):
    sub = root / "bitcoin"
    document = (sub / (DAY + ".txt")).read_bytes()
    info = read_json(sub, "block-979011.json")
    header = bytes.fromhex((sub / "block-979011.header.hex").read_text(encoding="ascii"))
    committed_statement = [
        "fly.ai Trader Fly signed trade logs (ML-DSA-65), FlyLogRoots",
        f"day {DAY} (unix day {DAY_NUMBER})", f"root {raw_hex(daily)}", f"leaves {COUNT}",
        f"anchor chain {CHAIN} contract {CONTRACT} rootOf({DAY_NUMBER})",
    ]
    ledger.same("statement.binding", committed_statement, document.decode("ascii").splitlines())
    block_hash = b256(header)
    ledger.same("header.identity", [80, BITCOIN_HEIGHT, BITCOIN_HASH, BITCOIN_HASH], [len(header), info["height"], info["id"], block_hash.hex()])
    ledger.same("header.metadata", [info["previousblockhash"], info["merkle_root"], info["timestamp"]],
                [header[4:36][::-1].hex(), header[36:68][::-1].hex(), int.from_bytes(header[68:72], "little")])
    target = bitcoin_target(header)
    max_target = 0xffff << (8 * (0x1d - 3))
    ledger.same("header.pow", True, 0 < int.from_bytes(block_hash, "big") <= target <= max_target)
    try:
        detached = decode_ots((sub / (DAY + ".txt.ots")).read_bytes())
    except (DeserializationError, ValueError, IndexError, EOFError) as error:
        ledger.same("ots.document", True, False)
        ledger.same("ots.attestations", [2, 4], [])
        ledger.same("ots.roots", True, False)
        return {"decode_error": str(error)}
    ledger.same("ots.document", [True, hashlib.sha256(document).hexdigest()],
                [isinstance(detached.file_hash_op, OpSHA256), detached.file_digest.hex()])
    attestations = list(timestamp_paths(detached.timestamp))
    confirmed = [(path, message, att) for path, message, att in attestations if isinstance(att, BitcoinBlockHeaderAttestation)]
    pending = [{"calendar": str(att), "operation_path": path,
                "verified_descendant": any(other[:len(path)] == path for other, _, _ in confirmed)}
               for path, _, att in attestations if isinstance(att, PendingAttestation)]
    ledger.same("ots.attestations", [2, 4], [len(confirmed), len(pending)])
    ledger.same("ots.roots", True, bool(confirmed) and all(att.height == BITCOIN_HEIGHT and message == header[36:68] for _, message, att in confirmed))
    return {"confirmed": [{"height": att.height, "digest_wire_order": message.hex(), "operation_path": path} for path, message, att in confirmed],
            "pending": pending, "bitcoin_block": block_hash.hex(), "stamped_file_sha256": hashlib.sha256(document).hexdigest()}


def verify(root):
    ledger = Ledger()
    daily = verify_records(root, ledger)
    verify_anchor(root, ledger, daily)
    details = verify_bitcoin(root, ledger, daily)
    missing = sorted(expected_ids() - ledger.rows.keys())
    unexpected = sorted(ledger.rows.keys() - expected_ids())
    end = {"executed": len(ledger.rows), "missing": missing, "unexpected": unexpected,
           "failed": sorted(name for name, row in ledger.rows.items() if not row["pass"])}
    return {"summary": end, "daily_root": raw_hex(daily), "bitcoin": details, "assertions": ledger.rows}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    result = verify(args.source)
    print(json.dumps(result, indent=2, sort_keys=True))
    summary = result["summary"]
    return int(bool(summary["failed"] or summary["missing"] or summary["unexpected"]))


if __name__ == "__main__":
    raise SystemExit(main())
