from __future__ import annotations

import copy
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent
BASELINE = ROOT.parent / "baseline_snapshot"
SUPPORT = ROOT / "support" if (ROOT / "support").exists() else BASELINE
CASES = json.loads((SUPPORT / "CASES.json").read_text(encoding="utf-8"))
BY_ID = {row["id"]: row["input"] for row in CASES}

EVENT_IDS = [
    "early_unknown", "invalid_then_good", "early_good_late_unknown",
    "pending_before_known", "same_time_terminal_later_log", "terminal_equal",
    "recovery_wait", "recovery_active", "after_recovery", "same_material",
    "reused_epoch", "late_recovery", "old_material_return", "history_only",
    "history_complete_no_method", "bare_rpc", "duplicated", "position_conflict",
    "omitted", "partial", "other_chain", "wrong_name", "namespace_verifier",
    "namespace_account", "contract", "unfinalized", "reorg", "terminal_history",
]
SIGNING_IDS = [
    "sign_lost_response", "sign_fee_replacement", "sign_concurrent", "sign_clone",
    "sign_restore_backup", "sign_old_same_bytes", "sign_double_request", "sign_aba",
    "sign_lost_freshness", "sign_rollback_different", "sign_fresh_recovery",
    "sign_old_generation",
]


def canonical_json(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def independent_gate(checkpoint):
    if not checkpoint["authenticated"]:
        return "checkpoint_unauthenticated"
    if not checkpoint["final"]:
        return "checkpoint_unfinalized"
    if checkpoint["canonical"] != checkpoint["checkpoint"]:
        return "checkpoint_replaced"
    if (not checkpoint["complete"] or not checkpoint["fromGenesis"] or
            checkpoint.get("firstOmitted") or not checkpoint["method"]):
        return "history_not_exhaustive"
    return None


def independent_screen(event, scope, checkpoint):
    statement = event["statement"]
    for key in ("chainId", "verifier", "account"):
        if statement[key] != scope[key]:
            return "wrong_namespace"
    if event["position"][0] != statement["chainId"]:
        return "chain_mismatch"
    if event["contract"] != scope["contract"]:
        return "wrong_contract"
    if event["identity"] != scope["identity"]:
        return "wrong_identity"
    if event.get("pending"):
        return "position_not_final"
    if event["position"][1] > checkpoint["through"]:
        return "beyond_checkpoint"
    return None


def independent_resolution(state, event):
    time = event["time"]
    if event.get("unavailable") or state.get("bindingsUnavailable"):
        return None, None, "resolution_unavailable"
    if not state["bindings"]:
        return None, None, "no_binding_chain"
    if not state["history"]:
        return None, None, "terminal_history_unverifiable"

    terminal = [record for record in state["terminal"]
                if record["at"] <= time and record["authority"] != "refuted"]
    if any(record["authority"] == "unverifiable" for record in terminal):
        return None, None, "terminal_authority_unverifiable"

    admitted = []
    held = False
    recovery_reason = None
    lift_records = []
    for binding in state["bindings"]:
        if binding["A"] > time:
            continue
        if not binding.get("final", True):
            return None, None, "anchor_not_final"
        if binding.get("held"):
            held = True
            continue
        prior = admitted[-1] if admitted else None
        if (binding["prev"] != (prior["id"] if prior else None) or
                binding["B"] < binding["A"] or
                (prior and (binding["A"] <= prior["A"] or binding["B"] < prior["B"])) or
                (binding.get("R", time + 1) <= time and binding.get("R", time + 1) < binding["B"])):
            return None, None, "malformed_chain"
        if prior:
            relevant = [record for record in terminal
                        if record["at"] <= binding["A"]]
            if any(record["type"] != "incident" for record in relevant):
                continue
            incident = max([record["at"] for record in relevant] or [-1])
            if incident > max((mark for mark, _ in lift_records), default=-1):
                recovery = binding.get("recovery")
                if not recovery or not recovery["route"] or not recovery["commit"]:
                    recovery_reason = "refused_evidence"
                    continue
                if not incident < recovery["at"] < binding["A"]:
                    recovery_reason = "refused_order"
                    continue
                if (recovery["epoch"] != recovery["current"] or
                        recovery["epoch"] <= recovery["consumed"]):
                    recovery_reason = "refused_epoch"
                    continue
                if binding["key"] == prior["key"]:
                    recovery_reason = "refused_predecessor_key"
                    continue
                recovery_reason = "admitted"
                lift_records.append((incident, binding))
        admitted.append(binding)

    if any(record["type"] == "owner" for record in terminal):
        return "authority_revoked", None, "terminal_owner"
    if any(record["type"] != "incident" for record in terminal):
        return None, None, "terminal_subtype_unknown"

    active = [binding for binding in admitted if binding["B"] <= time]
    # A recovery lifts its incident only once that concrete successor is
    # active at the event time. Admission and activation are distinct.
    lifted = max((incident for incident, successor in lift_records
                  if successor["B"] <= time), default=-1)
    if any(record["at"] > lifted for record in terminal):
        return "authority_revoked", None, "incident_unlifted"
    if held:
        return None, None, "rotation_ownership_unverifiable"
    if not active:
        return "pre_baseline", None, "before_activation"
    binding = active[-1]
    if binding.get("R", time + 1) <= time:
        return "authority_revoked", None, "revoked_at_anchor"
    return "in_force", binding, None


def independent_announcement(state, crypto_by_event):
    block_reason = independent_gate(state["checkpoint"])
    records = {}
    for event in state["events"]:
        position = tuple(event["position"])
        if position in records and records[position] != event:
            block_reason = "inconsistent_positions"
        records[position] = event

    seen = set()
    rows = []
    unknown = []
    wins = []
    for event in state["events"]:
        position = tuple(event["position"])
        reason = "position_conflict" if block_reason == "inconsistent_positions" else block_reason
        if not reason:
            reason = independent_screen(event, state["scope"], state["checkpoint"])
        if not reason and position in seen:
            reason = "duplicate_copy"
        seen.add(position)
        resolution = None
        binding = None
        eligible = False
        if not reason:
            resolution, binding, reason = independent_resolution(state, event)
            if resolution == "in_force":
                if event["signature"] is None:
                    reason = "companion_missing"
                elif crypto_by_event.get(event["id"], False):
                    eligible = True
                    reason = "valid_companion"
                else:
                    reason = "invalid_companion"
            elif resolution is None:
                unknown.append(position)
        elif reason == "position_not_final":
            unknown.append(None)
        rows.append({
            "event": event["id"], "position": list(position),
            "binding": binding and binding["id"], "state": resolution,
            "reason": reason, "eligible": eligible,
        })
        if eligible:
            wins.append(event)
    choice = min(wins, key=lambda event: tuple(event["position"][1:])) if wins else None
    reason = block_reason or ("earliest_eligible" if choice else "none_eligible")
    if choice and any(position is None or position[1:] < tuple(choice["position"][1:])
                      for position in unknown):
        choice = None
        reason = "OPEN_DECISION"
    return {
        "decision": "ANNOUNCED" if choice else "UNANNOUNCED",
        "selected": choice and choice["id"],
        "key0": choice and choice["statement"]["key0"],
        "reason": reason,
        "events": rows,
    }


def independent_signing(state):
    local = {}
    ledger = {}
    tag = "A"
    index = 0
    generation = 0
    fresh = True
    message = "call"
    cache = None
    retry = False
    race = False
    weak = None
    backup = None
    for operation in state["steps"]:
        pair = (tag, index)
        if operation in ("reserve", "race"):
            if not fresh or pair in ledger:
                return {"decision": "PRECONDITION_FAILURE"}
            ledger[pair] = message
            local[pair] = message
            race = operation == "race"
        elif operation == "snapshot":
            backup = (tag, index, generation, dict(local))
        elif operation == "cache":
            cache = (tag, index, message, "fixed-response")
        elif operation == "lose_bytes":
            cache = None
        elif operation in ("lose_delivery", "retry"):
            retry = retry or operation == "retry"
        elif operation in ("change_fee", "different_digest"):
            message = "replaced"
        elif operation == "original":
            message = "call"
        elif operation in ("stale", "no_record", "slot_unknown", "slot_dropped"):
            fresh = False
        elif operation in ("old_backup", "clone", "restore"):
            if operation == "restore" and backup:
                tag, index, generation, local = backup
            else:
                local = {}
            weak = (tag, index) not in local if ledger else None
            fresh = False
        elif operation == "rotateB":
            tag, index, generation = "B", 1, generation + 1
        elif operation == "returnA":
            tag, index, generation = "A", 0, generation + 1
            weak = True
        elif operation == "next_index":
            index += 1
        else:
            return {"decision": "PRECONDITION_FAILURE"}
    pair = (tag, index)
    if not fresh:
        decision = "HOLD_STALE"
    elif race:
        decision = "ONE_RESERVATION"
    elif pair not in ledger:
        decision = "READY_TO_RESERVE"
    elif ledger[pair] != message:
        decision = "HOLD_CHANGED_DIGEST"
    elif retry and cache and cache[:3] == (tag, index, message):
        decision = "RETRANSMIT_IDENTICAL"
    else:
        decision = "HOLD_SPENT"
    return {"decision": decision, "material": tag, "index": index,
            "generation": generation, "spent_pairs": len(ledger),
            "local_only_would_allocate": weak}


def run_actual(rows, model_source=None):
    with tempfile.TemporaryDirectory(prefix="erc8553-targeted-") as tmp:
        root = Path(tmp)
        for name in ("execute.py", "COMPANIONS.json", "verify.mjs"):
            shutil.copyfile(SUPPORT / name, root / name)
        (root / "model.py").write_bytes(model_source if model_source is not None
                                         else (SUPPORT / "model.py").read_bytes())
        shutil.copytree(SUPPORT / "vendor", root / "vendor")
        (root / "CASES.json").write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
        completed = subprocess.run([sys.executable, "-B", "execute.py"], cwd=root,
                                   capture_output=True, text=True, check=False)
        if completed.returncode:
            return {"exit": completed.returncode, "stderr": completed.stderr,
                    "stdout": completed.stdout, "rows": []}
        return {"exit": 0, "rows": json.loads(completed.stdout)["rows"],
                "call_count": json.loads(completed.stdout)["call_count"]}


def actual_crypto(row):
    return {item["event"]: item["valid"] for item in row.get("crypto", [])}


def selected_rows(ids):
    return [row for row in CASES if row["id"] in ids]


def summarize_actual(actual):
    return {row["id"]: {
        "decision": row["actual"].get("decision"),
        "selected": row["actual"].get("selected"),
        "key0": row["actual"].get("key0"),
        "reason": row["actual"].get("reason"),
        "calls": row.get("crypto", []),
        "steps": row.get("steps", []),
    } for row in actual}


def main():
    selected = selected_rows(EVENT_IDS + SIGNING_IDS)
    (ROOT / "TARGETED_CASES.json").write_text(
        json.dumps(selected, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    actual = run_actual(selected)
    if actual["exit"]:
        raise SystemExit(actual)
    by_id = {row["id"]: row for row in actual["rows"]}
    oracle = {}
    mismatches = []
    for row in selected:
        case_id = row["id"]
        state = row["input"]
        if "events" in state:
            expected = independent_announcement(state, actual_crypto(by_id[case_id]))
        else:
            expected = independent_signing(state)
        oracle[case_id] = expected
        observed = by_id[case_id]["actual"]
        for field in ("decision", "selected", "key0", "reason"):
            if observed.get(field) != expected.get(field):
                mismatches.append({"id": case_id, "field": field,
                                   "expected": expected.get(field),
                                   "observed": observed.get(field)})
    out = {
        "scope": "targeted O1-O5 replay against the frozen 146-case model",
        "baseline_case_count": len(CASES),
        "selected_event_cases": EVENT_IDS,
        "selected_signing_cases": SIGNING_IDS,
        "actual": summarize_actual(actual["rows"]),
        "independent_oracle": oracle,
        "mismatches": mismatches,
        "execution": {"exit": actual["exit"], "call_count": actual["call_count"]},
    }
    (ROOT / "TARGETED_REPLAY_RESULTS.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"selected": len(selected), "call_count": actual["call_count"],
                      "mismatches": len(mismatches), "output": "TARGETED_REPLAY_RESULTS.json"}))


if __name__ == "__main__":
    main()
