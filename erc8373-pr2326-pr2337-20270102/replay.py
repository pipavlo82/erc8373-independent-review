"""Reproduce the ERC-8373 review from its pinned archive, using a temporary directory."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
ZIP = HERE / "ERC8373-2326-2337-20270102.zip"
DIGEST = "92eeb58b8c13e6ef414a823009ebeb3e4b2e8aa41a74b07761830ce5626fadfa"


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def read(path):
    return json.loads(path.read_bytes())


def extract(folder):
    with ZIP.open("rb") as stream:
        require(hashlib.sha256(stream.read()).hexdigest() == DIGEST, "Unexpected ZIP digest")
        stream.seek(0)
        with zipfile.ZipFile(stream) as archive:
            names = archive.namelist()
            sums = archive.read("SHA256SUMS").decode().splitlines()
            files = {line[66:]: line[:64] for line in sums}
            require(len(names) == len(set(names)) == 394, "Unexpected ZIP inventory")
            require(len(files) == len(sums) == 393, "Unexpected manifest size")
            require(set(names) == set(files) | {"SHA256SUMS"}, "Archive members differ")
            for name, digest in files.items():
                path = (folder / name).resolve()
                require(path.is_relative_to(folder), "Unexpected path")
                data = archive.read(name)
                require(hashlib.sha256(data).hexdigest() == digest, "Bad member: " + name)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
    pins = read(folder / "pins.json")
    for label in ("master", "p2326", "p2337", "m2337", "joint", "b2337"):
        for name, oid in pins[label]["files"].items():
            data = (folder / "inputs" / label / name).read_bytes()
            header = b"blob %d\0" % len(data)
            require(hashlib.sha1(header + data).hexdigest() == oid, "Git blob differs: " + name)
    for file in (HERE / "results").iterdir():
        if file.is_file() and (folder / "evidence" / file.name).is_file():
            require(file.read_bytes() == (folder / "evidence" / file.name).read_bytes(),
                    "Displayed result differs from archive: " + file.name)
    print("Checked ZIP, 393 files, pinned inputs and displayed evidence.", flush=True)


def configure(folder, opts):
    # Only the temporary runner gets machine-specific executable paths.
    forge = opts.forge or shutil.which("forge") or Path.home() / ".foundry/bin/forge"
    if os.name == "nt":
        svm = Path(os.environ["APPDATA"]) / "svm"
        if not Path(forge).is_file():
            forge = Path(forge).with_suffix(".exe")
    else:
        svm = Path.home() / ".local/share/svm"
    solc = opts.solc or svm / "0.8.30/solc-0.8.30"
    forge, solc = [Path(p).expanduser().resolve() for p in (forge, solc)]
    for tool, version in ((forge, "1.7.1"), (solc, "0.8.30+commit.73712a01")):
        require(tool.is_file(), f"Missing {tool}. Supply --forge and --solc paths.")
        message = subprocess.check_output([str(tool), "--version"], text=True)
        require(version in message, f"Expected {version} for {tool}")
    path = folder / "run_tests.py"
    source = path.read_text(encoding="utf-8")
    changes = {
        "forge=Path.home()/'.foundry/bin/forge.exe'": f"forge=Path({str(forge)!r})",
        "solc=Path(os.environ['APPDATA'])/'svm/0.8.30/solc-0.8.30'": f"solc=Path({str(solc)!r})",
        "'--use','0.8.30'": "'--use',str(solc)",
    }
    for before, after in changes.items():
        require(source.count(before) == 1, "Unexpected runner layout")
        source = source.replace(before, after)
    path.write_text(source, encoding="utf-8", newline="\n")


def replay(opts, folder):
    extract(folder)
    env = {k: v for k, v in os.environ.items() if k not in ("PYTHONOPTIMIZE", "PYTHONPATH")}
    # The original helper resolves a Windows path on import, even for Python-only checks.
    env.setdefault("APPDATA", str(folder))
    scripts = ["check_annotations.py"]
    checked = ["annotation_comparison", "python_results"]
    if opts.solidity:
        configure(folder, opts)
        scripts += ["run_tests.py", "check_solidity.py", "check_boundaries.py"]
        checked += ["solidity_annotations", "abi_delta"]
    for script in scripts:
        subprocess.run([sys.executable, "-B", "-X", "utf8", script],
                       cwd=folder, env=env, check=True)
    if opts.solidity:
        counts = {"master": 33, "p2337": 33, "m2337": 33, "joint": 61, "p2326": 61, "boundary": 1}
        for label, count in counts.items():
            log = (folder / "logs" / f"{label}.txt").read_text(encoding="utf-8")
            require(re.search(rf"(?<!\d){count} tests? passed, 0 failed, 0 skipped", log),
                    "Unexpected test count: " + label)
        print("The old-file control must fail on exactly 0, 1, 4, 5, 19, 20.")
    for item in checked:
        filename = item + ".json"
        require(read(folder / "logs" / filename) == read(folder / "evidence" / filename),
                "Result differs: " + filename)
    print("Reproduced " + ", ".join(checked) + ".")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--solidity", action="store_true", help="also run the offline Forge tests")
    parser.add_argument("--forge", type=Path, help="path to Forge 1.7.1")
    parser.add_argument("--solc", type=Path, help="path to solc 0.8.30")
    options = parser.parse_args()
    require(sys.version_info >= (3, 10) and __debug__, "Use Python 3.10+ with assertions enabled")
    with tempfile.TemporaryDirectory(prefix="erc8373-") as tmp:
        replay(options, Path(tmp).resolve())
