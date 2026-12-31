"""Open the W-2 screen of a test client, add a unit and enter one whole W-2.

    python enter_w2.py plan    --client "..."                      read the W-2s already there and show what would be typed
    python enter_w2.py type    --client "..." --approved-by XY     open W2, add a unit, type, read back
    python enter_w2.py verify  --client "..."                      read the open W-2 again and compare
    python enter_w2.py type    --client "..." --approved-by XY --carried   fill in last year's unit instead of adding one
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
from dataclasses import replace
from pathlib import Path

from dotenv import load_dotenv

import enter_1099_int
from explore import load_policy
from spike import ein, guard, person, records, w2, windows
from spike.entries import Ledger, LedgerError, NotCleared, check_units
from spike.interest import Stop

MAIN_CLASS = "CSIUTW2026"
ADD_UNIT = "Add Unit (Ctrl+A)"
TRACE = Path("sessions/trace.log")  # kept local, like everything in sessions/
PANE_ID = "59664"          # the area with the fields
EIN_OFFSET = [436, 83]     # from its corner, in readings of 2026-12-28 to 12-30 at 125% scaling
TSJ_OFFSET = (1542, 64)    # the text part of the field T, S, left of its arrow


class Missed(Stop):
    """A click on a unit in the menu did not open it."""


class Statement(enter_1099_int.Screen):
    """The statement of box 12 or 14."""
    needed, title, typeable = w2.STATEMENT_COLUMNS, "W-2", w2.TEXT


UNIT_FOLDERS = ("Rent & Royalty", "K1 1041", "K1 1065, 1120S", "Farm")


def trace(text: str) -> None:
    """One line about what is about to be done, for finding out what a crash followed. Never a value or a client's name."""
    TRACE.parent.mkdir(exist_ok=True)
    with TRACE.open("a", encoding="utf-8") as file:
        file.write(f"{time.strftime('%m-%d %H:%M:%S')} {text}\n")


