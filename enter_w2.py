"""Open the W-2 screen of a test client, add a unit and enter one whole W-2.

    python enter_w2.py plan    --client "..."                      read only: show what would be typed
    python enter_w2.py type    --client "..." --approved-by XY     open W2, add a unit, type, read back
    python enter_w2.py verify  --client "..."                      read the open W-2 again and compare
    python enter_w2.py abandon --client "..."                      a person deleted the half-typed unit

`type` clicks Income, W2 and Add Unit, types into blank fields, fills the statements of boxes 12 and 14 and
presses their Done button. It never deletes or overwrites, and stops on any window it did not open itself.
Nobody may use mouse or keyboard meanwhile. Rules: spike/w2.py, spike/entries.py, spike/ein.py.
"""
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

import enter_1099_int
from explore import load_policy
from spike import ein, guard, records, w2, windows
from spike.entries import Ledger, LedgerError, NotCleared, check_units
from spike.interest import Stop

MAIN_CLASS = "CSIUTW2026"
ADD_UNIT = "Add Unit (Ctrl+A)"
PANE_ID = "59664"          # the area with the fields
EIN_OFFSET = [436, 83]     # from its corner, in readings of 2026-12-28 to 12-30 at 125% scaling
TSJ_OFFSET = (1542, 64)    # the text part of the field T, S, left of its arrow


class Statement(enter_1099_int.Screen):
    """The statement of box 12 or 14."""
    needed, title, typeable = w2.STATEMENT_COLUMNS, "W-2", w2.TEXT


