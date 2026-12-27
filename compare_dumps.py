"""Compare two readings of the same screen (dump_screen.py or explore.py look): are the field
AutomationIds stable?

    python compare_dumps.py dumps/first.json dumps/second.json
"""
import json
import sys
from pathlib import Path

from spike import records


def _elements(path: str) -> list:
    reading = json.loads(Path(path).read_text(encoding="utf-8"))
    if "elements" in reading:  # a reading saved by explore.py look: one window
        return reading["elements"]
    return [element for window in reading["windows"] for element in window["elements"]]


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    result = records.compare(_elements(sys.argv[1]), _elements(sys.argv[2]))
    print(json.dumps(result, indent=1))
    return 0 if result["stable"] else 1


if __name__ == "__main__":
    sys.exit(main())
