"""Apply one timing rule to a scratch copy of the PR 2439 reference fixture."""
from pathlib import Path
import sys

path = Path(sys.argv[1]) / "contracts/test/conformance/reference/AgenticCommercePR2439.sol"
source = path.read_text(encoding='utf-8')
before = "if (job.status == JobStatus.Submitted && block.timestamp >= job.expiredAt) revert WrongStatus();"
after = "if (block.timestamp >= job.expiredAt) revert WrongStatus();"
if source.count(before) != 1:
    raise SystemExit("Expected exactly one conditional in the pinned reference")
path.write_bytes(source.replace(before,after).encode('utf-8'))
