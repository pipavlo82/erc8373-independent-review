"""ReceiptOS / NOSAI KVRM-COR-003. Closed offline comparison, Python 3.10+."""
import argparse
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROFILE = "afea8854c1b46577f7870cb69e1c0545dec14bc080fd7779aba3071a7243faa1"
MANIFEST = "27a6e09d7c9263841e5af411b9eb2786b8455a80cf90eb79e6d2f94865b23b32"
ORDER = ("receipt_digest", "registry_binding", "gate_trace", "selector_scores")
MATRIX = (
    ("01", "run_01_matching_registry_and_runtime", "registry_match.json", True),
    ("02", "run_02_runtime_withheld", "registry_match.json", False),
    ("03", "run_03_drifted_registry_with_runtime", "registry_drifted.json", True),
)
CORE = "receipt_version decision state_snapshot registry runtime_config candidates gate_trace verdict execution".split()
REG = "registry_name version required_features context_schema actions".split()
ACTION = "action_id name description parameters_schema support_spec tags".split()


def require(ok, why):
    if not ok:
        raise ValueError(why)


def dig(raw):
    return hashlib.sha256(raw).hexdigest()


def unique(items):
    out = dict(items)
    require(len(out) == len(items), "duplicate key")
    return out


def reject(value):
    raise ValueError("nonfinite number")


def validate(x, rvr):
    if isinstance(x, dict):
        for k, v in x.items():
            validate(k, rvr)
            validate(v, rvr)
    elif isinstance(x, list):
        for v in x:
            validate(v, rvr)
    elif isinstance(x, str):
        x.encode("utf-8")
    elif x is not None and type(x) is not bool:
        require(not rvr and type(x) in (int, float) and math.isfinite(x), "numeric domain")


def parse(raw, rvr=False):
    value = json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=reject)
    validate(value, rvr)
    return value


def canon(x):
    validate(x, True)
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def kbytes(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=True, allow_nan=False,
                      separators=(",", ":")).encode()


def pinned(raw, sha):
    require(dig(raw) == sha, "pin mismatch")
    return raw


def profile():
    base = HERE / "profile"
    p = parse((base / "verification-profile.json").read_bytes(), True)
    pinned(canon(p), PROFILE)
    items = [*p["profileSchemaContract"].values(), p["verificationSpecification"],
             *p["schemaContracts"]]
    loaded = {}
    for dep in items:
        raw = pinned((base / dep["path"]).read_bytes(), dep["sha256"])
        loaded[dep["id"]] = parse(raw)
    spec = loaded["specification"]
    claim = parse((HERE / "claim.json").read_bytes(), True)
    require(claim == spec["claim"], "claim mismatch")
    return p, spec, claim


def receipt_id(r):
    return "kvrx-" + dig(kbytes({k: r[k] for k in CORE if r.get(k) is not None}))


def registry_id(reg):
    payload = {k: reg[k] for k in REG}
    require(all(set(a) == set(ACTION) for a in payload["actions"]), "action shape")
    return dig(kbytes(payload))


def features(r):
    f = r["decision"]["input_features"].copy()
    for k, v in r["state_snapshot"]["state"].items():
        require("st_" + k not in f, "shadowed state feature")
        f["st_" + k] = v
    require(type(f["amount"]) is int and type(f["account_verified"]) is bool
            and type(f["st_refundable"]) is bool, "feature type")
    return f


def gate(reg, f):
    def leaf(x):
        actual, expected = f[x["feature"]], x["value"]
        require(type(actual) is type(expected), "predicate types")
        if x["op"] == "eq":
            return actual == expected
        require(x["op"] == "lte" and type(actual) is int, "unsupported operation")
        return actual <= expected
    out = []
    for a in reg["actions"]:
        rule = a["support_spec"]
        require(isinstance(rule, dict) and (not rule or set(rule) == {"all"}), "gate syntax")
        passed = all([leaf(cond) for cond in rule.get("all", [])])
        out.append({"action_id": a["action_id"], "passed": passed})
    return out