class Screen:
    """The W2 input screen of a running UltraTax."""

    name = "W2"  # as UI Automation reports it
    type_over = w2.TYPE_OVER
    unit_tab = "W2"  # the tab that drops down the menu of units

    def __init__(self, process: str, client: str, year: int):
        self._process, self._client, self._year = process, client, year
        self._statement = Statement(process, client, year)
        self.rows, self.type_into = self._statement.rows, self._statement.type_into

    # What is on screen

    def check(self, statement=False) -> tuple:
        """(process ids, handle of the main window). Raises Stop unless the right client is shown and no
        window is open except, when `statement`, one statement."""
        if not windows.desktop_ready():
            raise Stop("Windows does not draw this desktop: is Remote Desktop minimized?")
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
        for _ in range(6):  # between two fields the keyboard can be in the pane for a moment
            info = windows.focus_within(pids)
            if info.process_id not in pids:
                raise Stop("the keyboard focus left UltraTax")
            if info.automation_id == "1001":  # the text box inside a combo box; the id is on the combo box
                above = windows.parent_infos(info, 1)
                info = above[0] if above else info
            number = info.automation_id or ""  # asked once: the control can be gone the next moment
            if info.control_type != "Pane":
                break
            time.sleep(0.3)
        if not re.fullmatch(r"20[01]\d\d", number):
            if info.control_type != "Button":
                raise Stop(f"the keyboard is in something that is not a field ({info.control_type})")
            return w2.Focus(0, "")
        named = re.match(r"Input screen ([^:]+):", info.name or "")
        if named and named[1] != self.name:
            raise Stop(f"this is screen {named[1]}, not {self.name}")
        record = records.element_record(UIAWrapper(info), include_values=True)
        if record["value"] is None:
            raise Stop(f"field {number} cannot be read")
        return w2.Focus(int(number), record["value"], bool(record["read_only"]))

    # Moving and typing

    def _move(self, keys: str) -> w2.Focus:
        from pywinauto.keyboard import send_keys

        before = self.focus()
        trace(f"{keys} on {self.name} {before.field}")
        send_keys(keys)
        for _ in range(24):  # UltraTax can take more than a second; at the last field the focus does not move
            time.sleep(0.15)
            after = self.focus()
            if after.field != before.field or not before.field:
                break
        return after

    def forward(self) -> w2.Focus:
        return self._move("{TAB}")

    def back(self) -> w2.Focus:
        return self._move("+{TAB}")

    def _pane(self):
        from pywinauto import Desktop

        _, handle = self.check()
        main = Desktop(backend="uia").window(handle=handle).wrapper_object()
        panes = [e.rectangle() for e in main.descendants(control_type="Pane") if e.element_info.automation_id == PANE_ID]
        if len(panes) != 1:
            raise Stop("the input area was not found")
        return main, panes[0]

    def _unit_menu(self):
        """Click the open W2 tab, which drops down the menu of units. Its handle, or None when none comes."""
        self._click("TabItem", self.unit_tab)
        for _ in range(16):
            menus = [w for w in windows.visible_windows(self._pids) if w[1] == "#32768"]
            if menus:
                time.sleep(0.3)
                return menus[0][0] if len(menus) == 1 else None
            time.sleep(0.25)
        return None

    def open_unit(self, place: int, count=None, ticked=None):
        """Open the W-2 at `place` in the menu, 0 being the first. Returns the number of units, or None when there
        is no menu. Raises Stop when that number, or the unit that was open, is not the one expected."""
        from pywinauto import mouse

        menu = self._unit_menu() or self._unit_menu()  # now and then it does not come; a single unit has none
        if menu is None:
            if count is not None:  # with fewer units than there are, a duplicate would go unnoticed
                raise Stop("the menu of units did not come: not every unit was read")
            return None
        found, open_now = w2.unit_places(windows.menu_items(menu))
        if count == found and ticked and open_now == ticked - 1:
            from pywinauto.keyboard import send_keys

            send_keys("{ESC}")  # the menu that was opened just now
            time.sleep(0.8)
            raise Missed("the W-2 units changed while they were read: the last one was not opened")
        if count not in (None, found) or ticked not in (None, open_now) or not 0 <= place < found:
            raise Stop("the W-2 units changed while they were read")
        point, line = windows.menu_point(menu, place), windows.menu_point(menu, found - 1)
        if not point or not line or point[1] > line[1]:
            raise Stop("the place of a W-2 unit in the menu is not certain")
        windows.click(point)
        time.sleep(1)
        return found

    def read_units(self):
        """Every W-2 there is, whoever entered it, as entries.check_units wants them. None when they cannot be
        listed. Opens each one; types nothing."""
        units, count, missed = [], None, 0
        while count is None or len(units) < count:
            try:
                count = self.open_unit(len(units), count, len(units) - 1 if units else None)
            except Missed:  # so the unit before was read twice: read the last one again
                missed += 1
                if missed > 2:
                    raise
                units.pop()
                continue
            if count is None:
                return None
            units.append(self._read_unit())
        return units

    def click_ein(self) -> w2.Focus:
        """Click the EIN at its place on the top of the screen, for units where Shift+Tab passes it by."""
        _, pane = self._pane()
        return self.click_field((pane.left + EIN_OFFSET[0] + 40, pane.top + EIN_OFFSET[1] + 14), w2.EIN)

    def _read_unit(self) -> dict:
        self.go_to_top()
        top = self.focus()
        recipient = top.value if top.field == w2.TSJ else ""
        main, _ = self._pane()
        shown = self.click_ein()
        if shown.field != w2.EIN:
            raise Stop("the EIN of a W-2 unit cannot be read")
        seen = {}
        for _ in range(20):
            now = self.forward()
            seen[now.field] = now.value
            if now.field >= w2.BOXES["2"]:
                break
        else:
            raise Stop("the boxes of a W-2 unit cannot be reached")
        # Tab passes by a name carried over from last year; the status bar names the unit as well.
        name = seen.get(w2.EMPLOYER["name"])
        if name is None:
            bars = [b.children() for b in main.descendants(control_type="StatusBar")]
            name = bars[0][1].element_info.name if len(bars) == 1 and len(bars[0]) > 1 else ""
        return w2.as_unit(recipient, shown.value, name, seen)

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
        windows.click(point)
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
        until = time.time() + 7  # one with lines can take more than 3 s; Ctrl+E meanwhile would open it twice
        while time.time() < until:
            if self.statement_is_open():
                time.sleep(0.5)
                return w2.Focus(field, "")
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
        trace("click a field")
        windows.click(point)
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
        for _ in range(8):  # UltraTax can be slow to show the last characters
            time.sleep(0.3)
            now = self.focus()
            if now.field != field or not w2.partly(now.value, text):
                break
        if now.field != field:
            raise Stop(f"the keyboard left field {field} while typing")
        return now.value

    def _click(self, kind: str, name: str, statement=False) -> None:
        """Click the one control of this kind and name. Move the pointer away when something lies over the line,
        such as the tooltip that UltraTax shows on a folder. Nothing is clicked until the line itself is on top."""
        for attempt in range(4):
            try:
                return self._click_once(kind, name, statement)
            except Stop as reason:
                if statement or attempt == 3 or "the click would land on" not in str(reason):
                    raise
                from pywinauto import mouse

                _, pane = self._pane()
                mouse.move(coords=(pane.left + 30, pane.top + 30))  # UltraTax's tooltip goes when the pointer leaves
                time.sleep(1.5)

    def _click_once(self, kind: str, name: str, statement=False) -> None:
        """Click the one control of this kind and name, after making sure it is what lies there."""
        from pywinauto import Desktop, mouse

        _, handle = self.check(statement)
        main = Desktop(backend="uia").window(handle=handle).wrapper_object()
        found = [e for e in main.descendants(control_type=kind)
                 if " ".join((e.element_info.name or "").split()) == name]
        if len(found) != 1:
            raise Stop(f"{kind} {name!r} was found {len(found)} times")
        record = records.info_record(found[0].element_info)
        if kind == "TreeItem":
            self._scroll_tree_to(main, found[0])
        for _ in range(3):  # Windows can take a moment to bring UltraTax to the front
            if not statement:
                main.set_focus()
                time.sleep(0.4)
            rect = found[0].rectangle()
            point = (rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2
            reason = guard.hit_refusal(record, [records.info_record(i) for i in windows.infos_at(*point)])
            if not reason:
                break
        if reason:
            raise Stop(f"{name}: {reason}")
        trace(f"click {kind} {name if kind != 'TreeItem' or name in UNIT_FOLDERS else 'line'}")
        windows.click(point)
        # UltraTax crashed three times while a screen was being replaced: leave it alone until that is done, instead
        # of asking Windows for its controls at once. Whether that was the cause is not known.
        time.sleep(1.6 if kind in ("TabItem", "TreeItem") else 0.8)
        trace("  clicked")

    # Opening things

    def _scroll_tree_to(self, main, line) -> None:
        """Turn the mouse wheel over the tree until the line is in view: a line out of view has no size."""
        from pywinauto import mouse

        for _ in range(40):
            if line.rectangle().width():
                return
            lines = main.descendants(control_type="TreeItem")
            shown = [i for i, e in enumerate(lines) if e.rectangle().width()]
            if not shown:
                return
            over = lines[shown[len(shown) // 2]].rectangle()
            main.set_focus()
            mouse.scroll(coords=((over.left + over.right) // 2, (over.top + over.bottom) // 2),
                         wheel_dist=1 if lines.index(line) < shown[0] else -1)
            time.sleep(0.3)

    def _tree(self) -> list:
        """(name, left edge) of every line of the tree."""
        from pywinauto import Desktop

        _, handle = self.check()
        main = Desktop(backend="uia").window(handle=handle).wrapper_object()
        return [(" ".join((e.element_info.name or "").split()), e.rectangle().left)
                for e in main.descendants(control_type="TreeItem")]

    def go_elsewhere(self) -> None:
        """Open Itemized Deductions, so that the screen wanted next is shown anew. Many units above it can push its line
        to the edge of the tree, where UltraTax's tooltip covers it or the screen opens without the keyboard."""
        for attempt in range(3):
            try:
                self._click_once("TreeItem", "Itemized Deductions")  # no use trying again before the units are folded
                if self._wait_for_screen(seconds=5) == "A":
                    return
                reason = "Itemized Deductions did not open"
            except Stop as stop:
                reason = str(stop)
            if attempt < 2:
                self._fold_units()
        raise Stop(reason)

    def _fold_units(self) -> None:
        """Close the folders of the tree that show their units. Types nothing."""
        from pywinauto import mouse

        _, pane = self._pane()
        mouse.move(coords=(pane.left + 30, pane.top + 30))  # the tooltip goes when the pointer leaves
        time.sleep(1.5)
        for folder in UNIT_FOLDERS:
            lines = self._tree()
            if any(name == folder and below[1] > left for (name, left), below in zip(lines, lines[1:])):
                self._click("TreeItem", folder)
                time.sleep(1)

    def open_w2(self) -> None:
        """Go to Income > W2. Leaving for another folder first makes UltraTax show the screen anew."""
        self.go_elsewhere()
        self._click("TreeItem", "Income")
        if self._wait_for_screen(other_than="A") != "W2":
            self._click("TabItem", "W2")
            if self._wait_for_screen(other_than="A") != "W2":
                raise Stop("the W2 screen did not open")
        if self.focus().field not in (w2.TSJ, w2.EIN):  # the first unit is filled in: see go_to_top
            self.go_to_top()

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

    def read_person(self) -> person.Return:
        """Filing status, names and last four digits of the SSNs, from General > 1040. Types nothing."""
        return General(self._process, self._client, self._year).read()

    def add_unit(self) -> None:
        self._click("Button", ADD_UNIT)
        self.check()

    def go_to_top(self) -> None:
        """Back to the first section of the same unit. Leaving the screen would not do: UltraTax comes back to
        the first unit, and the units cannot be told apart in their menu."""
        self._click("TabItem", "General Info")
        if self.focus().field in (w2.TSJ, w2.EIN):
            return
        # T, S, the EIN and the name are filled, so the keyboard went on to the fields below: click instead.
        if self.click_ein().field != w2.EIN or self.go_to_tsj().field != w2.TSJ:
            raise Stop("the top of the W-2 cannot be reached: open this unit by hand, then run verify")

    def accept_overrule(self, entries: dict, leave=False, statement=False, allowed=None) -> bool:
        """Press OK on UltraTax's Overrule notice, only if it tells of an amount in `entries`, or if `allowed`
        says yes to its text. With `leave`, go out of the field first, which is when the notice comes. False when there is none."""
        from pywinauto import Desktop
        from pywinauto.keyboard import send_keys

        if leave:
            send_keys("{TAB}")
        for _ in range(12 if leave or allowed else 1):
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
        if len(shown) != 1 or len(buttons) != 1 or not any(allowed(t) if allowed else w2.overrule_allowed(t, entries, self.type_over) for t in texts):
            raise Stop("an Overrule notice about something else than an amount of this form: a person has to read it")
        buttons[0].invoke()
        time.sleep(0.8)
        self.check(statement)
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

    def _press_done(self) -> None:
        """Press Done and wait until the statement is gone. Now and then the first click does not close it."""
        for _ in range(2):
            self._click("Button", "Done", statement=True)
            for _ in range(10):
                if not self.statement_is_open():
                    return
                time.sleep(0.25)
        raise Stop("the statement did not close after Done")

    def leave_statement(self) -> None:
        """Press Done on a statement that a stop left open. What it holds is checked when it is opened again."""
        self._press_done()
        if self.focus().field not in w2.STATEMENTS:
            raise Stop("the keyboard did not come back to a field with a statement")

    def close_statement(self, field: int) -> None:
        self._press_done()
        if self.focus().field != field:
            raise Stop("the keyboard did not come back to the field of the statement")


class General(Screen):
    """General > 1040, for reading whose tax return this is."""
    name = "1040"

    def read(self) -> person.Return:
        self.go_elsewhere()
        self._click("TreeItem", "General")
        if self._wait_for_screen(other_than="A") != self.name:
            self._click("TabItem", self.name)
            if self._wait_for_screen(other_than="A") != self.name:
                raise Stop("the screen 1040 did not open")
        for _ in range(2):  # now and then the first click is lost
            self._click("TabItem", "Filing Status")
            top = self.focus()
            if top.field == person.STATUS:
                break
        else:
            raise Stop("the filing status cannot be reached")
        points, shown = self.places(person.BESIDE), {}
        for field, point in points.items():
            now = self.click_field(point, field)
            if now.field != field:
                raise Stop(f"a click for field {field} of screen 1040 reached {now.field}")
            shown[field] = person.last_four(now.value) if field in (20010, 20036) else now.value.strip()
        people = [person.Person(shown[f["first"]], shown[f["last"]], shown[f["ssn"]]) for f in person.FIELDS.values()]
        return person.Return(top.value.strip()[:1], *people)


def check_person(args, data, screen, report) -> None:
    """Raises Stop unless the form belongs to the person on this tax return. Used by every entry script."""
    findings = person.compare(data["recipient"], person.told(data), screen.read_person())
    _show(person.approve(findings) if args.person_checked else findings, report)
    if not findings:
        report("Name, SSN and filing status fit this client.")


def run(args, data, screen, ledger, report=print) -> int:
    form, entries, statements = w2.load(data, args.client)
    if args.command == "verify":
        entry = ledger.open_entry(form)
        screen.go_to_top()
        _finish(screen, ledger, entry, entries, statements, report, args.carried)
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
        settled = w2.read_carried(screen, entries, begun=True) if args.carried else None
        return _enter_and_check(screen, ledger, entry, entries, statements, report, settled=settled)
    if args.command == "abandon":
        ledger.abandon(ledger.open_entry(form))
        report("Abandoned. This was not checked in UltraTax: the half-typed unit must have been deleted by a person.")
        return 0

    findings = ein.check_source(form.ein, form.name) + w2.check_sums(data) + ledger.check(form)
    if w2.schedule_1a(data):
        findings.append(ein.Finding(ein.REVIEW, "schedule-1a", "the qualified tips and overtime are not typed here: "
                                    "run enter_schedule_1a.py after this"))
    report("To type into last year's unit, where it is not there yet:" if args.carried else "To type into a new W-2 unit:")
    for item in sorted(entries.values(), key=lambda e: e.field):
        report(f"  {item.label}: {item.text}")
    for field, lines in statements.items():
        for line in lines:
            report(f"  {w2.STATEMENTS[field]} statement: {', '.join(line.values())}")
    _show(findings, report)
    if args.command == "type" and not args.approved_by.strip():
        raise Stop("a person has to approve the points above: --approved-by")
    check_person(args, data, screen, report)
    screen.check()
    screen.open_w2()
    units = screen.read_units()
    for number, unit in enumerate(units or (), 1):
        last = "".join(c for c in unit["ein"] if c.isdigit())[-4:]
        report(f"  W-2 {number} in UltraTax: {unit['name'] or 'no name'}, EIN {'*****' + last if last else 'blank'}, "
               f"box 1 {unit.get('amounts', {}).get('Box 1', 'not read').strip() or 'blank'}")
    findings, place = check_units(form, units), None
    if args.carried:
        place = w2.unit_to_fill(form, units)
        findings = [f for f in findings  # all but the one that says to fill in this very unit
                    if not (f.code == "empty-unit" and f.message.startswith(f"unit {place + 1} "))]
    if not args.units_checked:
        findings = [replace(f, level=ein.STOP) if f.code in w2.ABOUT_UNITS else f for f in findings]
    _show(findings, report)
    settled = None
    if args.carried:
        screen.open_unit(place, len(units))
        settled = w2.read_carried(screen, entries)
        report(f"  W-2 {place + 1} was carried over from last year; already there and right: "
               + ", ".join(entries[f].label for f in sorted(settled)))
    if args.command == "plan":
        report("Nothing was typed.")
        return 0
    entry = ledger.begin(form, units, approved_by=args.approved_by)
    report(f"Entry {entry} started.")
    return _enter_and_check(screen, ledger, entry, entries, statements, report, new=not args.carried, settled=settled)


def _show(findings: list, report) -> None:
    for finding in findings:
        report(f"  {finding.level.upper()}: {finding.message}")
    if any(f.level == ein.STOP for f in findings):
        raise Stop("see STOP above")


def _enter_and_check(screen, ledger, entry, entries, statements, report, new=False, settled=None) -> int:
    try:
        if new:
            screen.add_unit()
        elif settled is not None:
            screen.go_to_top()
        w2.enter(screen, entries, statements, report, settled)
        report("Reading it back:")
        screen.go_to_top()
        _finish(screen, ledger, entry, entries, statements, report, settled is not None)
    except BaseException:
        report(f"STOPPED. Entry {entry} stays open: a person has to look at the W-2 before anything else.")
        raise
    return 0


def _finish(screen, ledger, entry, entries, statements, report, carried=False) -> None:
    extra = w2.verify(screen, entries, statements, report, carried)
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
    parser.add_argument("--units-checked", action="store_true",
                        help="a person looked at the W-2s of the same employer, or without one, and wants another unit")
    parser.add_argument("--carried", action="store_true",
                        help="fill in the unit carried over from last year instead of adding one")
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
    except (Stop, NotCleared, LedgerError, ValueError, KeyError, RuntimeError) as reason:  # RuntimeError: no desktop to click on
        print(guard.mask(f"STOPPED: {reason}"))
        return 2


if __name__ == "__main__":
    sys.exit(main())
