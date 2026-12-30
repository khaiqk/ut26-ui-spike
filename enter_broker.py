"""Enter one consolidated 1099 on a test client, as a unit of Income > Broker, and read it back.

    python enter_broker.py plan    --client "..." --form F                     read the units, show what would be typed
    python enter_broker.py type    --client "..." --form F --approved-by XY    fill in a blank or last year's unit, or add one
    python enter_broker.py resume  --client "..." --form F --approved-by XY    go on after a stop
    python enter_broker.py verify  --client "..." --form F                     read it again and finish the entry
    python enter_broker.py abandon --client "..." --form F                     a person removed what was typed

It never deletes or overwrites. Nobody may use mouse or keyboard meanwhile. Rules: spike/broker.py.
"""
import argparse
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

import enter_1099
import enter_1099_int
import enter_form
import enter_w2
from explore import load_policy
from spike import broker, ein, guard, screens, windows
from spike.entries import Ledger, LedgerError, NotCleared
from spike.interest import Stop


class Screen(enter_form.Screen):
    """The screen Broker, its units and its statements."""

    def __init__(self, process: str, client: str, year: int):
        super().__init__(process, client, year, broker.LAYOUT)

    def units(self) -> list:
        """field -> value of every unit. With a single one there may be no menu: then it is the one shown."""
        # Tab passes by a total that is not blank.
        return [values | {s.field: "filled" for s in broker.SHEETS.values() if s.field and s.field not in values}
                for values in super().units()]

    def open_part(self, part: str) -> None:
        """Go to the field of a statement and open it: with Tab, or with a click when it shows a total."""
        sheet = broker.SHEETS[part]
        self._statement = enter_1099.Statement(self._process, self._client, self._year, sheet, part)
        for name in ("rows", "all_rows", "activate", "add_row", "type_into"):
            setattr(self, name, getattr(self._statement, name))
        if not sheet.field:
            self._open_record()
            return
        anchor, way = broker.BESIDE[part]
        for target in (sheet.field, anchor):
            self.go_to_top()
            for _ in range(40):
                now = self.focus().field
                if now == target or target == sheet.field and now > sheet.field:
                    break
                self.forward()
            if self.focus().field == sheet.field:
                self.open_statement(sheet.field)
                return
            if self.focus().field == anchor:
                self.click_statement(self.places({sheet.field: way})[sheet.field], sheet.field)
                return
        raise Stop(f"the field of the statement {part} was not reached")

    def _open_record(self) -> None:
        """The statement for boxes 3, 9 and 10 of the 1099-DIV: Tab stops on its button, which is known by its name."""
        self.go_to_top()
        for _ in range(40):
            if self.focus().field == 0 and enter_1099.RECORD in (windows.focused_info().name or ""):
                self.open_statement(0)
                return
            self.forward()
        raise Stop("the record of nondividend distributions was not reached")

    def done(self, part: str) -> None:
        self._press_done()
        if self.focus().field not in (broker.SHEETS[part].field, 0):  # 0: the S button of the sales
            raise Stop("the keyboard did not come back to the field of the statement")


def run(args, data, screen, ledger, report=print) -> int:
    form, head, parts, findings = broker.load(data, args.client)
    if args.command == "abandon":
        ledger.abandon(ledger.open_entry(form))
        report("Abandoned. This was not checked in UltraTax: a person must have removed what was typed.")
        return 0
    if args.command in ("resume", "verify"):
        entry = ledger.open_entry(form)
        if args.command == "resume" and not args.approved_by.strip():
            raise Stop("a person has to look at the screen first: --approved-by")
        if screen.statement_is_open():
            screen._press_done()
        screen.open()
        units = screen.units()
        ours = [i for i, v in enumerate(units) if any(v.values()) and v.get(broker.EIN) and not screens.compare(broker.LAYOUT, head, v)[1]]
        if len(ours) != 1:
            raise Stop(f"{len(ours)} units look like the one that was begun, expected one")
        screen.show_unit(ours[0], len(units))
        if args.command == "resume":
            return _enter(screen, ledger, entry, form, head, parts, units[ours[0]], report, begun=True)
        _finish(screen, ledger, entry, head, parts, report)
        return 0

    findings = ein.check_source(form.ein, form.name) + findings + ledger.check(form)
    report("Consolidated 1099, to type on screen Broker:")
    for entry in head.values():
        report(f"  {entry.label}: {entry.text}")
    for part, rows in parts.items():
        for texts in rows:
            report(f"  {part}: " + ", ".join(f"{c} {t}" for c, t in texts.items()))
    enter_w2._show(findings, report)
    if args.command == "type" and not args.approved_by.strip():
        raise Stop("a person has to approve the points above: --approved-by")
    enter_w2.check_person(args, data, screen, report)
    screen.open()
    units = screen.units()
    place, found = broker.find_unit(units, head)
    report(f"{len(units)} unit(s) in UltraTax. " + ("To add: a new one" if place is None else f"To fill in: unit {place + 1}"))
    enter_w2._show(found, report)
    if args.command == "plan":
        report("Nothing was typed.")
        return 0
    entry = ledger.begin(form, [], approved_by=args.approved_by)
    report(f"Entry {entry} started.")
    if place is None:
        screen.add_unit()
        values = screens.read(screen, broker.LAYOUT, head)
    else:
        screen.show_unit(place, len(units))
        values = units[place]
    return _enter(screen, ledger, entry, form, head, parts, values, report)


def _enter(screen, ledger, entry, form, head, parts, values, report, begun=False) -> int:
    try:
        screens.enter(screen, broker.LAYOUT, head, values, report)
        for part, rows in parts.items():
            screen.open_part(part)
            broker.enter_part(screen, part, rows, form, report, begun)
            screen.done(part)
        report("Reading it back:")
        _finish(screen, ledger, entry, head, parts, report)
    except BaseException:
        report(f"STOPPED. Entry {entry} stays open: a person has to look at the unit before anything else.")
        raise
    return 0


def _finish(screen, ledger, entry, head, parts, report) -> None:
    extra = screens.verify(screen, broker.LAYOUT, head, report)
    for part, rows in parts.items():
        screen.open_part(part)
        broker.verify_part(screen, part, rows, report)
        screen.done(part)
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
        broker.load(data, args.client)
        ledger = Ledger(enter_1099_int.LEDGER, os.environ.get("UT26_LEDGER_KEY", ""))
        return run(args, data, Screen(policy.process, args.client, data["year"]), ledger,
                   lambda text: print(guard.mask(text), flush=True))
    except (Stop, NotCleared, LedgerError, ValueError, KeyError, RuntimeError) as reason:  # RuntimeError: no desktop
        print(guard.mask(f"STOPPED: {reason}"))
        return 2


if __name__ == "__main__":
    sys.exit(main())
