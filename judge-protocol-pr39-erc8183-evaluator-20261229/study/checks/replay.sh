#!/usr/bin/env bash
# Export only the requested Git objects. No checkout is modified.
set -euo pipefail
if (( $# != 3 )); then
  echo 'Usage: bash checks/replay.sh SOURCE_CHECKOUT NEW_OUTPUT_DIR {pr39|master}' >&2
  exit 2
fi
checks=$(cd "$(dirname "$0")" && pwd)
src=$(cd "$1" && pwd)
rev=$3
case "$rev" in
  pr39) pin=36c029632e3239602f1596df384bed2963868a0d; tree=51b2e726ae0ab2a1ca0aa5f8e75aa17d78d80457 ;;
  master) pin=8c1fd8418a6c19785ffaa6fcc0a6a2a77aa9cba4; tree=adeca691cc45613457a7686e146f454d94793e1c ;;
  *) echo "Expected pr39 or master" >&2; exit 2 ;;
esac
libs=${LIB_SOURCE:-$src/contracts/lib}
forge_bin=$(command -v forge)
compiler=$(command -v "${SOLC:-solc}")
test "$(git -C "$src" rev-parse "$pin^{tree}")" = "$tree"
mkdir "$2"
out=$(cd "$2" && pwd)
work=$out/scratch
mkdir "$work" "$out/home"
git -C "$src" archive "$pin" contracts docs/EVALUATOR-PROFILE.md | tar -xf - -C "$work"
printf '%s\n' "$pin" > "$out/commit.txt"
for name in forge-std openzeppelin-contracts openzeppelin-contracts-upgradeable; do
  rel=contracts/lib/$name
  dep=$(git -C "$src" rev-parse "$pin:$rel")
  test "$(git -C "$libs/$name" rev-parse "$dep^{commit}")" = "$dep"
  git -C "$libs/$name" archive "$dep" | tar -xf - -C "$work/$rel"
done
cd "$work"
target=contracts/test/evaluator
original=test/evaluator/EvaluatorProfile.t.sol
suite() {
  local label=$1 expected=$2 code=0
  shift 2
  echo "Running $rev / $label"
  (cd contracts && env -i HOME="$out/home" PATH="$PATH" LANG=C.UTF-8 NO_COLOR=1 \
      "$forge_bin" test --offline --use "$compiler" --threads 4 "$@") >"$out/$label.log" 2>&1 || code=$?
  if (( code != expected )); then
    tail -n 12 "$out/$label.log" >&2
    exit 1
  fi
}
apply_patch_file() {
  git apply --check "$checks/$1"
  git apply "$checks/$1"
}
suite upstream-all 0
suite upstream-profile 0 --match-path "$original" -vv
cp "$checks/ReviewFees.t.sol" "$checks/ReviewDates.t.sol" "$target/"
suite fees-recheck 1 --match-path test/evaluator/ReviewFees.t.sol -vv
suite dates-recheck 0 --match-path test/evaluator/ReviewDates.t.sol --match-test '^test_Record_' -vv
# The full upstream suites must exclude the additional review contracts.
mkdir "$out/fixtures"
mv "$target/ReviewFees.t.sol" "$target/ReviewDates.t.sol" "$out/fixtures/"
apply_patch_file profile-credits.patch
suite all-proposed 0
suite profile-proposed 0 --match-path "$original" -vv
cp "$out/fixtures/"*.t.sol "$target/"
# Without a declared plan the very same 17 observations must still fail.
suite fees-default 1 --match-path test/evaluator/ReviewFees.t.sol -vv
apply_patch_file example-credits.patch
cp "$checks/ReviewPlanControls.t.sol" "$target/"
suite fees-proposed 0 --match-path test/evaluator/ReviewFees.t.sol -vv
suite dates-proposed 0 --match-path test/evaluator/ReviewDates.t.sol --match-test '^test_Record_' -vv
suite controls 0 --match-path test/evaluator/ReviewPlanControls.t.sol --match-test '^test_Plan_' -vv
python3 -IB "$checks/verify.py" "$rev" "$out"