def selector(f):
    # Derive independently from the documented rule. No receipt scores as inputs.
    refund, human = "issue_refund", "request_human_review"
    if f["account_verified"] and f["st_refundable"] and f["amount"] <= 500:
        return [(refund, 920000), (human, 450000)]
    return [(human, 850000), (refund, 150000)]


def scores_ok(r, predicted):
    rows = r["candidates"]
    v = r["verdict"]
    return (len(rows) == len(predicted)
            and all(a["action_id"] == name and type(a["confidence_q6"]) is int
                    and abs(a["confidence_q6"] - q6) <= 1
                    for a, (name, q6) in zip(rows, predicted))
            and v["final_status"] == "executed" and v["selected_action_id"] == predicted[0][0])


def descriptor(data):
    members = []
    for key in ("config", "receipt", "registry", "runtime"):
        if key not in data:
            require(key == "runtime", "missing required input")
            members.append(dict(id=key, status="UNAVAILABLE", reasonCode="WITHHELD_BY_DESIGN"))
        else:
            buf = data[key]
            media = "text/plain" if key == "runtime" else "application/json"
            members.append(dict(id=key, status="PRESENT", mediaType=media,
                                byteLength=str(len(buf)), digest=dig(buf)))
    return dict(schema="nosai.kvrm.evidence.v1", members=members)


def admit(desc, data):
    if any(m["status"] == "PRESENT" and m["id"] not in data for m in desc["members"]):
        raise ValueError("CANNOT_RECOMPUTE: PRESENT_PAYLOAD_UNAVAILABLE")
    require(set(data) <= {"config", "receipt", "registry", "runtime"}
            and desc == descriptor(data), "GATE_REJECTED: PAYLOAD")


def evaluate(spec, claim, desc, data, choose=selector):
    admit(desc, data)
    r = parse(data["receipt"])
    reg = parse(data["registry"])
    cfg = parse(pinned(data["config"], spec["configSha256"]))
    if "runtime" in data:
        pinned(data["runtime"], spec["runtimeSha256"])
    require(r["runtime_config"] == dict(cfg, config_digest=dig(kbytes(cfg))), "config")
    checks = dict.fromkeys(ORDER, "never_ran")
    rid, regid = receipt_id(r), None

    def finish(reason):
        outcome = {"ALL_FOUR_PASSED": "VERIFIED", "RUNTIME_WITHHELD": "UNVERIFIABLE"}.get(
            reason, "REFUTED")
        return dict(schema="nosai.kvrm.result.v1", proposition=claim["proposition"],
                    receiptId=claim["receiptId"], outcome=outcome, reasonCode=reason,
                    computedReceiptId=rid, computedRegistryDigest=regid, checks=checks,
                    selectorInvoked=checks["selector_scores"] != "never_ran")

    def step(k, ok):
        checks[k] = "passed" if ok else "failed"
        return ok

    if not step("receipt_digest", r["receipt_version"] == "0.1"
                and rid == r["receipt_id"] == claim["receiptId"]):
        return finish("RECEIPT_MISMATCH")
    regid = registry_id(reg)
    if not step("registry_binding", regid == r["registry"]["digest"]):
        return finish("REGISTRY_MISMATCH")
    f = features(r)
    if not step("gate_trace", kbytes(gate(reg, f)) == kbytes(r["gate_trace"]["evaluated"])):
        return finish("GATE_MISMATCH")
    if "runtime" not in data:
        return finish("RUNTIME_WITHHELD")
    if not step("selector_scores", scores_ok(r, choose(f))):
        return finish("SELECTOR_MISMATCH")
    return finish("ALL_FOUR_PASSED")


