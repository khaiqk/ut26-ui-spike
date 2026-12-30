"""Enter one 1099-INT, 1099-DIV or 1099-G on a test client, from opening the screen to reading it back.

    python enter_1099.py plan    --client "..." --form F                     read the statement, show what would be typed
    python enter_1099.py type    --client "..." --form F --approved-by XY    type, Done, open again, read back
    python enter_1099.py resume  --client "..." --form F --approved-by XY    go on in the row a stop left half-typed
    python enter_1099.py confirm --client "..." --form F                     after a stop, if the row is complete
    python enter_1099.py abandon --client "..." --form F                     a person removed what was typed

It opens the screen in the folder Income and the statement itself. Last year's row of the payer is filled in, otherwise a row is
added. It never overwrites or deletes. Nobody may use mouse or keyboard meanwhile. Rules: spike/payers.py.
"""
import argparse
import json
import os
import sys
import time
from dataclasses import replace
from pathlib import Path

from dotenv import load_dotenv

import enter_1099_int
import enter_w2
from explore import load_policy
from spike import ein, guard, interest, payers, records, w2, windows
from spike.entries import Ledger, LedgerError, NotCleared, check_units
from spike.interest import Stop

INTEREST, SELLER_FINANCED, DIVIDENDS = 20000, 20001, 20002
# From the middle of one field to the middle of another, at 125% scaling (shot 20261228-073035-scr-bd).
PLACES = {INTEREST: {DIVIDENDS: (-981, 160)}, SELLER_FINANCED: {INTEREST: (0, -41), DIVIDENDS: (-981, 119)},
          DIVIDENDS: {INTEREST: (981, -160)}}
# The same for the 1099-G: screen -> the field it opens on -> the field of the statement, once that shows a total.
FILLED = {"Income": {20000: {20003: (-307, 121)}}, "Refunds": {20016: {20000: (344, -243)}}}


class Statement(enter_1099_int.Screen):
    typeable = w2.TEXT

    def __init__(self, process, client, year, sheet, form):
        super().__init__(process, client, year)
        self.sheet, self.needed, self.title = sheet, sheet.needed, form

    def _read(self, **how) -> list:
        _, _, statement = self._statement()
        elements, truncated = records.walk_fast(statement, 20, 4000, include_values=True)
        if truncated or any(e["control_type"] == "Window" for e in elements[1:]):
            raise Stop("the statement is too long to be read whole, or a message is open on top of it")
        return interest.parse_grid(elements, self.needed, self.title, **how)

    def rows(self) -> list:
        """The rows as shown: only the active one has all its cells."""
        return self._read(partial=True)

    def all_rows(self) -> list:
        """The rows with all their cells, making each one active in turn."""
        rows = self.rows()
        for number in range(len(rows)):
            if self.needed - set(rows[number]):
                rows[number] = self.activate(number)
        return rows

    def activate(self, number: int) -> dict:
        row = self.rows()[number]
        if self.needed - set(row):
            self._click_cell(row[self.sheet.person or self.sheet.payer])
            row = self.rows()[number]
            if self.needed - set(row):
                raise Stop(f"row {number + 1} does not show all its cells")
        return row

    def add_row(self) -> None:
        """Click the line for adding an item. The new row comes up in another place than the line."""
        lines = self._read(add_line=True)
        if len(lines) != 1 or self.sheet.payer not in lines[0]:
            raise Stop("the statement has no line for adding an item")
        self._click_cell(lines[0][self.sheet.payer])

    def _click_cell(self, cell) -> None:
        from pywinauto import mouse

        _, _, statement = self._statement()
        statement.set_focus()
        time.sleep(0.3)
        point = (cell.rect[0] + cell.rect[2]) // 2, (cell.rect[1] + cell.rect[3]) // 2
        there = [records.info_record(i) for i in windows.infos_at(*point)][:3]
        if not any((r["control_type"], r["automation_id"], r["name"]) == ("Edit", cell.automation_id, cell.column)
                   for r in there):
            raise Stop(f"{cell.column}: something else lies at the place of the cell")
        mouse.click(coords=point)
        time.sleep(0.8)


class Screen(enter_w2.Screen):
    """An input screen in the folder Income and one statement of it."""

    def __init__(self, process: str, client: str, year: int, sheet: payers.Sheet, form: str):
        super().__init__(process, client, year)
        self._statement, self._field, self.name = Statement(process, client, year, sheet, form), sheet.field, sheet.screen
        for name in ("rows", "all_rows", "activate", "add_row", "type_into"):
            setattr(self, name, getattr(self._statement, name))

    def open_sheet(self) -> None:
        self._click("TreeItem", "Itemized Deductions")
        if self._wait_for_screen() != "A":
            raise Stop("Itemized Deductions did not open")
        self._click("TreeItem", "Income")
        if self._wait_for_screen(other_than="A") != self.name:
            self._click("TabItem", self.name)
            until = time.time() + 8
            while self._wait_for_screen(other_than="A") != self.name:
                if time.time() > until:
                    raise Stop(f"the screen {self.name} did not open")
                time.sleep(0.3)
        self.reopen()

    def reopen(self) -> None:
        at = self.focus().field
        if at == self._field:
            self.open_statement(self._field)
            return
        if self.name != "B&D":
            ways, now = FILLED.get(self.name, {}).get(at, {}), at
            points = self.places(ways)
            while now < self._field:  # Tab passes the field by once it shows a total
                last, now = now, self.forward().field
                if now == self._field:
                    self.open_statement(self._field)
                    return
                if now <= last:
                    break
            if self._field in points:
                self.click_statement(points[self._field], self._field)
                return
        if self.name != "B&D" or self._field not in PLACES.get(at, {}):
            raise Stop(f"the screen opened on field {at}, from which the statement cannot be found")
        self.click_statement(self.places(PLACES[at])[self._field], self._field)

    def done(self) -> None:
        self.close_statement(self._field)


