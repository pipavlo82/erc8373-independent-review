import hashlib
import json
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "SHA256SUMS"
NORMATIVE = "source-snapshots/erc8528/ERCS/erc-8528.md"
LICENSE = "source-snapshots/erc8528/LICENSE.md"
EXPECTED_NORMATIVE_SHA = "deb5ae88c769ec8e015218abdf0a63fca7f294d4fc49907cff8014fd28a88908"
EXPECTED_LICENSE_SHA = "a2010f343487d3f7618affe54f789f5487602331c0a8d03f49e9a7c547cf0499"
_compiled_dir = "_" * 2 + "pycache" + "_" * 2
_compiled_suffix = "." + "pyc"
FORBIDDEN = (
    re.compile(r"[A-Za-z]:\\\\Users\\\\"),
    re.compile(r"[A-Za-z]:\\\\" + "PAVLO" + " " + "HQ" + r"\\\\"),
    re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    re.compile(r"(?i)(?:api[_-]?key|access[_-]?token|refresh[_-]?token|client[_-]?secret)\s*[:=]"),
    re.compile(r"(?i)" + re.escape(_compiled_dir) + "|" + re.escape(_compiled_suffix) + r"$"),
)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def fail(message):
    raise SystemExit("FAIL: " + message)

if not MANIFEST.exists():
    fail("missing SHA256SUMS")

all_files = sorted(p for p in ROOT.rglob("*") if p.is_file())
if any(p.name == "SHA256SUMS" for p in all_files) is False:
    fail("manifest not found in file walk")

manifest_lines = MANIFEST.read_text(encoding="utf-8").splitlines()
manifest_map = {}
for line in manifest_lines:
    if "  " not in line:
        fail("invalid manifest line")
    value, name = line.split("  ", 1)
    if not re.fullmatch(r"[0-9a-f]{64}", value):
        fail("invalid digest in manifest")
    if name in manifest_map:
        fail("duplicate manifest path")
    manifest_map[name] = value

payloads = sorted(
    p.relative_to(ROOT).as_posix()
    for p in all_files
    if p.name != "SHA256SUMS"
)
if sorted(manifest_map) != payloads:
    fail("manifest membership differs from candidate file tree")

for rel in payloads:
    data = (ROOT / Path(rel)).read_bytes()
    if digest(data) != manifest_map[rel]:
        fail("digest mismatch: " + rel)
    if b"\x00" not in data and rel.lower().endswith((".md", ".json", ".py", ".gitattributes")):
        if b"\r" in data:
            fail("CRLF in text file: " + rel)
    for pattern in FORBIDDEN:
        if pattern.search(data.decode("utf-8", errors="replace")):
            fail("privacy or excluded-material pattern in " + rel)
    if rel.lower().endswith((".zip", _compiled_suffix, ".pyo")):
        fail("compiled or nested archive artifact: " + rel)
    if _compiled_dir + "/" in rel:
        fail("compiled-artifact directory: " + rel)
    if rel.lower().endswith(".json"):
        try:
            json.loads(data.decode("utf-8"))
        except Exception as exc:
            fail("invalid JSON in " + rel + ": " + str(exc))

if digest((ROOT / NORMATIVE).read_bytes()) != EXPECTED_NORMATIVE_SHA:
    fail("normative source hash mismatch")
if digest((ROOT / LICENSE).read_bytes()) != EXPECTED_LICENSE_SHA:
    fail("license hash mismatch")

required = {
    "README.md", "ATTRIBUTION.md", "REPRODUCE.md", "SOURCE_PINS.json",
    "ERC8528_SUPPORTING_EVIDENCE_RECORD_EN.md",
    "ERC8528_OBLIGATION_EVIDENCE_MATRIX.json",
    "ERC8528_CROSS_STANDARD_FINDINGS.md",
    "ERC8528_INDEPENDENT_CONVERGENCE.md",
    "ERC8528_EDITORIAL_SUPPORT_STATEMENT.md",
    "ERC8528_MINIMIZED_COUNTEREXAMPLES.json",
    "evidence/OBSERVATIONS.json", "evidence/MUTATION_SUMMARY.json",
    NORMATIVE, LICENSE, ".gitattributes", "verify.py"
}
if not required.issubset(set(payloads)):
    fail("required file missing")

print("OK")
print("payloads", len(payloads))
print("manifest_sha256", digest(MANIFEST.read_bytes()))
print("normative_sha256", digest((ROOT / NORMATIVE).read_bytes()))
print("license_sha256", digest((ROOT / LICENSE).read_bytes()))
