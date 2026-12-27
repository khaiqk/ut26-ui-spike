"""Read the control tree of the running UltraTax windows and save it as JSON. Read-only.

    python dump_screen.py --label 1099-int
    python dump_screen.py --label 1099-int --title-contains "UltraTax CS" --depth 20

Nothing is clicked or typed. Field values are left out unless --values is given.
"""
import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

from spike import records, windows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--process", default="utw26.exe", help="UltraTax process name (default utw26.exe)")
    parser.add_argument("--label", default="screen", help="what is on screen, used in the file name")
    parser.add_argument("--title-contains", default="", help="only windows whose title contains this text")
    parser.add_argument("--depth", type=int, default=15, help="how many levels down to read (default 15)")
    parser.add_argument("--max-elements", type=int, default=4000, help="stop a window after this many elements")
    parser.add_argument("--values", action="store_true", help="also save field values - test client only")
    parser.add_argument("--out", default="dumps", help="output folder (default dumps)")
    args = parser.parse_args()

    pids = windows.process_ids(args.process)
    if not pids:
        print(f"No running process named {args.process}. Running candidates: {windows.ultratax_candidates() or 'none'}")
        return 1
    found = [w for w in windows.top_windows(pids) if args.title_contains.lower() in w.window_text().lower()]
    if not found:
        print(f"{args.process} is running but shows no matching window.")
        return 1

    reading = {"read_at": datetime.now().isoformat(timespec="seconds"), "process": args.process,
               "label": args.label, "include_values": args.values, "windows": []}
    for window in found:
        elements, truncated = records.walk(window, args.depth, args.max_elements, args.values)
        summary = records.summarize(elements)
        reading["windows"].append({"title": window.window_text(), "truncated": truncated,
                                   "summary": summary, "elements": elements})
        print(f"{window.window_text()!r}: {json.dumps(summary)}{' (truncated)' if truncated else ''}")

    folder = Path(args.out)
    folder.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^a-z0-9]+", "-", args.label.lower()).strip("-") or "screen"
    path = folder / f"{datetime.now():%Y%m%d-%H%M%S}-{slug}.json"
    path.write_text(json.dumps(reading, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"Saved to {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