class Screen:
    """The W2 input screen of a running UltraTax."""

    def __init__(self, process: str, client: str, year: int):
        self._process, self._client, self._year = process, client, year
        self._statement = Statement(process, client, year)
        self.rows, self.type_into = self._statement.rows, self._statement.type_into

    # What is on screen

    def check(self, statement=False) -> tuple:
        """(process ids, handle of the main window). Raises Stop unless the right client is shown and no
        window is open except, when `statement`, one statement."""
        pids = windows.process_ids(self._process) if not getattr(self, "_pids", None) else self._pids
        shown = windows.visible_windows(pids) if pids else []
        main = [w for w in shown if w[1] == MAIN_CLASS]
        others = [w for w in shown if w[1] != MAIN_CLASS]
        if len(main) != 1:
            raise Stop("UltraTax is not running, or shows more than one main window")
        title = main[0][2]
        if not title.startswith(f"{self._year} UltraTax") or f"[{self._client}]" not in title:
            raise Stop("the window title does not name this year and client")
        if windows.is_minimized(main[0][0]):
            raise Stop("UltraTax is minimized")
        if len(others) != (1 if statement else 0):
            raise Stop("unexpected windows in UltraTax: " + (", ".join(guard.mask(w[2]) or w[1] for w in others) or "none"))
        self._pids = pids
        return pids, main[0][0]

    def focus(self) -> w2.Focus:
        from pywinauto.controls.uiawrapper import UIAWrapper

        pids, _ = self.check()
        info = windows.focus_within(pids)
        if info.process_id not in pids:
            raise Stop("the keyboard focus left UltraTax")
        if info.automation_id == "1001":  # the text box inside a combo box; the id is on the combo box
            above = windows.parent_infos(info, 1)
            info = above[0] if above else info
        if not re.fullmatch(r"200\d\d", info.automation_id or ""):
            if info.control_type != "Button":
                raise Stop(f"the keyboard is in something that is not a field ({info.control_type})")
            return w2.Focus(0, "")
        named = re.match(r"Input screen ([^:]+):", info.name or "")
        if named and named[1] != "W2":
            raise Stop(f"this is screen {named[1]}, not W2")
        record = records.element_record(UIAWrapper(info), include_values=True)
        if record["value"] is None:
            raise Stop(f"field {info.automation_id} cannot be read")
        return w2.Focus(int(info.automation_id), record["value"], bool(record["read_only"]))

    # Moving and typing

    def _move(self, keys: str) -> w2.Focus:
        from pywinauto.keyboard import send_keys

        before = self.focus()
        send_keys(keys)
        for _ in range(10):  # a slow field gets a moment; at the last field the focus does not move
            time.sleep(0.15)
            after = self.focus()
            if after.field != before.field or not before.field:
                break
        return after

    def forward(self) -> w2.Focus:
        return self._move("{TAB}")

    def back(self) -> w2.Focus:
        return self._move("+{TAB}")

    def go_to_tsj(self) -> w2.Focus:
        """Click into T, S. Tab does not reach it, and it has no control of its own until it is active, so
        its place is known only from readings: used only while the EIN lies exactly where it did then."""
        from pywinauto import Desktop, mouse

        _, handle = self.check()
        ein_rect = records.info_record(windows.focused_info())["rect"]
        main = Desktop(backend="uia").window(handle=handle).wrapper_object()
        panes = [e.rectangle() for e in main.descendants(control_type="Pane") if e.element_info.automation_id == PANE_ID]
        if len(panes) != 1 or ein_rect is None:
            raise Stop("the input area was not found")
        left, top = panes[0].left, panes[0].top
        if [ein_rect[0] - left, ein_rect[1] - top] != EIN_OFFSET:
            raise Stop("the W2 screen is laid out differently than when it was read, so T, S cannot be found")
        point = left + TSJ_OFFSET[0], top + TSJ_OFFSET[1]
        if not any(i.automation_id == PANE_ID for i in windows.infos_at(*point)):
            raise Stop("something covers the field T, S")
        mouse.click(coords=point)
        time.sleep(0.5)
        return self.focus()

    def places(self, offsets: dict) -> dict:
        """Screen points of fields, given how far each lies from the active one."""
        info = windows.focused_info()
        if info.automation_id == "1001":
            info = windows.parent_infos(info, 1)[0]
        rect = records.info_record(info)["rect"]
        x, y = (rect[0] + rect[2]) // 2, (rect[1] + rect[3]) // 2
        return {field: (x + dx, y + dy) for field, (dx, dy) in offsets.items()}

    def click_statement(self, point: tuple, field: int) -> w2.Focus:
        """Click a field whose statement holds lines. UltraTax then opens the statement by itself, a moment later."""
        self._click_point(point)
        for _ in range(12):
            try:
                self.check(statement=True)
                time.sleep(0.5)
                return w2.Focus(field, "")
            except Stop:
                time.sleep(0.25)
        self.open_statement(field)
        return w2.Focus(field, "")

    def click_field(self, point: tuple, field: int) -> w2.Focus:
        self._click_point(point)
        return self.focus()

    def _click_point(self, point: tuple) -> None:
        from pywinauto import mouse

        self.check()
        if not any(i.automation_id == PANE_ID for i in windows.infos_at(*point)):
            raise Stop("something covers the field, or it is out of view")
        mouse.click(coords=point)
        time.sleep(0.5)

    def type_text(self, field: int, text: str, over="") -> str:
        """Type into the active field, which must be blank or show exactly `over`."""
        from pywinauto.keyboard import send_keys

        if not w2.TEXT.fullmatch(text):
            raise Stop("this text is not one that may be typed")
        now = self.focus()
        if now.field != field or now.value.strip() != over.strip():
            raise Stop(f"field {field} is not the field in front, or holds something unexpected")
        if over:
            send_keys("{HOME}+{END}")
        send_keys(text, with_spaces=True)
        time.sleep(0.3)
        now = self.focus()
        if now.field != field:
            raise Stop(f"the keyboard left field {field} while typing")
        return now.value

    def _click(self, kind: str, name: str, statement=False) -> None:
        """Click the one control of this kind and name, after making sure it is what lies there."""
        from pywinauto import Desktop, mouse

        _, handle = self.check(statement)
        main = Desktop(backend="uia").window(handle=handle).wrapper_object()
        found = [e for e in main.descendants(control_type=kind)
                 if " ".join((e.element_info.name or "").split()) == name]
        if len(found) != 1:
            raise Stop(f"{kind} {name!r} was found {len(found)} times")
        if not statement:
            main.set_focus()
            time.sleep(0.3)
        record, rect = records.info_record(found[0].element_info), found[0].rectangle()
        point = (rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2
        reason = guard.hit_refusal(record, [records.info_record(i) for i in windows.infos_at(*point)])
        if reason:
            raise Stop(f"{name}: {reason}")
        mouse.click(coords=point)
        time.sleep(0.8)

    # Opening things

    def open_w2(self) -> None:
        """Go to Income > W2. Leaving for another folder first makes UltraTax show the screen anew."""
        self._click("TreeItem", "Itemized Deductions")
        if self._wait_for_screen() != "A":
            raise Stop("Itemized Deductions did not open")
        self._click("TreeItem", "Income")
        if self._wait_for_screen(other_than="A") != "W2":
            self._click("TabItem", "W2")
            if self._wait_for_screen(other_than="A") != "W2":
                raise Stop("the W2 screen did not open")
        if self.focus().field not in (w2.TSJ, w2.EIN):
            raise Stop("the W2 screen did not open at its top")

    def _wait_for_screen(self, other_than="", seconds=8) -> str:
        """The name of the input screen whose field gets the keyboard, or "" when none does in time."""
        until = time.time() + seconds
        while time.time() < until:
            pids, _ = self.check()
            info = windows.focused_info()
            chain = [info] + (windows.parent_infos(info, 1) if info.automation_id == "1001" else [])
            named = [m[1] for i in chain if (m := re.match(r"Input screen ([^:]+):", i.name or ""))]
            if info.process_id in pids and named and named[0] != other_than:
                return named[0]
            time.sleep(0.3)
        return ""

    def add_unit(self) -> None:
        self._click("Button", ADD_UNIT)
        self.check()

    def go_to_top(self) -> None:
        """Back to the first section of the same unit. Leaving the screen would not do: UltraTax comes back to
        the first unit, and the units cannot be told apart in their menu."""
        self._click("TabItem", "General Info")
        if self.focus().field not in (w2.TSJ, w2.EIN):
            raise Stop("the top of the W-2 cannot be reached: open this unit by hand, then run verify")

    def accept_overrule(self, entries: dict, leave=False) -> bool:
        """Press OK on UltraTax's Overrule notice, only if it tells of an amount in `entries`. With `leave`, go
        out of the field first, which is when the notice comes. False when there is none."""
        from pywinauto import Desktop
        from pywinauto.keyboard import send_keys

        if leave:
            send_keys("{TAB}")
        for _ in range(12 if leave else 1):
            shown = [w for w in windows.visible_windows(windows.process_ids(self._process)) if w[2] == "Overrule"]
            if shown:
                break
            time.sleep(0.25)
        if not shown:
            return False
        dialog = Desktop(backend="uia").window(handle=shown[0][0]).wrapper_object()
        inside = dialog.descendants()
        texts = [" ".join((e.element_info.name or "").split()) for e in inside]
        buttons = [e for e in inside if e.element_info.automation_id == "button_OK"]
        if len(shown) != 1 or len(buttons) != 1 or not any(w2.overrule_allowed(t, entries) for t in texts):
            raise Stop("an Overrule notice about something else than the form's boxes 3 to 6 and 16: a person has to read it")
        buttons[0].invoke()
        time.sleep(0.8)
        self.check()
        return True

    def open_statement(self, field: int) -> None:
        from pywinauto.keyboard import send_keys

        if self.focus().field != field:
            raise Stop("the statement can only be opened from its own field")
        send_keys("^e")
        for _ in range(20):
            time.sleep(0.25)
            try:
                self.check(statement=True)
                break
            except Stop:
                continue
        self.check(statement=True)
        time.sleep(0.5)

    def add_line(self) -> dict:
        lines = self._statement.rows(add_line=True)
        if len(lines) != 1:
            raise Stop("the statement has no line for adding an item")
        return lines[0]

    def statement_is_open(self) -> bool:
        try:
            self.check(statement=True)
        except Stop:
            return False
        return True

    def leave_statement(self) -> None:
        """Press Done on a statement that a stop left open. What it holds is checked when it is opened again."""
        self._click("Button", "Done", statement=True)
        if self.focus().field not in w2.STATEMENTS:
            raise Stop("the keyboard did not come back to a field with a statement")

    def close_statement(self, field: int) -> None:
        self._click("Button", "Done", statement=True)
        if self.focus().field != field:
            raise Stop("the keyboard did not come back to the field of the statement")


def run(args, data, screen, ledger, report=print) -> int:
    form, entries, statements = w2.load(data, args.client)
    if args.command == "verify":
        entry = ledger.open_entry(form)
        screen.go_to_top()
        _finish(screen, ledger, entry, entries, statements, report)
        return 0
    if args.command == "resume":
        entry = ledger.open_entry(form)
        if not args.approved_by.strip():
            raise Stop("a person has to look at the open unit first: --approved-by")
        if screen.statement_is_open():
            screen.leave_statement()
            report("  A half-filled statement was open: Done pressed, to go on with it later")
        if screen.accept_overrule(entries):
            report("  Overrule notice about a box of this form: OK pressed")
        screen.go_to_top()
        top = screen.focus()
        if top.field != w2.TSJ or not w2.matches(entries[w2.TSJ], top.value):
            raise Stop("the open W-2 is not the one this script began")
        return _enter_and_check(screen, ledger, entry, entries, statements, report)
    if args.command == "abandon":
        ledger.abandon(ledger.open_entry(form))
        report("Abandoned. This was not checked in UltraTax: the half-typed unit must have been deleted by a person.")
        return 0

    # The units already there cannot be listed: their menu has no names (atlas/navigation.md).
    findings = (ein.check_source(form.ein, form.name) + w2.check_sums(data) + ledger.check(form)
                + check_units(form, None))
    report("To type into a new W-2 unit:")
    for item in sorted(entries.values(), key=lambda e: e.field):
        report(f"  {item.label}: {item.text}")
    for field, lines in statements.items():
        for line in lines:
            report(f"  {w2.STATEMENTS[field]} statement: {', '.join(line.values())}")
    for finding in findings:
        report(f"  {finding.level.upper()}: {finding.message}")
    if any(f.level == ein.STOP for f in findings):
        raise Stop("see STOP above")
    screen.check()
    if args.command == "plan":
        report("Nothing was clicked or typed.")
        return 0
    if not args.approved_by.strip():
        raise Stop("a person has to approve the points above: --approved-by")

    screen.open_w2()
    entry = ledger.begin(form, None, approved_by=args.approved_by)
    report(f"Entry {entry} started.")
    return _enter_and_check(screen, ledger, entry, entries, statements, report, new=True)


def _enter_and_check(screen, ledger, entry, entries, statements, report, new=False) -> int:
    try:
        if new:
            screen.add_unit()
        w2.enter(screen, entries, statements, report)
        report("Reading it back:")
        screen.go_to_top()
        _finish(screen, ledger, entry, entries, statements, report)
    except BaseException:
        report(f"STOPPED. Entry {entry} stays open: a person has to look at the W-2 before anything else.")
        raise
    return 0


def _finish(screen, ledger, entry, entries, statements, report) -> None:
    extra = w2.verify(screen, entries, statements, report)
    if extra:
        report(f"  REVIEW: fields filled although nothing was typed there: {', '.join(map(str, extra))}")
    ledger.finish(entry)
    report(f"The W-2 is in UltraTax. Entry {entry} is finished.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=("plan", "type", "resume", "verify", "abandon"))
    parser.add_argument("--client", required=True, help="exactly as in the brackets of the window title")
    parser.add_argument("--form", default="samples/w2-fake.json")
    parser.add_argument("--approved-by", default="", help="initials of the person who approved the open points")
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
    except (Stop, NotCleared, LedgerError, ValueError, KeyError) as reason:
        print(guard.mask(f"STOPPED: {reason}"))
        return 2


if __name__ == "__main__":
    sys.exit(main())
