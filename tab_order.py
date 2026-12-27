"""Record the order the Tab key visits the fields of the open UltraTax screen.

    python tab_order.py --label 1099-int

Click the first field of the screen during the countdown. Only the Tab key is sent, nothing is
typed. The run stops when the focus is back on the first field, leaves UltraTax, or after --max-tabs.
"""
import argparse
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

from spike import records, windows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--process", default="utw26.exe", help="UltraTax process name (default utw26.exe)")
    parser.add_argument("--label", default="screen", help="what is on screen, used in the file name")
    parser.add_argument("--max-tabs", type=int, default=200, help="stop after this many Tab presses")
    parser.add_argument("--delay", type=int, default=5, help="seconds to click the first field (default 5)")
    parser.add_argument("--out", default="dumps", help="output folder (default dumps)")
    args = parser.parse_args()

    pids = windows.process_ids(args.process)
    if not pids:
        print(f"No running process named {args.process}. Running candidates: {windows.ultratax_candidates() or 'none'}")
        return 1
    for left in range(args.delay, 0, -1):
        print(f"Click the first field of the screen... {left}")
        time.sleep(1)

    from pywinauto.keyboard import send_keys

    info = windows.focused_info()
    if info.process_id not in pids:
        print("The focus is not in UltraTax - nothing was pressed.")
        return 1
    steps = [records.info_record(info)]
    stopped = f"reached --max-tabs ({args.max_tabs})"
    for _ in range(args.max_tabs):
        send_keys("{TAB}")
        time.sleep(0.15)
        info = windows.focused_info()
        if info.process_id not in pids:
            stopped = "the focus left UltraTax"
            break
        steps.append(records.info_record(info))
        if len(steps) > 2 and records.same_element(steps[-1], steps[0]):
            stopped = "back on the first field"
            break

    reading = {"read_at": datetime.now().isoformat(timespec="seconds"), "process": args.process,
               "label": args.label, "stopped": stopped, "steps": steps}
    folder = Path(args.out)
    folder.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "-", args.label.lower()).strip("-") or "screen"
    path = folder / f"{datetime.now():%Y%m%d-%H%M%S}-{slug}-tab-order.json"
    path.write_text(json.dumps(reading, indent=1, ensure_ascii=False), encoding="utf-8")
    with_id = sum(1 for step in steps if step["automation_id"])
    print(f"{len(steps)} stops, {with_id} with an AutomationId; stopped: {stopped}. Saved to {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
