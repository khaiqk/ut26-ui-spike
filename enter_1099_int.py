"""Type one 1099-INT into the open statement "Interest Income" of a test client.

    python enter_1099_int.py plan    --client "..." --payer-from-row 1    read only: show what would be typed
    python enter_1099_int.py type    --client "..." --payer-from-row 1 --approved-by XY
    python enter_1099_int.py confirm --client "..." --payer-from-row 1    after Done and reopening: was it kept?
    python enter_1099_int.py abandon --client "..." --payer-from-row 1    a person removed what was typed

A person opens the statement first (B&D, S button of Interest income) and presses Done afterwards. The
client must be listed in explore.json and be in the window title. Only `type` sends keys: digits and Tab,
into cells that are empty. Rules: spike/interest.py, spike/entries.py, spike/ein.py.
"""
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

from explore import load_policy
from spike import ein, interest, records, windows
from spike.entries import Form, Ledger, LedgerError, NotCleared, check_units
from spike.interest import Cell, Stop

LEDGER = Path("ledger/entries.jsonl")
EDITOR_ID = "ultraGrid1_EmbeddableTextBox"


class Screen:
    """The open statement of a running UltraTax."""

    needed, title = interest.NEEDED, "Interest Income"
    typeable = re.compile(r"\d+(\.\d{1,2})?")

    def __init__(self, process: str, client: str, year: int):
        self._process, self._client, self._year = process, client, year

    def _statement(self):
        """The statement window, after making sure it is the right client and nothing else is open."""
        if not windows.desktop_ready():
            raise Stop("Windows does not draw this desktop: is Remote Desktop minimized?")
        pids = windows.process_ids(self._process)
        for _ in range(40):  # a statement just opened can count as a window of its own for some seconds
            found = windows.top_windows(pids) if pids else []
            if len(found) < 2:
                break
            time.sleep(0.5)
        if len(found) != 1:
            raise Stop(f"UltraTax shows {len(found)} windows instead of one: a message, or it is not running")
        main = found[0]
        title = main.window_text()
        if not title.startswith(f"{self._year} UltraTax") or f"[{self._client}]" not in title:
            raise Stop("the window title does not name this year and client")
        if windows.is_minimized(main.handle):
            raise Stop("UltraTax is minimized")
        inner = [w for w in main.children() if w.element_info.control_type == "Window"
                 and not (w.element_info.name or "").startswith("Input Screen")]
        if len(inner) != 1:
            raise Stop(f"{len(inner)} windows are open inside UltraTax, expected only the statement")
        return pids, main, inner[0]

    def rows(self, add_line=False) -> list:
        _, _, statement = self._statement()
        elements, truncated = records.walk(statement, 20, 4000, include_values=True)
        if truncated:
            raise Stop("the statement is too long to be read whole")
        if any(e["control_type"] == "Window" for e in elements[1:]):
            raise Stop("a message is open on top of the statement")
        return interest.parse_grid(elements, self.needed, self.title, add_line)

    def type_into(self, cell: Cell, text: str) -> None:
        from pywinauto import mouse
        from pywinauto.keyboard import send_keys

        if not self.typeable.fullmatch(text):
            raise Stop("this text is not one that may be typed here")
        _, _, statement = self._statement()
        statement.set_focus()  # the main window is disabled while the statement is open
        time.sleep(0.3)
        left, top, right, bottom = cell.rect
        point = (left + right) // 2, (top + bottom) // 2
        for last in (False,) * 5 + (True,):
            if self._in_editor(cell):  # the first cell of a new statement, or the next one after Tab, a moment later
                break
            there = [records.info_record(i) for i in windows.infos_at(*point)]
            if any((r["control_type"], r["automation_id"], r["name"]) == ("Edit", cell.automation_id, cell.column)
                   for r in there[:3]):
                mouse.click(coords=point)
                time.sleep(0.5)
                break
            if last:
                raise Stop(f"{cell.column}: something else lies at the place of the cell")
            time.sleep(0.4)
        self._editor(cell, "")
        # A date cell takes digits and the letter V only, and writes the word itself.
        send_keys("V" if text == "Various" and cell.column.startswith("Date") else text, with_spaces=True)
        for last in (False,) * 7 + (True,):  # UltraTax can be slow to show the last characters
            time.sleep(0.3)
            try:
                self._editor(cell, text)
                break
            except Stop:
                if last:
                    raise
        send_keys("{TAB}")
        time.sleep(0.7)

    def _in_editor(self, cell: Cell) -> bool:
        """Whether the text box that has the keyboard lies in `cell`."""
        record = records.info_record(windows.focused_info())
        if record["automation_id"] != EDITOR_ID or not record["rect"]:
            return False
        x, y = (record["rect"][0] + record["rect"][2]) // 2, (record["rect"][1] + record["rect"][3]) // 2
        return cell.rect[0] <= x <= cell.rect[2] and cell.rect[1] <= y <= cell.rect[3]

    def _editor(self, cell: Cell, expected: str) -> None:
        """The keyboard must be in the text box that lies in `cell`, and it must hold `expected`."""
        from pywinauto.controls.uiawrapper import UIAWrapper

        pids, _, _ = self._statement()
        info = windows.focus_within(pids)
        record = records.element_record(UIAWrapper(info), include_values=True)
        if info.process_id not in pids or record["automation_id"] != EDITOR_ID or not record["rect"]:
            raise Stop(f"{cell.column}: the keyboard is not in a cell of the statement")
        if not self._in_editor(cell):
            raise Stop(f"{cell.column}: the keyboard is in another cell")
        held = (record["value"] or "").strip()
        if held.replace(",", "").casefold() != expected.replace(",", "").casefold():
            raise Stop(f"{cell.column}: the text box holds {held!r}, expected {expected!r}")


