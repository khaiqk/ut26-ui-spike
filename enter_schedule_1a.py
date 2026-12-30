"""Enter the qualified tips and overtime of a W-2 that is already in UltraTax, on the screen OtherAdj.

    python enter_schedule_1a.py plan   --client "..." --form samples/w2-fake-7.json
    python enter_schedule_1a.py type   --client "..." --form ... --approved-by AB
    python enter_schedule_1a.py resume --client "..." --form ... --approved-by AB
    python enter_schedule_1a.py verify --client "..." --form ...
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
from spike import ein, guard, records, schedule_1a, w2, windows
from spike.entries import Ledger, LedgerError, NotCleared
from spike.interest import Stop


class Statement(enter_1099_int.Screen):
    typeable, title = w2.TEXT, "Schedule 1-A"
    needed = frozenset()

    def type_into(self, cell, text: str, over="") -> None:
        """As for the other statements; `over` is a figure UltraTax filled in, which is replaced."""
        from pywinauto.keyboard import send_keys

        if not over:
            super().type_into(cell, text)
            return
        if not self.typeable.fullmatch(text):
            raise Stop("this text is not one that may be typed here")
        self._click_cell(cell)
        self._editor(cell, over)
        send_keys("{HOME}+{END}")
        send_keys(text, with_spaces=True)
        time.sleep(0.3)
        self._editor(cell, text)
        self.overrule(text)

    def _click_cell(self, cell, x=None) -> None:
        from pywinauto import mouse

        _, _, statement = self._statement()
        statement.set_focus()
        time.sleep(0.3)
        point = x or (cell.rect[0] + cell.rect[2]) // 2, (cell.rect[1] + cell.rect[3]) // 2
        there = [records.info_record(i) for i in windows.infos_at(*point)][:4]
        if not any((r["control_type"], r["automation_id"], r["name"]) == ("Edit", cell.automation_id, cell.column)
                   for r in there) and not (x and self._in_editor(cell)):
            raise Stop(f"{cell.column}: something else lies at the place of the cell")
        mouse.click(coords=point)
        time.sleep(0.8)

    def add_row(self) -> None:
        lines = self.rows(add_line=True)
        if len(lines) != 1:
            raise Stop("the statement has no line for adding an item")
        self._click_cell(lines[0]["Form"])

    def unit_choices(self, place: int) -> dict:
        """Open the list of the column Unit, read number -> employer, and close the list without choosing."""
        from pywinauto.keyboard import send_keys

        cell = self.rows()[place]["Unit"]
        self._click_cell(cell, cell.rect[0] + 20)
        self._click_cell(cell, cell.rect[2] - 11)
        _, _, statement = self._statement()
        elements, _ = records.walk_fast(statement, 20, 4000, include_values=True)
        by_id, choices = {e["id"]: e for e in elements}, {}

        def above(e):
            while e["parent"] is not None:
                e = by_id[e["parent"]]
                yield e
        for e in elements:
            if e["control_type"] == "DataItem" and any(a["automation_id"] == "myDropGrid" for a in above(e)):
                texts = [x["value"].strip() for x in elements if x["control_type"] == "Edit" and x["value"]
                         and any(a["id"] == e["id"] for a in above(x))]
                choices[e["name"].strip()] = next((t for t in texts if t != e["name"].strip()), "")
        if not choices:
            raise Stop("the list of W-2 units did not open")
        send_keys("{ESC}")
        time.sleep(0.6)
        self._statement()  # still open
        return choices


class Screen(enter_w2.Screen):
    name = "OtherAdj"

    def __init__(self, process: str, client: str, year: int):
        super().__init__(process, client, year)
        self._sheet = Statement(process, client, year)
        self._sheet.overrule = lambda text: self.accept(text, leave=True)
        self.rows, self.add_row = self._sheet.rows, self._sheet.add_row
        self.type_into, self.unit_choices = self._sheet.type_into, self._sheet.unit_choices

    def open_sheet(self, sheet) -> None:
        from pywinauto.keyboard import send_keys

        self._sheet.needed = sheet.needed
        self._click("TreeItem", "Itemized Deductions")
        if self._wait_for_screen() != "A":
            raise Stop("Itemized Deductions did not open")
        self._click("TreeItem", "1040 Adjustments")
        if self._wait_for_screen(other_than="A") != self.name:
            self._click("TabItem", self.name)
            until = time.time() + 8
            while self._wait_for_screen(other_than="A") != self.name:  # the screen before it still answers for a moment
                if time.time() > until:
                    raise Stop(f"the screen {self.name} did not open")
                time.sleep(0.3)
        self._click("TabItem", "Deductions")
        for _ in range(6):  # the buttons have no id of their own, so they are known by their names
            self.check()
            info = windows.focused_info()
            if info.control_type == "Button" and sheet.button in (info.name or ""):
                break
            self.forward()
        else:
            raise Stop(f"the statement of the {sheet.kind} was not found")
        send_keys("^e")
        for _ in range(20):
            time.sleep(0.25)
            if self.statement_is_open():
                break
        self.check(statement=True)
        time.sleep(0.5)

    def accept(self, text: str, leave=False) -> bool:
        """OK on the Overrule notice, only if it says that a worked-out figure became `text`."""
        self.type_over = (0,)
        return self.accept_overrule({0: w2.Entry(0, "Qualified tips", "amount", text)}, leave, statement=True)

    def done(self) -> None:
        self._press_done()


def run(args, data, screen, ledger, report=print) -> int:
    form, rows = schedule_1a.load(data, args.client)
    if args.command in ("resume", "verify", "abandon"):
        entry = ledger.open_entry(form)
        if args.command == "abandon":
            ledger.abandon(entry)
            report("Abandoned. This was not checked in UltraTax: a person must have removed what was typed.")
            return 0
        if args.command == "resume":
            if not args.approved_by.strip():
                raise Stop("a person has to look at the statements first: --approved-by")
            tips = [t[s.amount] for s, t in rows if s.code]
            if any(screen.accept(text) for text in tips[:1]):
                report("  Overrule notice about the qualified tips: OK pressed")
            if screen.statement_is_open():
                screen.done()
            return _enter(screen, ledger, entry, rows, report, begun=True)
        _read_back(screen, ledger, entry, rows, report)
        return 0
    report("Schedule 1-A, to type:")
    for sheet, wanted in rows:
        report(f"  {sheet.kind}: " + ", ".join(wanted.values()))
    enter_w2._show(ein.check_source(form.ein, form.name) + ledger.check(form) + [ein.Finding(
        ein.REVIEW, "qualified", "a person has to say that the tips and the overtime qualify: a W-2 alone does not show it")], report)
    if args.command == "type" and not args.approved_by.strip():
        raise Stop("a person has to approve the points above: --approved-by")
    enter_w2.check_person(args, data, screen, report)
    for sheet, wanted in rows:
        screen.open_sheet(sheet)
        try:
            schedule_1a.find_place(screen.rows(), sheet, wanted, begun=False)
        finally:
            screen.done()
    if args.command == "plan":
        report("Nothing was typed.")
        return 0
    entry = ledger.begin(form, [], approved_by=args.approved_by)
    report(f"Entry {entry} started.")
    return _enter(screen, ledger, entry, rows, report)


def _enter(screen, ledger, entry, rows, report, begun=False) -> int:
    try:
        for sheet, wanted in rows:
            screen.open_sheet(sheet)
            schedule_1a.enter(screen, sheet, wanted, report, begun)
            screen.done()
        _read_back(screen, ledger, entry, rows, report)
    except BaseException:
        report(f"STOPPED. Entry {entry} stays open: a person has to look at the statements before anything else.")
        raise
    return 0


def _read_back(screen, ledger, entry, rows, report) -> None:
    for sheet, wanted in rows:
        screen.open_sheet(sheet)
        place = schedule_1a.find_entered(screen.rows(), sheet, wanted)
        screen.done()
        report(f"  {sheet.kind}: row {place + 1} read back")
    ledger.finish(entry)
    report(f"Entry {entry} is finished.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("plan", "type", "resume", "verify", "abandon"))
    parser.add_argument("--client", required=True, help="exactly as in the brackets of the window title")
    parser.add_argument("--form", required=True, help="JSON file of the W-2, see samples/")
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
        ledger = Ledger(enter_1099_int.LEDGER, os.environ.get("UT26_LEDGER_KEY", ""))
        return run(args, data, Screen(policy.process, args.client, data["year"]), ledger,
                   lambda text: print(guard.mask(text), flush=True))
    except (Stop, NotCleared, LedgerError, ValueError, KeyError, RuntimeError) as reason:
        print(guard.mask(f"STOPPED: {reason}"))
        return 2


if __name__ == "__main__":
    sys.exit(main())
