#!/usr/bin/env python3
"""Independent, model-only oracle for the proposed combined-v1 document rules.

This intentionally does not import or execute Solidity, Foundry, or the repository
reader.  It parses JSON with decoded object-member names and retains numeric-token
types so that string, fraction, exponent, and integer forms are not conflated.
"""
from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class OrderedObject(list):
    pass


@dataclass(frozen=True)
class JsonNumber:
    token: str
    kind: str


def pairs_hook(pairs: list[tuple[str, Any]]) -> OrderedObject:
    return OrderedObject(pairs)


def parse_int(token: str) -> JsonNumber:
    return JsonNumber(token, "integer")


def parse_float(token: str) -> JsonNumber:
    return JsonNumber(token, "fraction-or-exponent")


def parse_constant(token: str) -> Any:
    raise ValueError(f"non-JSON numeric constant {token}")


def has_lone_surrogate(value: Any) -> bool:
    if isinstance(value, str):
        i = 0
        while i < len(value):
            code = ord(value[i])
            if 0xD800 <= code <= 0xDBFF:
                if i + 1 >= len(value) or not (0xDC00 <= ord(value[i + 1]) <= 0xDFFF):
                    return True
                i += 2
                continue
            if 0xDC00 <= code <= 0xDFFF:
                return True
            i += 1
        return False
    if isinstance(value, OrderedObject):
        return any(has_lone_surrogate(k) or has_lone_surrogate(v) for k, v in value)
    if isinstance(value, list):
        return any(has_lone_surrogate(v) for v in value)
    return False


def read(text: str) -> tuple[bool, str]:
    try:
        value = json.loads(
            text,
            object_pairs_hook=pairs_hook,
            parse_int=parse_int,
            parse_float=parse_float,
            parse_constant=parse_constant,
        )
    except (ValueError, json.JSONDecodeError) as exc:
        return False, f"malformed-json:{type(exc).__name__}"
    if not isinstance(value, OrderedObject):
        return False, "root-not-object"
    if has_lone_surrogate(value):
        return False, "lone-surrogate"

    required = {}
    for name, member_value in value:
        if name in {"agentId", "chainId", "validator"}:
            if name in required:
                return False, f"duplicate-root:{name}"
            required[name] = member_value

    for name in ("agentId", "chainId", "validator"):
        if name not in required:
            return False, f"missing:{name}"

    for name in ("agentId", "chainId"):
        item = required[name]
        if not isinstance(item, JsonNumber) or item.kind != "integer":
            return False, f"wrong-type:{name}"
        if not re.fullmatch(r"0|[1-9][0-9]*", item.token):
            return False, f"not-unsigned-integer:{name}"
        if int(item.token) >= 2**256:
            return False, f"out-of-range:{name}"

    validator = required["validator"]
    if not isinstance(validator, str):
        return False, "wrong-type:validator"
    if re.fullmatch(r"0x[0-9A-Fa-f]{40}", validator) is None:
        return False, "invalid-address-form"
    return True, "accepted"


def load_controls(repo: Path) -> list[dict[str, Any]]:
    path = repo / "docs/test-vectors/erc8004-request-binding/combined-v1/combined-v1-controls.json"
    return json.loads(path.read_text(encoding="utf-8"))["controls"]


def main() -> int:
    repo = Path(sys.argv[1])
    results: list[dict[str, Any]] = []
    for control in load_controls(repo):
        text = control["documents"]["doc"]["text"]
        accepted, reason = read(text)
        got = "respond" if accepted else "refuse:parse-failure"
        expected = control["steps"][-1]["expect"]["combined"][0]["decision"]
        results.append({"id": control["id"], "model": got, "expected": expected, "reason": reason, "match": got == expected})

    addr = "0x" + "a" * 40
    fixtures = {
        "valid_exact_20_byte_validator": f'{{"agentId":1,"chainId":31337,"validator":"{addr}"}}',
        "validator_19_bytes": f'{{"agentId":1,"chainId":31337,"validator":"0x{"a" * 38}"}}',
        "validator_21_bytes": f'{{"agentId":1,"chainId":31337,"validator":"0x{"a" * 42}"}}',
        "validator_non_hex": f'{{"agentId":1,"chainId":31337,"validator":"0x{"g" * 40}"}}',
        "validator_uppercase_prefix": f'{{"agentId":1,"chainId":31337,"validator":"0X{"a" * 40}"}}',
        "malformed_json": f'{{"agentId":1,"chainId":31337,"validator":"{addr}"',
        "nested_duplicate_ignored": f'{{"agentId":1,"chainId":31337,"validator":"{addr}","extra":{{"agentId":2,"agentId":3}}}}',
        "escaped_name_once": f'{{"\\u0061gentId":1,"chainId":31337,"validator":"{addr}"}}',
        "decoded_duplicate_name": f'{{"agentId":1,"\\u0061gentId":2,"chainId":31337,"validator":"{addr}"}}',
        "agent_id_string": f'{{"agentId":"1","chainId":31337,"validator":"{addr}"}}',
        "agent_id_fraction": f'{{"agentId":1.0,"chainId":31337,"validator":"{addr}"}}',
        "agent_id_exponent": f'{{"agentId":1e0,"chainId":31337,"validator":"{addr}"}}',
        "agent_id_negative": f'{{"agentId":-1,"chainId":31337,"validator":"{addr}"}}',
        "trailing_garbage": f'{{"agentId":1,"chainId":31337,"validator":"{addr}"}}x',
    }
    boundary_results = []
    for fixture_id, text in fixtures.items():
        accepted, reason = read(text)
        boundary_results.append({"id": fixture_id, "result": "ACCEPT" if accepted else "REJECT", "reason": reason, "text": text})

    print(json.dumps({"controls": results, "all_control_matches": all(r["match"] for r in results), "boundary_controls": boundary_results}, indent=2, ensure_ascii=True))
    return 0 if all(r["match"] for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
