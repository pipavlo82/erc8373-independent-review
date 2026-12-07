"""Verify the publication, nested audits and immutable evidence ZIPs."""

from hashlib import sha256
from pathlib import Path
import re
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parent
V2 = "ERC8547_PHASE4_CORPUS_CORRECTION_V2_LOCAL.zip"
COMPARATIVE = "ERC8547_PHASE4_MERLINI_COMPARATIVE_REPLAY_LOCAL.zip"
ZIP_PINS = {
    V2: ("6fadb66e39ccde8bdbd815692f5fb5d7d673abd4391cc356ea7d7e989cb3f7cf", 814),
    COMPARATIVE: ("3ca491e0dfa9a13ff319c1e5435c59c762540e2727ddc4be98b92290ad9dde45", 72),
}
ORIGINAL_AUDIT = "corpus-audit-followup-0c054d7"
FINAL_AUDIT = "phase4-final-prepublication-audit"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def hash_bytes(data):
    return sha256(data).hexdigest()


def validate(label, names, read):
    files = set(names)
    require(len(files) == len(names), f"{label}: duplicate files")
    require("SHA256SUMS" in files, f"{label}: SHA256SUMS missing")
    recorded = {}
    for line in read("SHA256SUMS").decode("utf-8").splitlines():
        digest, name = line.split("  ", 1)
        require(re.fullmatch(r"[0-9a-f]{64}", digest) and name,
                f"{label}: malformed manifest line")
        require(name not in recorded, f"{label}: duplicate manifest entry {name}")
        recorded[name] = digest
    require(set(recorded) == files - {"SHA256SUMS"}, f"{label}: manifest coverage differs")
    for name, expected in recorded.items():
        require(hash_bytes(read(name)) == expected, f"{label}: SHA-256 mismatch for {name}")
    print(f"{label}: exact {len(recorded)} payload hashes")
    return len(recorded)


def verify_directory(directory):
    paths = [item.relative_to(directory).as_posix() for item in directory.rglob("*") if item.is_file()]
    return validate(directory.name, paths, lambda name: (directory / name).read_bytes())


def main():
    verify_directory(ROOT)
    require(verify_directory(ROOT / ORIGINAL_AUDIT) == 10, "Original audit payload count")
    require(verify_directory(ROOT / FINAL_AUDIT) == 68, "Final audit payload count")
    for name, (digest, count) in ZIP_PINS.items():
        path = ROOT / name
        require(hash_bytes(path.read_bytes()) == digest, f"{name}: unexpected archive bytes")
        with ZipFile(path) as archive:
            require(archive.testzip() is None, f"{name}: CRC failure")
            paths = [entry.filename for entry in archive.infolist() if not entry.is_dir()]
            require(validate(name, paths, archive.read) == count, f"{name}: payload count differs")
        print(f"{name}: pinned archive SHA-256 and CRC passed")
    matrix = (ROOT / "ASSERTION_MATRIX.json").read_bytes()
    with ZipFile(ROOT / V2) as archive:
        require(matrix == archive.read("complete-run/ASSERTION_MATRIX.json"), "Standalone assertion matrix differs")
    with ZipFile(ROOT / COMPARATIVE) as archive:
        require(matrix == archive.read("inputs/independent-v2/complete-run/ASSERTION_MATRIX.json"),
                "Comparative copy of the independent assertion matrix differs")
    reconcile = (ROOT / "MUTATION_RECONCILIATION.json").read_bytes()
    require(reconcile == (ROOT / FINAL_AUDIT / "evidence/MUTATION_RECONCILIATION.json").read_bytes(),
            "Standalone mutation reconciliation differs")
    print("Standalone matrices match their frozen evidence copies")


if __name__ == "__main__":
    main()
