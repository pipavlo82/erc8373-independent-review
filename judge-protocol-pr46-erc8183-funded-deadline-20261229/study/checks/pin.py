"""Pin test adapters to the four block numbers printed in docs/conformance-matrix.md."""
from pathlib import Path
import sys

base = Path(sys.argv[1]) / "contracts/test/conformance"
old = "vm.createSelectFork(rpc);"
for name, settings in (("Targets.t.sol", ["_chainId() == 5042002 ? uint256(79883189) : uint256(38915708)", "76803285"]), ("BnbChain.t.sol", ["142184146"])):
    path = base / name
    src = path.read_text(encoding="utf-8")
    if src.count(old) != len(settings):
        raise SystemExit("unexpected fixture in " + name)
    for setting in settings:
        src = src.replace(old, "vm.createSelectFork(rpc, " + setting + ");", 1)
    path.write_bytes(src.encode("utf-8"))
