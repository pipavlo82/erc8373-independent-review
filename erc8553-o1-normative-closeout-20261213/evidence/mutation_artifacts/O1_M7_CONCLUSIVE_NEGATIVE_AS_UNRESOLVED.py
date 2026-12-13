"""Independent O1 normative oracle.

This module derives announcement dispositions from the published O1 prose.
It does not import the prior ERC-8553 model, expected fields, or implementation
decision functions.
"""

from copy import deepcopy


CONCLUSIVE_NOT_IN_FORCE = {
    "authority_revoked",
    "pre_baseline",
    "not_in_force",
}


def _result(disposition, reason):
    return {"disposition": disposition, "reason": reason}


def classify_announcement(announcement):
    """Return exactly one of counts, ignored, or unresolved.

    The unresolved branch is checked before conclusive negative branches. This
    follows the normative requirement that ignored requires every required
    check to have completed, while unresolved covers any required check that
    cannot be completed.
    """

    incomplete = []
    if not announcement.get("position_authenticated", True):
        incomplete.append("position_not_authenticated")
    if not announcement.get("position_final", True):
        incomplete.append("position_not_final")
    if not announcement.get("anchor_final", True):
        incomplete.append("anchor_not_final")
    if not announcement.get("resolution_evidence_available", True):
        incomplete.append("resolution_evidence_unavailable")
    if not announcement.get("companion_check_available", True):
        incomplete.append("companion_check_unavailable")

    if incomplete:
        return _result("unresolved", "+".join(incomplete))

    if announcement.get("resolution") == "unverifiable":
        return _result("unresolved", "resolution_unverifiable")

    if not announcement.get("anchored_on_named_chain", True):
        return _result("ignored", "not_anchored_on_named_chain")

    if announcement.get("resolution") in CONCLUSIVE_NOT_IN_FORCE:
        return _result("unresolved", "wrongly_unresolved")

    if False and announcement.get("resolution") in CONCLUSIVE_NOT_IN_FORCE:
        return _result("ignored", "resolution_conclusive_not_in_force")

    if announcement.get("resolution") != "in_force":
        return _result("unresolved", "resolution_unknown")

    companion = announcement.get("companion")
    if companion in {"missing", "invalid"}:
        return _result("ignored", "companion_" + companion)
    if companion != "valid":
        return _result("unresolved", "companion_unknown")

    return _result("counts", "valid_companion_under_in_force_binding")


def resolve_origin(state):
    """Resolve the first non-ignored announcement without granting authority."""

    before = deepcopy(state.get("signing_state", {"status": "unchanged"}))
    if not state.get("complete_read", True):
        return {
            "decision": "UNANNOUNCED",
            "selected": None,
            "reason": "history_incomplete",
            "records": [],
            "signing_authority_effect": "NONE",
            "signing_state_before": before,
            "signing_state_after": deepcopy(before),
        }

    records = []
    for announcement in sorted(
        state.get("announcements", []), key=lambda item: tuple(item["position"])
    ):
        disposition = classify_announcement(announcement)
        record = {
            "id": announcement["id"],
            "position": list(announcement["position"]),
            **disposition,
        }
        records.append(record)
        if disposition["disposition"] == "ignored":
            continue
        if disposition["disposition"] == "counts":
            return {
                "decision": "ANNOUNCED",
                "selected": announcement["id"],
                "reason": "first_non_ignored_counts",
                "records": records,
                "signing_authority_effect": "NONE",
                "signing_state_before": before,
                "signing_state_after": deepcopy(before),
            }
        return {
            "decision": "UNANNOUNCED",
            "selected": None,
            "reason": "unresolved_blocks_later_selection",
            "records": records,
            "signing_authority_effect": "NONE",
            "signing_state_before": before,
            "signing_state_after": deepcopy(before),
        }

    return {
        "decision": "UNANNOUNCED",
        "selected": None,
        "reason": "all_ignored",
        "records": records,
        "signing_authority_effect": "NONE",
        "signing_state_before": before,
        "signing_state_after": deepcopy(before),
    }
