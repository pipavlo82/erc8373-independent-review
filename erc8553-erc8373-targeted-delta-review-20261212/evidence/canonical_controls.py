from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def jcs(value):
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if value == 0:
            return "0"
        if value.is_integer():
            return str(int(value))
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if isinstance(value, list):
        return "[" + ",".join(jcs(item) for item in value) + "]"
    if isinstance(value, dict):
        return "{" + ",".join(
            jcs(key) + ":" + jcs(value[key]) for key in sorted(value)
        ) + "}"
    raise TypeError(type(value).__name__)


class DuplicateKey(ValueError):
    pass


def no_duplicates(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise DuplicateKey(key)
        obj[key] = value
    return obj


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def address_ok(value):
    return bool(re.fullmatch(r"0x[0-9a-f]{40}", value))


def main():
    base = {
        "account": "0x000000000000000000000000000000000000000c",
        "chainId": 31337,
        "key0": "0x015d4aaed536db991f157e008c4d104d80601d630d0c20b6fa3defb7073e42ae",
        "schema": "chained_wots.v1",
        "verifier": "0x000000000000000000000000000000000000000b",
    }
    escaped = '{"\\u0061ccount":"0x000000000000000000000000000000000000000c","chainId":31337,"key0":"0x015d4aaed536db991f157e008c4d104d80601d630d0c20b6fa3defb7073e42ae","schema":"chained_wots.v1","verifier":"0x000000000000000000000000000000000000000b"}'
    nested = dict(base, metadata={"z": 1, "a": "line\\nquote\\\""})
    controls = {
        "minimal": {"json": jcs(base)},
        "escaped_names": {"json": jcs(json.loads(escaped)), "same_as_minimal": jcs(json.loads(escaped)) == jcs(base)},
        "nested_fields": {"json": jcs(nested), "canonicalization": "COMPUTED", "normative_schema_acceptance": "NOT_ESTABLISHED"},
        "numeric_1_vs_1_0": {"same_canonical_number": jcs({"n": 1}) == jcs({"n": 1.0})},
        "malformed_json": {},
        "duplicate_names": {},
        "address_boundaries": {
            value: address_ok(value) for value in [
                "0x000000000000000000000000000000000000000b",
                "0X000000000000000000000000000000000000000b",
                "0x00000000000000000000000000000000000000B",
                "0x00000000000000000000000000000000000000",
                "0x000000000000000000000000000000000000000bb",
            ]
        },
    }
    try:
        json.loads('{"account":1,"account":2}', object_pairs_hook=no_duplicates)
    except DuplicateKey as exc:
        controls["duplicate_names"] = {"status": "REJECT", "key": str(exc)}
    else:
        controls["duplicate_names"] = {"status": "ACCEPT_UNEXPECTED"}
    try:
        json.loads('{"account":', object_pairs_hook=no_duplicates)
    except json.JSONDecodeError:
        controls["malformed_json"] = {"status": "REJECT"}
    else:
        controls["malformed_json"] = {"status": "ACCEPT_UNEXPECTED"}

    node = subprocess.run(["node", str(ROOT / "canonical_controls.mjs")],
                          capture_output=True, text=True, check=False)
    node_result = json.loads(node.stdout) if node.returncode == 0 else {
        "exit": node.returncode, "stderr": node.stderr,
    }
    out = {
        "python": {
            "jcs_implementation_scope": "fixture-limited recursive encoder; not a general RFC 8785 library",
            "minimal_utf8_sha256": digest(controls["minimal"]["json"]),
            "canonical_bytes_hex": controls["minimal"]["json"].encode("utf-8").hex(),
            "controls": controls,
        },
        "node": node_result,
        "cross_language": {
            "minimal_bytes_equal": controls["minimal"]["json"] == node_result.get("canonical_json"),
            "minimal_digest_equal": digest(controls["minimal"]["json"]) == node_result.get("sha256"),
        },
        "claims": {
            "canonical_encoding_fixture": "VERIFIED_SCOPED",
            "full_profile_schema_acceptance": "NOT_ESTABLISHED",
            "authenticated_history_completeness": "NOT_ESTABLISHED",
        },
    }
    (ROOT / "CANONICAL_CONTROLS.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out["cross_language"]))


if __name__ == "__main__":
    main()
