"""Compile the two exact upstream Solidity source files in a temporary Foundry project."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
HEX = re.compile(r"0x[0-9a-fA-F]+$")


def require(item, desc):
    if not item:
        raise ValueError(desc)


def load(p):
    return json.loads(p.read_bytes())


def solidity_value(name, x):
    if name in ("verdict", "independence"):
        return "I." + name.capitalize() + "(" + str(x) + ")"
    if name == "escalationURI":
        require(x in ("","https://review.example.org/case/job-437"), "unexpected URI")
        return json.dumps(x)
    if type(x) is int:
        return str(x)
    require(HEX.fullmatch(x) and len(x) in (42, 66), "invalid hex")
    return "address(bytes20(hex\"" + x[2:] + "\"))" if len(x) == 42 else x


def fixtures(ver, source):
    env = load(HERE / "pair" / (ver + ".json"))["receipt"]
    policy = load(HERE / "pair/policy.json")
    rows = source["vectors"]
    lines = ["// SPDX-License-Identifier: CC0-1.0", "pragma solidity 0.8.24;",
             'import {IVerifiableAbstention as I} from "./IVerifiableAbstention.sol";',
             "abstract contract Fixtures {"]
    def fun(name, typename, expr):
        lines.append(f"function {name}() internal pure returns ({typename}) " +
                     "{ return " + expr + "; }")

    def message(name, r):
        fields = ", ".join(k+": "+solidity_value(k, v) for k, v in r.items())
        fun(name, "I.VerdictReceipt memory", "I.VerdictReceipt({"+fields+"})")

    require(rows[0]["id"] == "V01" and env["message"] == dict(
        rows[0]["receipt"], evaluator=policy["binding"]["evaluator"]), "unexpected template")
    message("fixedPass", env["message"])
    require(re.fullmatch(r"0x[0-9a-f]{130}", env["signature"]), "signature length")
    fun("fixedSignature", "bytes memory", 'hex"'+env["signature"][2:]+'"')
    fun("domainAddress", "address", solidity_value("", source["domain"]["verifyingContract"]))
    fun("separator", "bytes32", solidity_value("", source["eip712"]["domainSeparator"]))
    saved = load(HERE / "pair/results.json")["pairs"][ver]
    fun("fixedDigest", "bytes32", solidity_value("", saved["A"]["receipt_digest"]))
    # All unsigned source digests are checked on the actual pinned contract.
    lines.append("function checkAll(I deployed) internal view {")
    for row in rows:
        fields = ", ".join(k+": "+solidity_value(k, v) for k, v in row["receipt"].items())
        dg = solidity_value("", row["expected"]["digest"])
        lines.append("require(deployed.verdictDigest(I.VerdictReceipt({"+fields+"})) == "+dg+");")
    lines.append("}")
    if ver == "v2":
        original, other = rows[0], rows[10]
        require(other["id"] == "V11" and
                other["expected"]["pairedReceipt"]["receipt"] == original["receipt"], "V11 pair")
        changes = {k for k, x in original["receipt"].items() if other["receipt"][k] != x}
        require(changes == {"verdict","reasonCode","criteriaHash"}, "V11 delta")
        for label, row in (("originalPass", original), ("other", other)):
            message("otherCriteria" if label == "other" else label, row["receipt"])
            fun(label+"Digest", "bytes32", solidity_value("", row["expected"]["digest"]))
    return "\n".join(lines + ["}", ""])


def run(path, compiler):
    blob = path.read_bytes()
    audit = [load(HERE/"pair"/("audit-"+ver+".json")) for ver in ("v1","v2")]
    pin = next((a for a in audit if len(blob) == a["zip_bytes"] and
                hashlib.sha256(blob).hexdigest() == a["zip_sha256"]), None)
    require(pin, "expected exactly one original pinned archive")
    version = pin["version"]
    forge = shutil.which("forge")
    require(forge, "put forge 1.7.1 on PATH")
    compiler = str(compiler.resolve())
    require("0.8.24+commit.e11b9ed9" in subprocess.check_output([compiler,"--version"],text=True),
            "need a native Solidity 0.8.24 compiler")
    with tempfile.TemporaryDirectory(prefix="abstention-local-") as td:
        work = Path(td)
        (work/"src").mkdir()
        (work/"test").mkdir()
        cfg = ('[profile.default]\noptimizer = true\noptimizer_runs = 200\n'
               'evm_version = "cancun"\nlibs = []\nffi = false\n'
               'fs_permissions = []\n')
        (work/"foundry.toml").write_bytes(cfg.encode())
        with ZipFile(io.BytesIO(blob)) as z:
            files = {filename.split("/",1)[1]:z.read(filename) for filename in z.namelist()}
        hashes = {}
        for name in ("ReferenceVerdictRegistry.sol", "IVerifiableAbstention.sol"):
            data = files["contracts/"+name]
            (work/"src"/name).write_bytes(data)
            hashes[name] = hashlib.sha256(data).hexdigest()
        data = json.loads(files["test-vectors/verdict-vectors.json"])
        (work/"src/Fixtures.sol").write_bytes(fixtures(version, data).encode())
        test = (HERE/"evm/Registry.t.sol").read_text("utf-8")
        extra = (HERE/"evm/v2.sol.inc").read_text("utf-8") if version == "v2" else ""
        (work/"test/Registry.t.sol").write_bytes(test.replace("// VERSION_TWO",extra).encode())
        env = {k:v for k,v in os.environ.items() if not k.startswith(("FOUNDRY_", "DAPP_", "ETH_"))}
        args = [forge, "test", "--root", td, "--offline", "--use", compiler, "--color", "never"]
        r = subprocess.run(args, cwd=td, env=env, capture_output=True, text=True, timeout=120)
        if r.returncode:
            raise RuntimeError((r.stdout + r.stderr).replace(td,"TEMP")[:3200])
        names = sorted(re.findall(r"\[PASS\] (test[A-Za-z0-9_]+)\(",r.stdout))
        seen = sorted(re.findall(r"function (test[A-Za-z0-9_]+)\(",test.replace("// VERSION_TWO",extra)))
        require(names and names == seen, "missing test results")
        return {"version":version,"sourceFiles":hashes, "zipSha256":pin["zip_sha256"],
                "tests":names,"solc":"0.8.24+commit.e11b9ed9","evm":"cancun",
                "forge":subprocess.check_output([forge,"--version"],text=True).splitlines()[0]}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("archive", type=Path)
    p.add_argument("solc", type=Path)
    p.add_argument("--print-only", action="store_true")
    a = p.parse_args()
    result = run(a.archive, a.solc)
    print(json.dumps(result,indent=2,sort_keys=True))
    if not a.print_only:
        require(result == load(HERE/"results"/("registry-"+result["version"]+".json")), "registry replay changed")
