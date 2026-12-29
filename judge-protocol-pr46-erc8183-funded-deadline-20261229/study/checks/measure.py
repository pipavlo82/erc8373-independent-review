"""Keep the minimal result fields needed to recompute the tables. Standard library only."""
import json
import sys
from pathlib import Path

OBSERVER = "test_Review46_recordBothOrders()"


def load_result(path):
    data = json.loads(Path(path).read_bytes())
    result = {}
    for full, suite in data.items():
        name = full.rsplit(":", 1)[-1]
        if name in result:
            raise ValueError("duplicate suite " + name)
        result[name] = {}
        for test, row in suite["test_results"].items():
            if test == OBSERVER:
                if row["status"] != "Success":
                    raise ValueError("observer failed " + name)
                result[name][test] = [line for line in row["decoded_logs"] if line.startswith("ROW46,")]
            else:
                result[name][test] = [row["status"], row.get("reason")]
    return result


def bundle(folder):
    folder = Path(folder)
    return {key: load_result(folder / file) for key, file in (
        ("matrix", "replica-ci.json"), ("orders", "observed.json"),
        ("reference", "observation-ref.json"), ("with_guard", "guarded-ref.json"))}


if __name__ == "__main__":
    src, dest = sys.argv[1:]
    Path(dest).write_bytes((json.dumps(bundle(src), indent=1, sort_keys=True) + "\n").encode())