def issue(claim, desc, result):
    return dict(claimDigest=dig(canon(claim)), evidenceSetDigest=dig(canon(desc)),
                verificationProfileDigest=PROFILE, resultDigest=dig(canon(result)),
                outcome=result["outcome"], reasonCode=result["reasonCode"])


def inputs(regname, with_runtime):
    # A missing file on disk never silently degrades into the withheld case.
    paths = dict(config="runtime_config.json", receipt="receipt.json", registry=regname)
    if with_runtime:
        paths["runtime"] = "runtime.py"
    manifest = parse(pinned((HERE / "reference/MANIFEST.json").read_bytes(), MANIFEST))
    integrity = {f["path"]: f for f in manifest["files"]}
    data = {}
    for key, name in paths.items():
        f = integrity[name]
        path = HERE / "evidence" / (name + ".txt" if name == "runtime.py" else name)
        data[key] = pinned(path.read_bytes(), f["sha256"])
        require(len(data[key]) == f["bytes"], "input length")
    return data


def generate():
    p, spec, claim = profile()
    bycase = {}
    for short, name, regname, runtime in MATRIX:
        data = inputs(regname, runtime)
        desc = descriptor(data)
        obs = evaluate(spec, claim, desc, data)
        bycase[short] = dict(evidence=desc, result=obs, receipt=issue(claim, desc, obs))
    return p, bycase


def compare(p, cases):
    # Only called after generation. Neither answer file enters evaluate().
    v = p["conformanceVectorSet"]
    dep, = v["members"]
    require(dig((dep["path"] + "\t" + dep["sha256"] + "\n").encode()) == v["digest"], "vector set")
    vectors = parse(pinned((HERE / "profile" / dep["path"]).read_bytes(), dep["sha256"]))
    require(vectors["order"] == list(ORDER) and len(vectors["controls"]) == 3, "vector count")
    ref = HERE / "reference"
    manifest = parse(pinned((ref / "MANIFEST.json").read_bytes(), MANIFEST))
    fname = "expected_kvrm_results.json"
    sha = next(f["sha256"] for f in manifest["files"] if f["path"] == fname)
    baseline = parse(pinned((ref / fname).read_bytes(), sha))
    refs = {a["run_id"]: a for a in baseline["runs"]}
    require(len(refs) == len(baseline["runs"]) == len(MATRIX), "baseline runs")
    for i, (short, name, filename, supplied) in enumerate(MATRIX):
        result = cases[short]["result"]
        row = refs[name]
        original = row["inputs"]
        require(original["registry_file"] == filename and original["runtime_supplied"] is supplied
                and original["registry_recomputed_digest"] == result["computedRegistryDigest"]
                and original["receipt_sha256"] == baseline["receipt_sha256"]
                == next(m["digest"] for m in cases[short]["evidence"]["members"] if m["id"] == "receipt")
                and result["receiptId"] == baseline["receipt_id"], "input comparison")
        cells = result["checks"]
        require(cells == row["four_column_checks"], "reference mismatch " + name)
        require([*(cells[k] for k in ORDER), result["outcome"], result["reasonCode"]]
                == vectors["controls"][i][1:], "control " + name)
        print(short, "KVRM", row["kvrm_ai_report"]["status"], *[cells[k] for k in ORDER],
              "=>", result["outcome"], result["reasonCode"])
    print("12/12 check states agree with published KVRM rows")


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--emit", type=Path, help="Create a new record tree without loading answers")
    args = cli.parse_args()
    p, cases = generate()
    if args.emit:
        args.emit.mkdir(exist_ok=False)
    for key, outputs in cases.items():
        folder = (args.emit or HERE / "records") / key
        if args.emit:
            folder.mkdir()
        for name, value in outputs.items():
            path = folder / (name + ".json")
            if args.emit:
                path.write_bytes(canon(value))
            else:
                require(path.read_bytes() == canon(value), "artifact mismatch: " + str(path))
    if not args.emit:
        compare(p, cases)


if __name__ == "__main__":
    main()
