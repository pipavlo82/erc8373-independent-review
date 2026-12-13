"""Targeted O1 controls with independently authored expectations."""

import importlib.util
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("o1_oracle", HERE / "o1_oracle.py")
oracle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(oracle)


def announcement(identifier, block, **overrides):
    value = {
        "id": identifier,
        "position": [1, block, 0, 0],
        "position_authenticated": True,
        "position_final": True,
        "anchor_final": True,
        "anchored_on_named_chain": True,
        "resolution_evidence_available": True,
        "companion_check_available": True,
        "resolution": "in_force",
        "companion": "valid",
    }
    value.update(overrides)
    return value


def state(*announcements, complete_read=True):
    return {
        "complete_read": complete_read,
        "announcements": list(announcements),
        "signing_state": {"status": "unchanged", "current_index": 4},
    }


CASES = [
    {
        "id": "counts_exclusive",
        "input": state(announcement("a", 10)),
        "expected": {"decision": "ANNOUNCED", "selected": "a", "reason": "first_non_ignored_counts", "dispositions": ["counts"]},
    },
    {
        "id": "ignored_exclusive",
        "input": state(announcement("a", 10, companion="invalid")),
        "expected": {"decision": "UNANNOUNCED", "selected": None, "reason": "all_ignored", "dispositions": ["ignored"]},
    },
    {
        "id": "unresolved_exclusive",
        "input": state(announcement("a", 10, resolution="unverifiable")),
        "expected": {"decision": "UNANNOUNCED", "selected": None, "reason": "unresolved_blocks_later_selection", "dispositions": ["unresolved"]},
    },
    {
        "id": "first_non_ignored_counts",
        "input": state(
            announcement("ignored", 10, resolution="pre_baseline"),
            announcement("first_count", 20),
            announcement("later_count", 30),
        ),
        "expected": {"decision": "ANNOUNCED", "selected": "first_count", "reason": "first_non_ignored_counts", "dispositions": ["ignored", "counts"]},
    },
    {
        "id": "earlier_unresolved_blocks_later_counts",
        "input": state(announcement("early", 10, resolution="unverifiable"), announcement("later", 20)),
        "expected": {"decision": "UNANNOUNCED", "selected": None, "reason": "unresolved_blocks_later_selection", "dispositions": ["unresolved"]},
    },
    {
        "id": "earlier_ignored_permits_later_counts",
        "input": state(announcement("early", 10, resolution="authority_revoked"), announcement("later", 20)),
        "expected": {"decision": "ANNOUNCED", "selected": "later", "reason": "first_non_ignored_counts", "dispositions": ["ignored", "counts"]},
    },
    {
        "id": "earlier_counts_remains_selected_despite_later_unresolved",
        "input": state(announcement("early", 10), announcement("later", 20, resolution="unverifiable")),
        "expected": {"decision": "ANNOUNCED", "selected": "early", "reason": "first_non_ignored_counts", "dispositions": ["counts"]},
    },
    {
        "id": "combined_failure_unresolved_precedence",
        "input": state(announcement("combined", 10, resolution="unverifiable", companion="invalid")),
        "expected": {"decision": "UNANNOUNCED", "selected": None, "reason": "unresolved_blocks_later_selection", "dispositions": ["unresolved"]},
    },
    {
        "id": "combined_incomplete_unresolved_precedence",
        "input": state(announcement("combined", 10, resolution="authority_revoked", companion="missing", anchor_final=False)),
        "expected": {"decision": "UNANNOUNCED", "selected": None, "reason": "unresolved_blocks_later_selection", "dispositions": ["unresolved"]},
    },
    {
        "id": "no_predecessor_fallback",
        "input": state(announcement("current", 10, resolution="unverifiable", fallback_resolution="in_force")),
        "expected": {"decision": "UNANNOUNCED", "selected": None, "reason": "unresolved_blocks_later_selection", "dispositions": ["unresolved"]},
    },
    {
        "id": "no_provisional_origin",
        "input": state(announcement("visible_count", 10), complete_read=False),
        "expected": {"decision": "UNANNOUNCED", "selected": None, "reason": "history_incomplete", "dispositions": []},
    },
    {
        "id": "no_signing_authority_derived",
        "input": state(announcement("a", 10, companion="invalid"), announcement("b", 20)),
        "expected": {"decision": "ANNOUNCED", "selected": "b", "reason": "first_non_ignored_counts", "dispositions": ["ignored", "counts"]},
    },
]


def compact(observed):
    return {
        "decision": observed["decision"],
        "selected": observed["selected"],
        "reason": observed["reason"],
        "dispositions": [record["disposition"] for record in observed["records"]],
        "signing_authority_effect": observed["signing_authority_effect"],
        "signing_state_unchanged": observed["signing_state_before"] == observed["signing_state_after"],
    }


def run_cases(resolver=oracle.resolve_origin):
    results = []
    for case in CASES:
        observed = resolver(case["input"])
        got = compact(observed)
        expected = case["expected"]
        checks = {
            "decision": got["decision"] == expected["decision"],
            "selected": got["selected"] == expected["selected"],
            "reason": got["reason"] == expected["reason"],
            "dispositions": got["dispositions"] == expected["dispositions"],
            "signing_authority_effect": got["signing_authority_effect"] == "NONE",
            "signing_state_unchanged": got["signing_state_unchanged"],
        }
        results.append({"id": case["id"], "expected": expected, "observed": got, "checks": checks, "pass": all(checks.values())})
    return results


if __name__ == "__main__":
    results = run_cases()
    disposition_set = sorted({d for result in results for d in result["observed"]["dispositions"]})
    output = {
        "scope": "targeted O1 only",
        "verdicts": {
            "normative_closure": "RESOLVED_SCOPED",
            "model_verification": "TARGETED_SCOPED",
            "implementation_conformance": "NOT_ESTABLISHED",
            "historical_40_plus_42_rerun": False,
            "production": "HOLD",
        },
        "case_count": len(results),
        "results": results,
        "summary": {
            "passed": sum(item["pass"] for item in results),
            "failed": sum(not item["pass"] for item in results),
            "dispositions_observed": disposition_set,
            "exclusive_dispositions": disposition_set == ["counts", "ignored", "unresolved"],
        },
    }
    (HERE / "O1_RESULTS.json").write_text(
        json.dumps(output, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps(output, indent=2, sort_keys=True))
