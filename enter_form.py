"""Enter one form that is an input screen of plain fields on a test client. So far: SSA-1099, 1099-R.

    python enter_form.py plan   --client "..." --form F                     read the screen, show what would be typed
    python enter_form.py type   --client "..." --form F --approved-by XY    type, leave, come back, read back
    python enter_form.py resume --client "..." --form F --approved-by XY    go on after a stop
    python enter_form.py verify --client "..." --form F                     read it again and finish the entry
    python enter_form.py abandon --client "..." --form F                    a person removed what was typed

It never deletes, and types over nothing but figures UltraTax worked out itself. Nobody may use mouse or keyboard
meanwhile. Rules: spike/screens.py; what goes where: spike/forms.py.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

import enter_1099_int
import enter_w2
from explore import load_policy
from spike import ein, forms, guard, screens
from spike.entries import Ledger, LedgerError, NotCleared
from spike.interest import Stop


class Screen(enter_w2.Screen):
    """An input screen of a running UltraTax, as its Layout describes it."""

    def __init__(self, process: str, client: str, year: int, layout: screens.Layout):
        super().__init__(process, client, year)
        self.layout, self.name, self.type_over = layout, layout.name, layout.type_over
        self.unit_tab = layout.tab

    def open(self) -> None:
        """Go to the screen through another folder, so that UltraTax shows it anew."""
        self.go_elsewhere()
        self._click("TreeItem", self.layout.folder)
        if self._wait_for_screen(other_than="A") != self.name:
            self._click("TabItem", self.layout.tab)
            until = time.time() + 8
            while self._wait_for_screen(other_than="A", seconds=2) != self.name:
                if time.time() > until:
                    raise Stop(f"the screen {self.name} did not open")

    def go_to_top(self) -> None:
        self._click("TabItem", self.layout.top)

    def units(self, entries=()) -> list:
        """field -> value of every unit. Raises Stop when a field of `entries` cannot be reached. With a single one there may be no menu: then it is the one shown."""
        found, count, missed = [], None, 0
        while count is None or len(found) < count:
            try:
                count = self.open_unit(len(found), count, len(found) - 1 if found else None)
            except enter_w2.Missed:  # so the unit before was read twice: read the last one again
                missed += 1
                if missed > 2:
                    raise
                found.pop()
                continue
            found.append(screens.read(self, self.layout, dict(entries)))
            if count is None:
                break
        return found

    def show_unit(self, place: int, count: int) -> None:
        if count > 1:
            self.open_unit(place, count)


def run(args, data, screen, ledger, report=print) -> int:
    form, layout, entries, findings = forms.load(data, args.client)
    if args.command == "abandon":
        ledger.abandon(ledger.open_entry(form))
        report("Abandoned. This was not checked in UltraTax: a person must have removed what was typed.")
        return 0
    if args.command in ("resume", "verify"):
        entry = ledger.open_entry(form)
        if args.command == "resume":
            if not args.approved_by.strip():
                raise Stop("a person has to look at the screen first: --approved-by")
            screen.accept_overrule(entries)
        screen.open()
        units = [_begun(layout, entries, v) for v in screen.units(entries)]
        ours = [i for i, v in enumerate(units) if not screens.compare(layout, entries, v)[1]]
        if len(ours) != 1:
            raise Stop(f"{len(ours)} units look like the one that was begun, expected one")
        screen.show_unit(ours[0], len(units))
        if args.command == "resume":
            screens.enter(screen, layout, entries, units[ours[0]], report)
        _finish(screen, ledger, entry, layout, entries, report)
        return 0

    findings = findings + ledger.check(form)
    report(f"{form.form}, to type on screen {layout.name}:")
    for item in sorted(entries.values(), key=lambda e: e.field):
        report(f"  {item.label}: {item.text}")
    enter_w2._show(findings, report)
    if args.command == "type" and not args.approved_by.strip():
        raise Stop("a person has to approve the points above: --approved-by")
    enter_w2.check_person(args, data, screen, report)
    screen.open()
    units = screen.units(entries)
    place = forms.find_unit(layout, entries, units)
    report(f"{len(units)} unit(s) in UltraTax. " + ("To add: a new one" if place is None else f"To fill in: unit {place + 1}"))
    if args.command == "plan":
        report("Nothing was typed.")
        return 0
    entry = ledger.begin(form, [], approved_by=args.approved_by)
    report(f"Entry {entry} started.")
    try:
        if place is None:
            place, count = len(units), len(units) + 1
            screen.add_unit()
            values = screens.read(screen, layout, entries)
        else:
            count, values = len(units), units[place]
            screen.show_unit(place, count)
        screens.enter(screen, layout, entries, values, report)
        report("Leaving the screen and coming back:")
        screen.open()
        screen.show_unit(place, count)
        _finish(screen, ledger, entry, layout, entries, report)
    except BaseException:
        report(f"STOPPED. Entry {entry} stays open: a person has to look at the screen before anything else.")
        raise
    return 0


def _begun(layout, entries, values) -> dict:
    """`values` without the figures UltraTax worked out since: those may be typed over."""
    return {f: v for f, v in values.items()
            if not (f in layout.type_over and f in entries and not screens.matches(entries[f], v))}


def _finish(screen, ledger, entry, layout, entries, report) -> None:
    extra = screens.verify(screen, layout, entries, report)
    if extra:
        report(f"  REVIEW: fields filled although nothing was typed there: {', '.join(map(str, extra))}")
    ledger.finish(entry)
    report(f"The form is in UltraTax. Entry {entry} is finished.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("plan", "type", "resume", "verify", "abandon"))
    parser.add_argument("--client", required=True, help="exactly as in the brackets of the window title")
    parser.add_argument("--form", required=True, help="JSON file, see samples/")
    parser.add_argument("--approved-by", default="", help="initials of the person who approved the open points")
    parser.add_argument("--person-checked", action="store_true",
                        help="a person compared the name and SSN on the document with this client")
    args = parser.parse_args()
    load_dotenv()
    try:
        policy = load_policy("explore.json")
        if args.client not in policy.allowed_clients:
            raise Stop("this client is not listed in explore.json")
        data = json.loads(Path(args.form).read_text(encoding="utf-8"))
        _, layout, _, _ = forms.load(data, args.client)
        ledger = Ledger(enter_1099_int.LEDGER, os.environ.get("UT26_LEDGER_KEY", ""))
        return run(args, data, Screen(policy.process, args.client, data["year"], layout), ledger,
                   lambda text: print(guard.mask(text), flush=True))
    except (Stop, NotCleared, LedgerError, ValueError, KeyError, RuntimeError) as reason:  # RuntimeError: no desktop
        print(guard.mask(f"STOPPED: {reason}"))
        return 2


if __name__ == "__main__":
    sys.exit(main())
