#!/usr/bin/env bash
# Linux / WSL2, Python 3.12, uv >= 0.13.4, Git >= 2.38
set -euo pipefail
export LANG=C.UTF-8 LC_ALL=C.UTF-8 PYTHONNOUSERSITE=1 PYTHONHASHSEED=0 GIT_TERMINAL_PROMPT=0 UV_NO_PROGRESS=1
unset PYTHONPATH PYTHONHOME PYTEST_ADDOPTS
src=$(cd -- "$(dirname -- "$0")" && pwd -P)
to=${1:?Give a new directory for the reproduction}
mkdir -- "$to"
cd "$to"
root=$(pwd -P)
up=96c24f0bf94be8d38c7e116b8fa94e05d41c4e95
pr=9be6f39abe580597c7e369d689a6650de926aaa0
base=fcc2faa420e03a279afd49b439e8cc03d510c324
expected=21948a428d88b060fc35f2fb4a762328997c40e0
git init -q --bare src.git
git --git-dir=src.git -c fetch.recurseSubmodules=false fetch -q --no-tags --depth=7 https://github.com/ethereum/consensus-specs.git "$up:refs/heads/up" "$pr:refs/heads/pr" "$base:refs/heads/base"
for lane in up pr; do git --git-dir=src.git -c core.autocrlf=false worktree add --detach --quiet "$lane" "$lane"; done
git --git-dir=src.git -c core.autocrlf=false worktree add --detach --quiet current-pr "$up"
test "$(git -C up merge-base "$up" "$pr")" = "$base"
tree=$(git -C up merge-tree --write-tree "$up" "$pr")
test "$tree" = "$expected"
git -C current-pr -c core.autocrlf=false restore --staged --worktree --source="$tree" -- .
test "$(git -C current-pr write-tree)" = "$tree"
git -C up diff --no-ext-diff --no-color --full-index "$up" "$tree" | cmp "$src/source/6149.patch" -
mkdir -p logs results vectors
run_lane() (
    lane="$1"; cd "$lane"
    echo "Building $lane"
    uv sync --locked --extra test --python 3.12 > "$root/logs/$lane-build.log" 2>&1
    p=.venv/bin/python
    "$p" -m pysetup.generate_specs --all-forks >> "$root/logs/$lane-build.log" 2>&1
    mapfile -t targets < <("$p" -c 'import json,sys;print(*[c["node"] for c in json.load(open(sys.argv[1])) if sys.argv[2] in ("current-pr",c["source"])],sep=chr(10))' "$src/source/cases.json" "$lane")
    case "$lane" in up) n=2 ;; pr) n=4 ;; current-pr) n=6 ;; esac
    test "${#targets[@]}" -eq "$n"
    for preset in minimal mainnet; do
        echo "Testing $lane $preset"
        "$p" -m pytest -vv -ra --color=no -p no:sugar --preset="$preset" --reftests --reftests-output="$root/vectors/$lane" --junitxml="$root/results/$lane-$preset.xml" "${targets[@]}" > "$root/logs/$lane-$preset.log" 2>&1
        "$p" - "$root/results/$lane-$preset.xml" "$preset" "${targets[@]}" <<'PY'
from xml.etree import ElementTree as ET
import sys
rows = ET.parse(sys.argv[1]).findall(".//testcase")
names = sorted(x.split("::")[1] + "[" + sys.argv[2] + "]" for x in sys.argv[3:])
if sorted(r.get("name") for r in rows) != names or any(r.find(tag) is not None for r in rows for tag in ("skipped","error","failure")):
    raise RuntimeError("Missing, skipped or failing test")
print(sys.argv[2], len(rows), "passed")
PY
    done
    git diff --exit-code --quiet
)
jobs=()
for lane in up pr current-pr; do run_lane "$lane" & jobs+=("$!"); done
rc=0
for pid in "${jobs[@]}"; do wait "$pid" || rc=1; done
if [ "$rc" != 0 ]; then echo "Check $root/logs" >&2; exit 1; fi
current-pr/.venv/bin/python -B "$src/read_states.py" "$root/vectors" "$root/results/state-checks.json"
cmp "$src/results/state-checks.json" "$root/results/state-checks.json"
echo "Reproduced all six cases on both presets, including the original state hashes."
