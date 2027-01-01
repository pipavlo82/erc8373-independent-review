"""Read only pinned public inputs. No upstream Python is imported by the reader."""
import argparse
import hashlib
import io
import json
import re
import subprocess
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCES = json.loads((HERE / "sources.json").read_bytes())


def check(cond, where):
    if not cond:
        raise ValueError(where)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes((json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n").encode())


def verify(pin, data):
    check(len(data) == pin["size"] and sha(data) == pin["sha256"], "Bad input " + pin["file"])
    return data


def fetch(folder):
    folder.mkdir(parents=True, exist_ok=True)
    for pin in SOURCES["releases"] + SOURCES["inputs"]:
        dest = folder / pin["file"]
        if dest.exists():
            verify(pin, dest.read_bytes())
            continue
        root = "repos/" + pin["repository"]
        if "asset" in pin:
            path = f'{root}/releases/assets/{pin["asset"]}'
            mime = "application/octet-stream"
        else:
            path = f'{root}/contents/{pin["path"]}?ref={pin["commit"]}'
            mime = "application/vnd.github.raw+json"
        data = subprocess.check_output(["gh", "api", "-H", "Accept: " + mime, path])
        with dest.open("xb") as out:
            out.write(verify(pin, data))


def archive(folder, pin):
    raw = verify(pin, (folder / pin["file"]).read_bytes())
    files = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        prefix = z.namelist()[0].split("/")[0] + "/"
        for info in z.infolist():
            path = info.filename.removeprefix(prefix)
            check(info.filename.startswith(prefix) and path in pin["blobs"] and
                  path not in files and info.file_size <= 1000000, "ZIP entry " + path)
            data = z.read(info)
            obj = b"blob %d\0" % len(data) + data
            check(hashlib.sha1(obj).hexdigest() == pin["blobs"][path], "git object " + path)
            files[path] = data
    check(files.keys() == pin["blobs"].keys(), "Git tree coverage")
    manifest = {}
    for line in files["MANIFEST.sha256"].decode().splitlines():
        h, path = line.split("  ", 1)
        check(re.fullmatch("[0-9a-f]{64}", h) and path not in manifest and
              sha(files[path]) == h, "manifest " + path)
        manifest[path] = h
    check(len(manifest) == pin["manifest"] and set(files) - set(manifest) ==
          {"MANIFEST.sha256", "verification/manifest-check.log"}, "manifest membership")
    doc = json.loads(files[pin["vectors"]])
    check([v["id"] for v in doc["vectors"]] ==
          [f"V{i:02}" for i in range(1, pin["count"] + 1)], "vector IDs")
    return files, doc, dict(commit=pin["commit"], archiveSHA256=sha(raw),
                            gitBlobs=len(files), manifestMatches=len(manifest),
                            vectorsSHA256=sha(files[pin["vectors"]]))


def inputs(folder):
    return [json.loads(verify(p, (folder / p["file"]).read_bytes())) for p in SOURCES["inputs"]]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    if args.fetch:
        fetch(args.folder)
    for p in SOURCES["releases"]:
        print(archive(args.folder, p)[2])
    inputs(args.folder)