def run(args, data, screen, ledger, report=print) -> int:
    form, sheet, texts = payers.load(data, args.client)
    if args.command in ("resume", "confirm", "abandon"):
        entry = ledger.open_entry(form)
        if args.command == "resume":
            if not args.approved_by.strip():
                raise Stop("a person has to look at the statement first: --approved-by")
            if screen.statement_is_open():
                screen.done()
            screen.open_sheet()
            rows = screen.all_rows()
            return _enter(screen, ledger, entry, form, sheet, rows, payers.find_begun(form, sheet, rows, texts), texts,
                          report, begun=True)
        if args.command == "abandon":
            ledger.abandon(entry)
            report("Abandoned. This was not checked in UltraTax: a person must have removed what was typed.")
            return 0
        screen.open_sheet()
        _finish(screen, ledger, entry, form, sheet, texts, report)
        return 0

    findings = ein.check_source(form.ein, form.name) + payers.check_boxes(data) + ledger.check(form)
    report(f"{form.form}, to type:")
    for column, text in texts.items():
        report(f"  {column}: {text}")
    enter_w2._show(findings, report)
    if args.command == "type" and not args.approved_by.strip():
        raise Stop("a person has to approve the points above: --approved-by")
    enter_w2.check_person(args, data, screen, report)
    screen.open_sheet()
    rows = screen.all_rows()
    place = payers.find_place(form, sheet, rows, texts)
    units = payers.as_units(rows, sheet, skip=place)
    report(f"The statement has {len(rows)} row(s), {sum(not payers.is_blank(r, sheet) for r in rows)} in use. "
           + (f"To fill in: row {place + 1}, " + ("blank" if payers.is_blank(rows[place], sheet) else "carried over from last year")
              if place < len(rows) else "To add: a new row"))
    findings = check_units(form, units)
    if not args.units_checked:
        findings = [replace(f, level=ein.STOP) if f.code in w2.ABOUT_UNITS else f for f in findings]
    try:
        enter_w2._show(findings, report)
    except Stop:
        screen.done()
        raise
    if args.command == "plan":
        screen.done()
        report("Nothing was typed.")
        return 0
    entry = ledger.begin(form, units, approved_by=args.approved_by)
    report(f"Entry {entry} started.")
    return _enter(screen, ledger, entry, form, sheet, rows, place, texts, report)


def _enter(screen, ledger, entry, form, sheet, rows, place, texts, report, begun=False) -> int:
    try:
        payers.enter(screen, sheet, rows, place, texts, report, begun)
        screen.done()
        report("Done pressed. Opening the statement again:")
        screen.reopen()
        _finish(screen, ledger, entry, form, sheet, texts, report)
    except BaseException:
        report(f"STOPPED. Entry {entry} stays open: a person has to look at the statement before anything else.")
        raise
    return 0


def _finish(screen, ledger, entry, form, sheet, texts, report) -> None:
    row = payers.find_entered(form, sheet, screen.all_rows(), texts)
    screen.done()
    ledger.finish(entry)
    report(f"Row {row + 1} holds the whole form. Entry {entry} is finished.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("plan", "type", "resume", "confirm", "abandon"))
    parser.add_argument("--client", required=True, help="exactly as in the brackets of the window title")
    parser.add_argument("--form", required=True, help="JSON file, see samples/")
    parser.add_argument("--approved-by", default="", help="initials of the person who approved the open points")
    parser.add_argument("--units-checked", action="store_true", help="a person looked at the rows of a similar payer")
    parser.add_argument("--person-checked", action="store_true",
                        help="a person compared the name and SSN on the document with this client")
    args = parser.parse_args()
    load_dotenv()
    try:
        policy = load_policy("explore.json")
        if args.client not in policy.allowed_clients:
            raise Stop("this client is not listed in explore.json")
        data = json.loads(Path(args.form).read_text(encoding="utf-8"))
        sheet = payers.sheet_of(data)
        ledger = Ledger(enter_1099_int.LEDGER, os.environ.get("UT26_LEDGER_KEY", ""))
        return run(args, data, Screen(policy.process, args.client, data["year"], sheet, data["form"]), ledger,
                   lambda text: print(guard.mask(text), flush=True))
    except (Stop, NotCleared, LedgerError, ValueError, KeyError, RuntimeError) as reason:  # RuntimeError: no desktop to click on
        print(guard.mask(f"STOPPED: {reason}"))
        return 2


if __name__ == "__main__":
    sys.exit(main())
