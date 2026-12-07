"""Emit a full answer for every frozen input, without consulting expectations."""

import json
import sys
from pathlib import Path

from oracle import evaluate


for row in json.loads(Path(sys.argv[1]).read_bytes()):
    print(json.dumps({"id": row["id"], "observed": evaluate(row["category"], row["input"])},
                     sort_keys=True, ensure_ascii=True))
