"""Research oracle for selected ERC-8547 properties on synthetic evidence."""

from Crypto.Hash import keccak


def k(data):
    return keccak.new(digest_bits=256, data=data).digest()


def ownership_history(data):
    if data["history_read"] != "complete":
        return None
    history = [(tuple(data["registration_pos"]), data["initial_owner"])]
    for event in sorted(data["transfers"], key=lambda item: item["pos"]):
        position, sender, receiver = tuple(event["pos"]), event["sender"], event["receiver"]
        previous_position, previous_owner = history[-1]
        if position <= previous_position:
            return None
        if sender != previous_owner:
            return None
        history.append((position, receiver))
    return history


def epoch_at(history, position):
    for index in range(len(history) - 1, -1, -1):
        if history[index][0] <= position:
            return index, history[index][1]
    return None, None


def admitted_binding(data, history):
    binding = data["bindings"].get(data["binding_ref"])
    if binding is None:
        return None
    if binding["profile"] != "pq_key_binding.v2":
        return None
    if binding["key"] != data["signing_key"]:
        return None
    _, owner = epoch_at(history, tuple(binding["pos"]))
    if binding["owner"] != owner:
        return None
    return binding


def authority_at(history, binding, query):
    if query is None or binding is None:
        return "unknown"
    position, binding_position = tuple(query["pos"]), tuple(binding["pos"])
    if position < binding_position:
        return "false"
    if query["time"] < binding["activation"]:
        return "false"
    if any(binding_position < event <= position for event, _ in history[1:]):
        return "false"
    if "revoked_at" in binding and tuple(binding["revoked_at"]) <= position:
        return "false"
    return "true"


def current_authority(data):
    resolved = data["registration"]
    if resolved is None:
        return "unknown"
    if resolved["uri"] != data["registry_uri"]:
        return "unknown"
    return "true" if resolved["key"] == data["signing_key"] else "false"


def authority(data):
    history = ownership_history(data)
    epoch_correct = True
    action_authority = anchor_authority = current = attribution = "unknown"
    if history is not None:
        binding = admitted_binding(data, history)
        epoch, attributed_owner = epoch_at(history, tuple(data["action"]["pos"]))
        attribution = "true" if attributed_owner == data["expected_owner"] else "false"
        epoch_correct = data["claimed_epoch"] == epoch
        action_authority = authority_at(history, binding, data["action"])
        anchor_authority = authority_at(history, binding, data["anchor"])
        current = current_authority(data)
    integrity = "true" if data["signature_valid"] and data["root_valid"] and epoch_correct else "false"
    return dict(
        integrity=integrity,
        completeness=completeness(data.get("coverage"))["completeness"],
        historicalAttribution=attribution,
        actionTimeAuthority=action_authority,
        anchorTimeAuthority=anchor_authority,
        currentAuthority=current,
    )


def completeness(data):
    unknown = {"completeness": "unknown", "missing": []}
    if data is None or data["scope"] is None:
        return unknown
    scope = data["scope"]
    if data["source"] != [scope["chain"], scope["kind"]]:
        return unknown
    if data["read"] not in {"available", "partial"}:
        return unknown
    start, stop = scope["start"], scope["stop"]
    if type(start) is not int or type(stop) is not int or stop < start:
        return unknown
    logged = set(data["logged"])
    missing = []
    for event in data["events"]:
        if event["chain"] != scope["chain"]:
            continue
        if event["kind"] != scope["kind"]:
            continue
        if event["wallet"] not in scope["wallets"]:
            continue
        if event["block"] < start or event["block"] >= stop:
            continue
        if event["activity"] in scope["exclusions"]:
            continue
        if event["tx"] not in logged:
            missing.append(event["tx"])
    missing = sorted(set(missing))
    result = "false" if missing else "true" if data["read"] == "available" else "unknown"
    return {"completeness": result, "missing": missing}


def leaf(data):
    message = data["message"].encode("utf-8")
    if data["version"] == "pq-leaf-v1":
        return k(b"\x00" + message)
    if data["version"] == "pq-leaf-v2":
        return k(b"\x03" + k(message) + k(bytes.fromhex(data["signature"])))
    return None


def node(left, right):
    return k(b"\x01" + left + right)


def tree(data):
    row = [bytes.fromhex(value) for value in data["leaves"]]
    if not row:
        return k(b"\x02")
    while len(row) > 1:
        upper = [node(row[index], row[index + 1]) for index in range(0, len(row) - 1, 2)]
        if len(row) % 2:
            upper.append(row[-1])
        row = upper
    return row[0]


def proof(data):
    index, count = data["index"], data["count"]
    if count < 1 or not 0 <= index < count:
        return False
    digest = leaf(data)
    if digest is None:
        return False
    used = 0
    siblings = data["siblings"]
    while count > 1:
        if (index ^ 1) < count:
            if used >= len(siblings):
                return False
            item = siblings[used]
            expected_left = bool(index % 2)
            sibling = bytes.fromhex(item["hash"])
            if len(sibling) != 32 or item["left"] is not expected_left:
                return False
            digest = node(sibling, digest) if expected_left else node(digest, sibling)
            used += 1
        index //= 2
        count = (count + 1) // 2
    return used == len(siblings) and digest.hex() == data["root"]


def evaluate(category, data):
    if category == "authority":
        return authority(data)
    if category == "completeness":
        return completeness(data)
    if category in {"leaf", "tree"}:
        digest = leaf(data) if category == "leaf" else tree(data)
        return {"digest": digest.hex() if digest is not None else None}
    if category == "proof":
        return {"valid": proof(data)}
    if category == "report":
        return {"valid": not data["uri"] or k(bytes.fromhex(data["payload"])).hex() == data["response_hash"]}
    if category == "scalar":
        return {"response": 100 if data["integrity"] == "true" and all(data["receipts"]) else 0}
    raise ValueError(category)
