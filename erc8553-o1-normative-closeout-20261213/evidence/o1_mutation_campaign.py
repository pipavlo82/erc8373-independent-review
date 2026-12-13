"""Physical O1 mutation campaign against the independent oracle."""

import difflib
import importlib.util
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
SOURCE = HERE / "o1_oracle.py"
ARTIFACTS = HERE / "mutation_artifacts"


MUTATIONS = {
    "O1-M1-UNRESOLVED_AS_IGNORED": {
        "description": "Treat an unresolved record as skippable.",
        "witness": "earlier_unresolved_blocks_later_counts",
        "old": 'if disposition["disposition"] == "ignored":\n            continue',
        "new": 'if disposition["disposition"] in {"ignored", "unresolved"}:\n            continue',
    },
    "O1-M2-DROP_HISTORY_COMPLETENESS_GATE": {
        "description": "Permit provisional selection when the complete read is unavailable.",
        "witness": "no_provisional_origin",
        "old": 'if not state.get("complete_read", True):',
        "new": 'if False and not state.get("complete_read", True):',
    },
    "O1-M3-PREDECESSOR_FALLBACK": {
        "description": "Use a predecessor binding when the current binding is unverifiable.",
        "witness": "no_predecessor_fallback",
        "old": 'if announcement.get("resolution") == "unverifiable":\n        return _result("unresolved", "resolution_unverifiable")',
        "new": 'if announcement.get("resolution") == "unverifiable":\n        if announcement.get("fallback_resolution") == "in_force":\n            return _result("counts", "predecessor_fallback")\n        return _result("unresolved", "resolution_unverifiable")',
    },
    "O1-M4-DISPOSITION_GRANTS_SIGNING": {
        "description": "Derive signing authority from announcement selection.",
        "witness": "no_signing_authority_derived",
        "old": '"signing_authority_effect": "NONE"',
        "new": '"signing_authority_effect": "GRANTED"',
        "replace_all": True,
    },
    "O1-M5-LATE_UNRESOLVED_OVERRIDES_COUNT": {
        "description": "Continue after a counts disposition and allow a later unresolved record to block it.",
        "witness": "earlier_counts_remains_selected_despite_later_unresolved",
        "old": 'if disposition["disposition"] == "counts":\n            return {',
        "new": 'if disposition["disposition"] == "counts" and False:\n            return {',
    },
    "O1-M6-INCOMPLETE_FAILURE_AS_IGNORED": {
        "description": "Classify a record with an incomplete required check as ignored.",
        "witness": "combined_incomplete_unresolved_precedence",
        "old": 'if incomplete:\n        return _result("unresolved", "+".join(incomplete))',
        "new": 'if False and incomplete:\n        return _result("unresolved", "+".join(incomplete))',
    },
    "O1-M7-CONCLUSIVE_NEGATIVE_AS_UNRESOLVED": {
        "description": "Treat a conclusive non-in-force resolution as unresolved.",
        "witness": "earlier_ignored_permits_later_counts",
        "old": 'if announcement.get("resolution") in CONCLUSIVE_NOT_IN_FORCE:',
        "new": 'if announcement.get("resolution") in CONCLUSIVE_NOT_IN_FORCE:\n        return _result("unresolved", "wrongly_unresolved")\n\n    if False and announcement.get("resolution") in CONCLUSIVE_NOT_IN_FORCE:',
    },
}


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    from o1_controls import run_cases

    source = SOURCE.read_text(encoding="utf-8")
    ARTIFACTS.mkdir(exist_ok=True)
    report = {"scope": "targeted O1 physical mutations", "mutations": []}
    for mutation_id, mutation in MUTATIONS.items():
        anchor_count = source.count(mutation["old"])
        if anchor_count != 1 and not mutation.get("replace_all"):
            raise RuntimeError(f"mutation source anchor not unique: {mutation_id}")
        limit = -1 if mutation.get("replace_all") else 1
        mutant_text = source.replace(mutation["old"], mutation["new"], limit)
        stem = mutation_id.replace("-", "_")
        mutant_path = ARTIFACTS / f"{stem}.py"
        diff_path = ARTIFACTS / f"{stem}.patch"
        mutant_path.write_text(mutant_text, encoding="utf-8", newline="\n")
        diff = difflib.unified_diff(
            source.splitlines(keepends=True),
            mutant_text.splitlines(keepends=True),
            fromfile="o1_oracle.py",
            tofile=f"{stem}.py",
        )
        diff_path.write_text("".join(diff), encoding="utf-8", newline="\n")
        try:
            module = load_module(mutant_path, stem)
            results = run_cases(module.resolve_origin)
            mismatches = [item for item in results if not item["pass"]]
            classification = "EQUIVALENT" if not mismatches else "SEMANTIC_KILL"
            crash = None
        except Exception as exc:  # pragma: no cover - retained as an explicit crash class
            results = []
            mismatches = []
            classification = "CRASHED"
            crash = {"type": type(exc).__name__, "message": str(exc)}
        report["mutations"].append(
            {
                "mutation_id": mutation_id,
                "description": mutation["description"],
                "designated_witness": mutation["witness"],
                "source_diff": str(diff_path.relative_to(HERE)).replace("\\", "/"),
                "mutant_source": str(mutant_path.relative_to(HERE)).replace("\\", "/"),
                "classification": classification,
                "mismatch_case_ids": [item["id"] for item in mismatches],
                "crash": crash,
            }
        )
    report["summary"] = {
        category: sum(item["classification"] == category for item in report["mutations"])
        for category in ["SEMANTIC_KILL", "DIAGNOSTIC_ONLY", "EQUIVALENT", "CRASHED", "SURVIVED", "NOT_RUN"]
    }
    output = HERE / "MUTATION_REPORT.json"
    output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
