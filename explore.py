"""The eyes and hands of the agent that explores UltraTax: look, screenshot, click, send a key.

    python explore.py windows                 list the UltraTax windows
    python explore.py look [--find TEXT]      read one window; prints a numbered list of controls
    python explore.py shot                    save a screenshot of one window
    python explore.py click 42                click control 42 of the last look, if the rules allow
    python explore.py key tab --times 5       send a navigation key

Looking is always allowed. Clicking and keys need the main window to show a client listed in
explore.json, and pass through spike/guard.py: anything that could change, send or delete is
refused. Nothing here types text. Every step is appended to sessions/steps.jsonl.
"""
import argparse
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

from spike import guard, records, windows

SESSIONS = Path("sessions")
LAST_LOOK = SESSIONS / "last_look.json"
# Containers that say nothing by themselves; left out of the printed list unless --all.
QUIET_TYPES = ("Pane", "Group", "Custom", "")


class Refused(Exception):
    """The step was not carried out. The message says why."""


def load_policy(path: str) -> guard.Policy:
    file = Path(path)
    return guard.Policy.from_dict(json.loads(file.read_text(encoding="utf-8")) if file.exists() else {})


def log_step(command: str, **details) -> None:
    SESSIONS.mkdir(exist_ok=True)
    entry = {"at": datetime.now().isoformat(timespec="seconds"), "command": command, **details}
    with (SESSIONS / "steps.jsonl").open("a", encoding="utf-8") as file:
        file.write(json.dumps(entry, ensure_ascii=False) + "\n")


def open_windows(policy: guard.Policy) -> tuple:
    """(process ids, top-level windows) of the running application."""
    pids = windows.process_ids(policy.process)
    if not pids:
        raise Refused(f"no running process named {policy.process}; "
                      f"running candidates: {windows.ultratax_candidates() or 'none'}")
    found = windows.top_windows(pids)
    if not found:
        raise Refused(f"{policy.process} is running but shows no window")
    return pids, found


def titles_of(found: list) -> list:
    return [guard.mask(w.window_text()) for w in found]


def require_allowed_client(found: list, policy: guard.Policy) -> int:
    """Index of the main window. Refuses unless its title names a client from explore.json."""
    if not policy.allowed_clients:
        raise Refused("explore.json lists no allowed_clients, so only looking is allowed")
    main = guard.main_window([w.window_text() for w in found], policy.allowed_clients)
    if main is None:
        raise Refused(f"no window title names an allowed client ({', '.join(policy.allowed_clients)}); "
                      f"titles: {titles_of(found)}")
    return main


def pick_window(found: list, wanted, policy: guard.Policy) -> int:
    """The window to read: the one asked for, else a dialog if one is open, else the main window."""
    if wanted is not None:
        if not 0 <= wanted < len(found):
            raise Refused(f"there is no window {wanted}; there are {len(found)}")
        return wanted
    main = guard.main_window([w.window_text() for w in found], policy.allowed_clients)
    others = [i for i in range(len(found)) if i != main]
    return others[0] if main is not None and others else (main or 0)


def state(pids: set, found: list) -> dict:
    """What is on screen now: the window titles and the control that has the keyboard."""
    info = windows.focused_info()
    focus = guard.mask_record(records.info_record(info)) if info.process_id in pids else None
    return {"windows": titles_of(found), "focus": focus}


def print_state(now: dict) -> None:
    for index, title in enumerate(now["windows"]):
        print(f"  window {index}: {title!r}")
    focus = now["focus"]
    print("  focus: " + (describe(focus) if focus else "outside the application"))


def describe(record: dict) -> str:
    text = f'{record["control_type"] or "?"} "{record["name"]}"'
    if record["automation_id"]:
        text += f' #{record["automation_id"]}'
    return text


