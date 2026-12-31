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
import re
import sys
import time
from dataclasses import replace
from types import SimpleNamespace
from pathlib import Path

from dotenv import load_dotenv

import enter_1099_int
import enter_k1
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
FILLED = {"Income": {20000: {20003: (-307, 121), 20010: (-307, 242)}}, "F": {20027: {20036: (-459, 282)}}, "Refunds": {20016: {20000: (344, -243)}}}


OTHER_INCOME = 20010
COUNTRY = 20008  # of B&D
FARM_TSJ = 20001
FARM_PERSON = {20002: (998, -1), 20000: (0, 43), 20001: (0, 0)}  # from the EIN or the unit number to T, S, J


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
        self._field, self.name, self.farm = sheet.field, sheet.screen, getattr(self, "farm", "")
        for name in ("rows", "all_rows", "activate", "add_row", "type_into"):
            setattr(self, name, getattr(self._statement, name))

    def type_payer_over(self, cell, text: str) -> None:
        """Type the payer over the description that UltraTax gave the line by its code, and accept the notice about it."""
        from pywinauto import mouse
        from pywinauto.keyboard import send_keys

        statement, sheet = self._statement, self._statement.sheet
        if not w2.TEXT.fullmatch(text) or cell.value != sheet.fills:
            raise Stop("only a payer is typed over UltraTax's own description")
        _, _, window = statement._statement()
        window.set_focus()
        time.sleep(0.3)
        for _ in range(3):  # the first click may only make the line active
            if statement._in_editor(cell):
                break
            mouse.click(coords=((cell.rect[0] + cell.rect[2]) // 2, (cell.rect[1] + cell.rect[3]) // 2))
            time.sleep(0.8)
        statement._editor(cell, sheet.fills)  # stops unless the keyboard is in this very cell
        send_keys("{HOME}+{END}")
        send_keys(text, with_spaces=True)
        time.sleep(0.3)
        accept = lambda leave: self.accept_overrule({}, leave, statement=True,
                                                    allowed=lambda told: payers.overrule_allowed(told, sheet, text))
        if not accept(False):  # the notice comes now or on leaving the cell, and it names the text
            statement._editor(cell, text)
            accept(True)
        elif statement._in_editor(cell):
            accept(True)
        time.sleep(0.5)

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

    # The folder Farm: its units are lines of the tree, as those of a K-1.
    kind = SimpleNamespace(folder="Farm")
    unit_names = enter_k1.Screen.unit_names

    def _open_farm(self) -> None:
        """The one unit with this description, and of this person. A farm is never added: a person has to do that."""
        found = [n for n in self.unit_names() if re.sub(r"^\d+ *", "", n).casefold() == self.farm.casefold()]
        if not self.farm or len(found) != 1:
            raise Stop(f"the folder Farm has {len(found)} units with this description, expected one")
        self._click("TreeItem", found[0])
        if self._wait_for_screen(other_than="A") != "F":
            raise Stop("the farm did not open")
        self._click("TabItem", "General Info")
        at = self.focus().field
        if at not in FARM_PERSON:
            raise Stop(f"the farm opened on field {at}, from which T, S, J cannot be found")
        now = self.click_field(self.places({FARM_TSJ: FARM_PERSON[at]})[FARM_TSJ], FARM_TSJ)
        if now.field != FARM_TSJ or now.value.strip()[:1] not in (self.recipient, "J"):
            raise Stop("this farm does not belong to the recipient of the form")

    def open_sheet(self) -> None:
        self.go_elsewhere()
        if self.name == "Info":
            self._open_record()
            return
        if self.name == "F":
            self._open_farm()
            self.reopen()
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
        if self.name == "F":
            self._click("TabItem", "Income")  # the section, which begins on the same field each time
        at = self.focus().field
        if at == self._field:
            self.open_statement(self._field)
            return
        if self.name != "B&D":
            ways, now = FILLED.get(self.name, {}).get(at, {}), at
            points = self.places(ways)
            while now < self._field and self._field != OTHER_INCOME:  # Tab passes the field by once it shows a total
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

    def country(self, code: str, type_it=False) -> bool:
        """Whether the country of B&D is `code`; with `type_it` a blank one is filled in. The screen has one country for
        all payers, so another one there stops the form: a person has to say how two countries are entered."""
        self.go_elsewhere()
        self._click("TreeItem", "Income")
        if self._wait_for_screen(other_than="A") != "B&D":
            self._click("TabItem", "B&D")
            time.sleep(1)
            if self._wait_for_screen(other_than="A") != "B&D":
                raise Stop("the screen B&D did not open")
        now = self.focus()
        for _ in range(25):
            if now.field == COUNTRY:
                break
            now = self.forward()
        else:
            raise Stop("the field for the country was not reached")
        held = now.value.strip()
        if held and held[:2].upper() != code:
            raise Stop(f"B&D has the country {held!r} and this form {code}: a person has to say how two countries are entered")
        if not held and type_it:
            held = self.type_text(COUNTRY, code, over=now.value).strip()
            if held[:2].upper() != code:
                raise Stop(f"the country: typed {code}, the field shows {held!r}")
        return bool(held)


def run(args, data, screen, ledger, report=print) -> int:
    form, parts = payers.parts(data, args.client)
    if args.command in ("resume", "confirm", "abandon"):
        entry = ledger.open_entry(form)
        if args.command == "resume":
            if not args.approved_by.strip():
                raise Stop("a person has to look at the statement first: --approved-by")
            if screen.statement_is_open():
                screen._press_done()
            return _enter(screen, ledger, entry, form, parts, [None] * len(parts), report, data.get("country_code"))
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
                   f"  {'second line' if sheet.premium else 'line of another state' if sheet.state_line else sheet.screen}, {column}: {text}")
    enter_w2._show(findings, report)
    if args.command == "type" and not args.approved_by.strip():
        raise Stop("a person has to approve the points above: --approved-by")
    enter_w2.check_person(args, data, screen, report)
    if data.get("country_code"):
        held = screen.country(data["country_code"])
        report(f"The country {data['country_code']} is {'there already' if held else 'to be typed'}.")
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
    return _enter(screen, ledger, entry, form, parts, plans, report, data.get("country_code"))


def _enter(screen, ledger, entry, form, parts, plans, report, country=None) -> int:
    """Type every part and read it back. Without a plan the entry is resumed: see what is there first."""
    try:
        for number, (sheet, texts) in enumerate(parts):
            screen.use(sheet, form.form)
            if number or plans[number] is None:
                screen.open_sheet()
            begun = plans[number] is None
            if begun:
                rows = screen.all_rows()
                place = payers.resume_at(form, sheet, rows, texts, [t for s, t in parts if s == sheet and t is not texts])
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
        if country:
            screen.country(country, type_it=True)
            report(f"Country: {country}")
        _finished(ledger, entry, report)
    except BaseException:
        report(f"STOPPED. Entry {entry} stays open: a person has to look at the statement before anything else.")
        raise
    return 0


def _read_back(screen, form, sheet, texts, parts, report) -> None:
    row = payers.find_entered(form, sheet, screen.all_rows(), texts)
    screen.done()
    report(f"Row {row + 1} holds {'the bond premium' if sheet.premium else 'the other state' if sheet.state_line else 'the distributions' if sheet.screen == 'Info' else 'the whole form' if len(parts) == 1 else 'the income'}.")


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
        screen = Screen(policy.process, args.client, data["year"], sheet, data["form"])
        screen.farm, screen.recipient = data.get("farm", ""), data["recipient"]
        return run(args, data, screen, ledger,
                   lambda text: print(guard.mask(text), flush=True))
    except (Stop, NotCleared, LedgerError, ValueError, KeyError, RuntimeError) as reason:  # RuntimeError: no desktop to click on
        print(guard.mask(f"STOPPED: {reason}"))
        return 2


if __name__ == "__main__":
    sys.exit(main())
