"""Read the official SSZ fixtures. Run in the generated current-pr environment."""
import hashlib
import importlib
import json
from pathlib import Path
import sys
import snappy

HERE = Path(__file__).resolve().parent
CASES = json.loads((HERE / "source/cases.json").read_text(encoding="utf-8"))
G = 10**9

def check(cond, label):
    if not cond:
        raise ValueError(label)

def read_state(data, spec):
    raw = snappy.decompress(data)
    obj = spec.BeaconState.decode_bytes(raw)
    check(bytes(obj.encode_bytes()) == raw, "SSZ round trip")
    return obj, {
        "ssz_sha256": hashlib.sha256(raw).hexdigest(),
        "ssz_bytes": len(raw),
        "compressed_sha256": hashlib.sha256(data).hexdigest(),
    }

def examine(key, a, b, heze, izar):
    before = list(map(int, a.balances))
    after = list(map(int, b.balances))
    regs = {int(r.validator_index): r for r in a.validator_pq_registrations}
    check(len(before) == len(after) == len(a.validators) == len(b.validators), key)
    check(sum(before) == sum(after), key + " total")
    check(int(a.slot) == int(b.slot), key + " slot")
    check(bytes(b.fork.current_version) == bytes(izar.config.IZAR_FORK_VERSION), key)
    withdrawals = [int(w.amount) for w in a.pending_partial_withdrawals]
    expected = before.copy()
    cut = int(a.finalized_checkpoint.epoch) * int(heze.SLOTS_PER_EPOCH)
    result = dict(validators=len(before), slot=int(a.slot), finalized_slot=cut,
                  first_three_before_gwei=before[:3], first_three_after_gwei=after[:3],
                  total_balance_gwei=sum(before), pending_before_gwei=withdrawals,
                  pending_after=len(b.pending_partial_withdrawals))
    if key != "C6":
        check(int(regs[0].target_index) == 1, key + " target")
        check(int(regs[0].slot) <= cut, key + " finality")
        result.update(target_slot=int(regs[1].slot), target_points_to=int(regs[1].target_index),
                      target_limit_gwei=int(b.validators[1].max_effective_balance),
                      source_exit_epoch=int(b.validators[0].exit_epoch),
                      source_withdrawable_epoch=int(b.validators[0].withdrawable_epoch))
        check(int(b.validators[0].withdrawable_epoch) == int(b.slot) // int(izar.SLOTS_PER_EPOCH)
              + int(izar.config.UNREGISTERED_VALIDATOR_WITHDRAWABILITY_DELAY), key + " delay")
    if key == "C1":
        check(int(regs[1].target_index) == 2 and int(regs[2].target_index) == 2, key)
        check(before[1] == 1024 * G and before[1] < result["target_limit_gwei"], key)
        check(izar.is_legacy_validator(a, b, 1), key)
        expected[2] += before[1]
        expected[1] = 0
    elif key == "C2":
        check(int(regs[1].slot) > cut and int(regs[1].target_index) == 1, key)
        check(before[1] < result["target_limit_gwei"] and izar.is_legacy_validator(a, b, 1), key)
    elif key == "C3":
        check(before[1] == result["target_limit_gwei"] + 1, key)
    elif key == "C4":
        check(before[0] == 100 * G and withdrawals == [30 * G], key)
        check(int(a.pending_partial_withdrawals[0].validator_index) == 0, key)
        check(not b.pending_partial_withdrawals, key + " obsolete queue")
        expected[0] -= 70 * G
        expected[1] += 70 * G
    elif key == "C5":
        check(withdrawals == [before[0] + 1], key)
        check(int(a.pending_partial_withdrawals[0].validator_index) == 0, key)
    elif key == "C6":
        entered = [int(regs[i].sweep_threshold) for i in range(6)]
        observed = [int(b.validators[i].max_effective_balance) for i in range(6)]
        check(entered == [1, 31, 32, 8192, 8193, 65535], key + " inputs")
        check(observed == [v * G for v in [2048, 2048, 32, 8192, 2048, 2048]], key + " limits")
        result["input_eth"] = entered
        result["applied_eth"] = [v // G for v in observed]
    else:
        raise ValueError(key)
    check(expected == after, key + " every balance")
    result["all_balances_match"] = True
    return result

def compare(root, preset, case, h, z):
    case_name = case["node"].split("::")[1].removeprefix("test_")
    d = Path(preset) / "izar/fork/fork/pyspec_tests" / case_name
    rec = {"preset": preset, "id": case["id"], "original": case["source"]}
    snaps = []
    for when, spec in [("pre", h), ("post", z)]:
        rel = d / (when + ".ssz_snappy")
        file1 = (root / case["source"] / rel).read_bytes()
        file2 = (root / "current-pr" / rel).read_bytes()
        check(file1 == file2, f"{preset} {case_name} {when} changed")
        obj, detail = read_state(file2, spec)
        rec[when] = {**detail, "equal_bytes": True}
        snaps.append(obj)
    rec["observed"] = examine(case["id"], *snaps, h, z)
    return rec

def run(root):
    data = []
    for preset in ["minimal", "mainnet"]:
        h = importlib.import_module("eth_consensus_specs.heze." + preset)
        z = importlib.import_module("eth_consensus_specs.izar." + preset)
        for item in CASES:
            data.append(compare(root, preset, item, h, z))
            print(preset, item["id"], "OK", flush=True)
    check(len(data) == 12, "coverage")
    return data

if __name__ == "__main__":
    data = run(Path(sys.argv[1]))
    output = Path(sys.argv[2])
    output.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
