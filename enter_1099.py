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
RECORD = "(Form 1099-DIV, boxes 3, 9 and 10)"  # on General > Info
FILLED = {"Income": {20000: {20003: (-307, 121)}}, "Refunds": {20016: {20000: (344, -243)}}}


class Statement(enter_1099_int.Screen):
    typeable = w2.TEXT

    def __init__(self, process, client, year, sheet, form):
        super().__init__(process, client, year)
        self.sheet, self.needed, self.title = sheet, sheet.needed, form

    def _read(self, **how) -> list:
        _, _, statement = self._statement()
        elements, truncated = records.walk_fast(statement, 20, 4000, include_values=True)
        if self.sheet.foreign and not any(e["name"] == payers.FOREIGN for e in elements):
            self._show_foreign(statement)
            elements, truncated = records.walk_fast(statement, 20, 4000, include_values=True)
        if truncated or any(e["control_type"] == "Window" for e in elements[1:]):
            raise Stop("the statement is too long to be read whole, or a message is open on top of it")
        return interest.parse_grid(elements, self.needed, self.title, **how)

    def _show_foreign(self, statement) -> None:
        """Press the globe in the toolbar, which shows the columns for foreign income. It has no name, so it is known
        by its place right after Sort Descending; parse_grid then stops unless the columns came up."""
        from pywinauto import mouse

        bar = [(e.element_info.name or "", e.rectangle()) for e in statement.descendants()
               if e.element_info.control_type in ("Button", "CheckBox")]
        sort = [r for name, r in bar if name == "Sort Descending"]
        globe = [r for name, r in bar if len(sort) == 1 and not name and r.top == sort[0].top and abs(r.left - sort[0].right) <= 2]
        if len(globe) != 1:
            raise Stop("the button that shows the foreign columns was not found")
        statement.set_focus()
        mouse.click(coords=((globe[0].left + globe[0].right) // 2, (globe[0].top + globe[0].bottom) // 2))
        time.sleep(1.2)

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
        self.use(sheet, form)

    def use(self, sheet: payers.Sheet, form: str) -> None:
        """Work on this statement from now on."""
        self._statement = Statement(self._process, self._client, self._year, sheet, form)
        self._field, self.name = sheet.field, sheet.screen
        for name in ("rows", "all_rows", "activate", "add_row", "type_into"):
            setattr(self, name, getattr(self._statement, name))

    def _open_record(self) -> None:
        """General > Info: the statement has a button and no field, so it is known by its name."""
        from pywinauto.keyboard import send_keys

        self._click("TreeItem", "General")
        if self._wait_for_screen(other_than="A") != "1040":
            self._click("TabItem", "1040")  # the screen that names itself, to be sure of where this is
            if self._wait_for_screen(other_than="A") != "1040":
                raise Stop("the folder General did not open")
        self._click("TabItem", "Info")
        time.sleep(1)
        for _ in range(6):
            self.check()
            info = windows.focused_info()
            if info.control_type == "Button" and RECORD in (info.name or ""):
                break
            send_keys("{TAB}")
            time.sleep(0.7)
        else:
            raise Stop("the record of nondividend distributions was not found on the screen Info")
        send_keys("^e")
        for _ in range(20):
            time.sleep(0.25)
            if self.statement_is_open():
                break
        self.check(statement=True)
        time.sleep(0.5)

    def open_sheet(self) -> None:
        self._click("TreeItem", "Itemized Deductions")
        if self._wait_for_screen() != "A":
            raise Stop("Itemized Deductions did not open")
        if self.name == "Info":
            self._open_record()
            return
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
        if self.name == "Info":
            self.open_sheet()
            return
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
        if self.name == "Info":
            self._press_done()
            return
        self.close_statement(self._field)


def run(args, data, screen, ledger, report=print) -> int:
    form, parts = payers.parts(data, args.client)
    if args.command in ("resume", "confirm", "abandon"):
        entry = ledger.open_entry(form)
        if args.command == "resume":
            if not args.approved_by.strip():
                raise Stop("a person has to look at the statement first: --approved-by")
            if screen.statement_is_open():
                screen._press_done()
            return _enter(screen, ledger, entry, form, parts, [None] * len(parts), report)
        if args.command == "abandon":
            ledger.abandon(entry)
            report("Abandoned. This was not checked in UltraTax: a person must have removed what was typed.")
            return 0
        for sheet, texts in parts:
            screen.use(sheet, form.form)
            screen.open_sheet()
            _read_back(screen, form, sheet, texts, parts, report)
        _finished(ledger, entry, report)
        return 0

    findings = ein.check_source(form.ein, form.name) + payers.check_boxes(data) + ledger.check(form)
    report(f"{form.form}, to type:")
    for sheet, texts in parts:
        for column, text in texts.items():
            report(f"  {column}: {text}" if sheet is parts[0][0] else
                   f"  {'second line' if sheet.premium else sheet.screen}, {column}: {text}")
    enter_w2._show(findings, report)
    if args.command == "type" and not args.approved_by.strip():
        raise Stop("a person has to approve the points above: --approved-by")
    enter_w2.check_person(args, data, screen, report)
    plans = [None] * len(parts)
    for number in reversed(range(len(parts))):  # the first one last, since typing begins there
        sheet, texts = parts[number]
        screen.use(sheet, form.form)
        screen.open_sheet()
        rows = screen.all_rows()
        place = payers.find_place(form, sheet, rows, texts)
        report(f"The statement has {len(rows)} row(s), {sum(not payers.is_blank(r, sheet) for r in rows)} in use. "
               + (f"To fill in: row {place + 1}, " + ("blank" if payers.is_blank(rows[place], sheet) else "carried over from last year")
                  if place < len(rows) else "To add: a new row"))
        findings = check_units(payers.as_typed(form, sheet, texts), payers.as_units(rows, sheet, place, form.year))
        if not args.units_checked:
            findings = [replace(f, level=ein.STOP) if f.code in w2.ABOUT_UNITS else f for f in findings]
        try:
            enter_w2._show(findings, report)
        except Stop:
            screen.done()
            raise
        plans[number] = rows, place
        if number or args.command == "plan":
            screen.done()
    if args.command == "plan":
        report("Nothing was typed.")
        return 0
    entry = ledger.begin(form, [], approved_by=args.approved_by)
    report(f"Entry {entry} started.")
    return _enter(screen, ledger, entry, form, parts, plans, report)


def _enter(screen, ledger, entry, form, parts, plans, report) -> int:
    """Type every part and read it back. Without a plan the entry is resumed: see what is there first."""
    try:
        for number, (sheet, texts) in enumerate(parts):
            screen.use(sheet, form.form)
            if number or plans[number] is None:
                screen.open_sheet()
            begun = plans[number] is None
            if begun:
                rows = screen.all_rows()
                place = (payers.find_begun(form, sheet, rows, texts) if payers.names_payer(form, sheet, rows)
                         else payers.find_place(form, sheet, rows, texts))
            elif number:  # the part before may have added a row to the same statement
                rows = screen.all_rows()
                place = payers.find_place(form, sheet, rows, texts)
            else:
                rows, place = plans[number]
            payers.enter(screen, sheet, rows, place, texts, report, begun)
            screen.done()
            report("Done pressed. Opening the statement again:")
            screen.reopen()
            _read_back(screen, form, sheet, texts, parts, report)
        _finished(ledger, entry, report)
    except BaseException:
        report(f"STOPPED. Entry {entry} stays open: a person has to look at the statement before anything else.")
        raise
    return 0


def _read_back(screen, form, sheet, texts, parts, report) -> None:
    row = payers.find_entered(form, sheet, screen.all_rows(), texts)
    screen.done()
    report(f"Row {row + 1} holds {'the bond premium' if sheet.premium else 'the distributions' if sheet.screen == 'Info' else 'the whole form' if len(parts) == 1 else 'the income'}.")


def _finished(ledger, entry, report) -> None:
    ledger.finish(entry)
    report(f"Entry {entry} is finished.")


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
        sheet = payers.parts(data, args.client)[1][0][0]
        ledger = Ledger(enter_1099_int.LEDGER, os.environ.get("UT26_LEDGER_KEY", ""))
        return run(args, data, Screen(policy.process, args.client, data["year"], sheet, data["form"]), ledger,
                   lambda text: print(guard.mask(text), flush=True))
    except (Stop, NotCleared, LedgerError, ValueError, KeyError, RuntimeError) as reason:  # RuntimeError: no desktop to click on
        print(guard.mask(f"STOPPED: {reason}"))
        return 2


if __name__ == "__main__":
    sys.exit(main())