def slug(label: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-") or "screen"


def cmd_windows(args, policy) -> int:
    pids, found = open_windows(policy)
    main = guard.main_window([w.window_text() for w in found], policy.allowed_clients)
    print_state(state(pids, found))
    print("  main window: " + (str(main) if main is not None else
                               "none names an allowed client - click and key are refused"))
    return 0


def cmd_look(args, policy) -> int:
    pids, found = open_windows(policy)
    index = pick_window(found, args.window, policy)
    elements, truncated = records.walk(found[index], args.depth, args.max_elements, args.values)
    elements = [guard.mask_record(e) for e in elements]
    reading = {"read_at": datetime.now().isoformat(timespec="seconds"), "process": policy.process,
               "label": args.label, "window": index, "title": titles_of(found)[index],
               "truncated": truncated, "summary": records.summarize(elements), "elements": elements}
    (SESSIONS / "looks").mkdir(parents=True, exist_ok=True)
    text = json.dumps(reading, indent=1, ensure_ascii=False)
    saved = SESSIONS / "looks" / f"{datetime.now():%Y%m%d-%H%M%S}-{slug(args.label)}.json"
    saved.write_text(text, encoding="utf-8")
    LAST_LOOK.write_text(text, encoding="utf-8")

    print_state(state(pids, found))
    print(f"Reading window {index}: {json.dumps(reading['summary'])}{' (truncated)' if truncated else ''}")
    needle = args.find.lower()
    shown = 0
    for element in elements:
        quiet = element["control_type"] in QUIET_TYPES and not element["name"] and not element["automation_id"]
        if (quiet and not args.all) or needle not in f'{element["name"]} {element["automation_id"]}'.lower():
            continue
        if shown == args.max_lines:
            print(f"... more controls not shown; narrow with --find or raise --max-lines")
            break
        shown += 1
        line = f'{element["id"]:>5} {"  " * min(element["level"], 12)}{describe(element)}'
        if element.get("enabled") is False:
            line += " [disabled]"
        if element.get("read_only"):
            line += " [read-only]"
        if "toggle_state" in element:
            line += f' [toggle={element["toggle_state"]}]'
        if "value" in element and element["value"] is not None:
            line += f' = {element["value"]!r}'
        print(line)
    print(f"Saved to {saved}")
    log_step("look", label=args.label, window=reading["title"], saved=str(saved))
    return 0


def cmd_shot(args, policy) -> int:
    _, found = open_windows(policy)
    index = pick_window(found, args.window, policy)
    (SESSIONS / "shots").mkdir(parents=True, exist_ok=True)
    saved = SESSIONS / "shots" / f"{datetime.now():%Y%m%d-%H%M%S}-{slug(args.label)}.png"
    found[index].capture_as_image().save(saved)
    print(f"Saved window {index} to {saved}")
    log_step("shot", label=args.label, window=titles_of(found)[index], saved=str(saved))
    return 0


def aim(window, element, record: dict, above: list) -> tuple:
    """The screen point to click for `record`. Refuses when something else is there."""
    parent = above[-1] if above else {}
    if parent.get("control_type") == "MenuBar" and parent.get("name") == "Application":
        point = windows.menu_bar_point(window.handle, record["index"], record["name"])
        if point is None:
            raise Refused(f"{describe(record)}: its place in the menu bar cannot be determined")
        if windows.handle_at(*point) != window.handle:
            raise Refused(f"{describe(record)}: another window covers it")
        return point
    rect = element.rectangle()
    point = (rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2
    hit = [guard.mask_record(records.info_record(info)) for info in windows.infos_at(*point)]
    reason = guard.hit_refusal(record, hit)
    if reason:
        raise Refused(f"{describe(record)}: {reason}")
    return point


def cmd_click(args, policy) -> int:
    pids, found = open_windows(policy)
    main = require_allowed_client(found, policy)
    if not LAST_LOOK.exists():
        raise Refused("there is no look to take the control from; run look first")
    reading = json.loads(LAST_LOOK.read_text(encoding="utf-8"))
    elements, index = reading["elements"], reading["window"]
    if not 0 <= args.id < len(elements):
        raise Refused(f"the last look has no control {args.id}")
    record = elements[args.id]
    if index >= len(found) or titles_of(found)[index] != reading["title"]:
        raise Refused("the windows changed since the last look; look again")
    if index == main and len(found) > 1:
        raise Refused("another window is open on top of the main window; look at it first")
    if windows.is_minimized(found[index].handle):
        raise Refused("the window is minimized; a person has to restore it, then look again")

    above = records.ancestors(elements, record)
    in_dialog = index != main or any(a["control_type"] == "Window" for a in above[1:])
    reason = guard.click_refusal(record, above, in_dialog, policy)
    if reason:
        raise Refused(f"{describe(record)}: {reason}")
    element = records.resolve(found[index], elements, record)
    live = guard.mask_record(records.element_record(element)) if element is not None else None
    same = ("control_type", "automation_id", "name")
    if live is None or any(live[key] != record[key] for key in same):
        raise Refused(f"control {args.id} is no longer {describe(record)}; look again")
    if not live["rect"] or live["rect"][2] <= live["rect"][0] or live["rect"][3] <= live["rect"][1]:
        raise Refused(f"{describe(record)} is not visible on screen")
    if live["enabled"] is False:
        raise Refused(f"{describe(record)} is disabled")

    from pywinauto import mouse

    before = state(pids, found)
    found[index].set_focus()
    time.sleep(0.2)
    point = aim(found[index], element, record, above)
    if args.dry_run:
        print(f"Would click {describe(record)} at {point} (dry run, nothing pressed)")
        return 0
    mouse.click(coords=point)
    time.sleep(args.wait)
    pids, found = open_windows(policy)
    after = state(pids, found)
    print(f"Clicked {describe(record)}")
    print_state(after)
    log_step("click", target=record, point=point, before=before, after=after)
    return 0


def cmd_key(args, policy) -> int:
    pids, found = open_windows(policy)
    require_allowed_client(found, policy)
    if not 1 <= args.times <= 50:
        raise Refused("--times must be between 1 and 50")
    from pywinauto.keyboard import send_keys

    before = state(pids, found)
    stops = []
    for _ in range(args.times):
        info = windows.focused_info()
        if info.process_id not in pids:
            raise Refused("the keyboard focus is not in the application; click a control first")
        focused = records.info_record(info)
        above = [records.info_record(i) for i in windows.parent_infos(info)]
        reason = guard.key_refusal(args.name, focused, above)
        if reason:
            raise Refused(reason)
        send_keys(guard.KEYS[args.name])
        time.sleep(args.wait)
        info = windows.focused_info()
        stop = guard.mask_record(records.info_record(info)) if info.process_id in pids else None
        stops.append(stop)
        print(f"  {args.name} -> " + (describe(stop) if stop else "focus left the application"))
        if stop is None:
            break
    pids, found = open_windows(policy)
    after = state(pids, found)
    print_state(after)
    log_step("key", key=args.name, stops=stops, before=before, after=after)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--config", default="explore.json", help="policy file (default explore.json)")
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("windows", help="list the application's windows").set_defaults(run=cmd_windows)

    look = commands.add_parser("look", help="read one window and number its controls")
    look.add_argument("--window", type=int, help="window index (default: a dialog if open, else main)")
    look.add_argument("--label", default="screen", help="what is on screen, used in the file name")
    look.add_argument("--find", default="", help="only print controls whose name or id contains this")
    look.add_argument("--depth", type=int, default=20, help="levels to read (default 20)")
    look.add_argument("--max-elements", type=int, default=4000, help="stop reading after this many")
    look.add_argument("--max-lines", type=int, default=300, help="print at most this many controls")
    look.add_argument("--all", action="store_true", help="also print unnamed containers")
    look.add_argument("--values", action="store_true", help="also read field values (masked)")
    look.set_defaults(run=cmd_look)

    shot = commands.add_parser("shot", help="save a screenshot of one window")
    shot.add_argument("--window", type=int, help="window index (default: a dialog if open, else main)")
    shot.add_argument("--label", default="screen", help="what is on screen, used in the file name")
    shot.set_defaults(run=cmd_shot)

    click = commands.add_parser("click", help="click a control of the last look")
    click.add_argument("id", type=int, help="the control's number in the last look")
    click.add_argument("--dry-run", action="store_true", help="bring the window forward and run every check, but do not click")
    click.add_argument("--wait", type=float, default=0.8, help="seconds to wait after the click")
    click.set_defaults(run=cmd_click)

    key = commands.add_parser("key", help="send a navigation key")
    key.add_argument("name", help=f"one of: {', '.join(guard.KEYS)}")
    key.add_argument("--times", type=int, default=1, help="how many times (1-50)")
    key.add_argument("--wait", type=float, default=0.2, help="seconds to wait after each press")
    key.set_defaults(run=cmd_key)

    args = parser.parse_args()
    policy = load_policy(args.config)
    try:
        return args.run(args, policy)
    except Refused as refusal:
        print(f"REFUSED: {refusal}")
        log_step(args.command, refused=str(refusal),
                 arguments={k: v for k, v in vars(args).items() if k not in ("run", "command")})
        return 2


if __name__ == "__main__":
    sys.exit(main())