def load_form(path: str, client: str, payer: str) -> Form:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data["form"] != "1099-INT":
        raise Stop("not a 1099-INT")
    return Form(client=client, year=data["year"], form=data["form"], ein=data["ein"], recipient=data["recipient"],
                amounts=data["boxes"], account=data.get("account", ""), name=data["payer"] or payer)


def run(args, screen, ledger, report=print) -> int:
    rows = screen.rows()
    payer = ""
    if args.payer_from_row:
        if not 1 <= args.payer_from_row <= len(rows):
            raise Stop(f"there is no row {args.payer_from_row}")
        payer = rows[args.payer_from_row - 1]["Payer"].value
    form = load_form(args.form, args.client, payer)

    if args.command == "confirm":
        entry = ledger.open_entry(form)
        row = interest.find_entered(form, rows)
        ledger.finish(entry)
        report(f"Row {row + 1} holds the form. Entry {entry} is finished.")
        return 0
    if args.command == "abandon":
        entry = ledger.open_entry(form)
        row = interest.make_plan(form, rows).row  # stops while any amount is left in the payer's row
        ledger.abandon(entry)
        report(f"Row {row + 1} has no amounts. Entry {entry} is abandoned.")
        return 0

    plan = interest.make_plan(form, rows)
    source = ein.check_source(form.ein, form.name)
    others = interest.as_units(rows, skip=plan.row)
    findings = source + ledger.check(form) + check_units(form, others)
    report(f"Row {plan.row + 1} names the payer and has no amounts. To type:")
    for column, text in plan.entries:
        report(f"  {column}: {text}")
    for finding in findings:
        report(f"  {finding.level.upper()}: {finding.message}")
    if any(f.level == ein.STOP for f in findings):
        raise Stop("see STOP above")
    if args.command == "plan":
        report("Nothing was typed.")
        return 0
    if findings and not args.approved_by.strip():
        raise Stop("a person has to approve the points above: --approved-by")

    entry = ledger.begin(form, others, approved_by=args.approved_by)
    report(f"Entry {entry} started.")
    try:
        interest.enter(screen, plan, rows, report)
    except BaseException:
        report(f"STOPPED while typing. Entry {entry} stays open; look at row {plan.row + 1} before anything else.")
        raise
    report("All amounts were read back. Done was not pressed: look at the statement, press Done, open it again, "
           "then run confirm.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("plan", "type", "confirm", "abandon"))
    parser.add_argument("--client", required=True, help="exactly as in the brackets of the window title")
    parser.add_argument("--form", default="samples/1099-int-fake.json")
    parser.add_argument("--payer-from-row", type=int, default=0,
                        help="for the made-up form: take the payer's name from this row")
    parser.add_argument("--approved-by", default="", help="initials of the person who approved the open points")
    args = parser.parse_args()
    load_dotenv()
    try:
        policy = load_policy("explore.json")
        if args.client not in policy.allowed_clients:
            raise Stop("this client is not listed in explore.json")
        year = json.loads(Path(args.form).read_text(encoding="utf-8"))["year"]
        ledger = Ledger(LEDGER, os.environ.get("UT26_LEDGER_KEY", ""))
        return run(args, Screen(policy.process, args.client, year), ledger)
    except (Stop, NotCleared, LedgerError, ValueError) as reason:
        print(f"STOPPED: {reason}")
        return 2


if __name__ == "__main__":
    sys.exit(main())
