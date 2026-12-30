"""Enter one Schedule K-1 (Form 1065, 1120S or 1041) on a test client, as a unit of its folder, and read it back.

    python enter_k1.py plan    --client "..." --form F                     read the units, show what would be typed
    python enter_k1.py type    --client "..." --form F --approved-by XY    fill in last year's unit or add one
    python enter_k1.py resume  --client "..." --form F --approved-by XY    go on after a stop
    python enter_k1.py verify  --client "..." --form F                     read it again and finish the entry
    python enter_k1.py abandon --client "..." --form F                     a person removed what was typed

It never deletes or overwrites. Nobody may use mouse or keyboard meanwhile. Rules: spike/k1.py.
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
import enter_form
import enter_w2
from explore import load_policy
from spike import broker, ein, guard, k1, screens, windows
from spike.entries import Ledger, LedgerError, NotCleared
from spike.interest import Stop


class Screen(enter_form.Screen):
    """The screens of one K-1 folder."""

    def __init__(self, process: str, client: str, year: int, kind: k1.Kind):
        super().__init__(process, client, year, kind.pages[0])
        self.kind = kind

    def unit_names(self) -> list:
        """The units below the folder, as the tree shows them. A click on the folder opens or closes it in turn."""
        for attempt in range(3):
            lines = self._tree()
            at = [i for i, (name, _) in enumerate(lines) if name == self.kind.folder]
            if len(at) != 1:
                raise Stop(f"the folder {self.kind.folder} was not found")
            names = []
            for name, left in lines[at[0] + 1:]:
                if left <= lines[at[0]][1]:
                    break
                names.append(name)
            if names or attempt == 2:
                if any(not re.match(r"\d+( |$)", n) for n in names):
                    raise Stop("a line below the folder is not a unit")
                return names
            self._click("TreeItem", self.kind.folder)
            time.sleep(0.5)
        return []

    def add_unit(self) -> None:
        """Add a unit. UltraTax sometimes misses the click, and the last unit then stays open; a new one opens on its
        blank EIN. The tree does not tell: it lists a unit only once something was typed."""
        for _ in range(2):
            super().add_unit()
            until = time.time() + 8  # a second click on a blank new unit adds nothing
            while time.time() < until:
                if self._is_new():
                    return
                time.sleep(0.5)
        raise Stop("no unit was added: nothing was typed")

    def _is_new(self) -> bool:
        now = self.focus()
        return now.field == self.kind.head["ein"] and not now.value.strip()

    def open_unit_named(self, name: str) -> None:
        """Open the unit from the tree, on its first screen."""
        self.show(0)
        if name not in self.unit_names():
            raise Stop("a unit is not in the tree any more")
        self._click("TreeItem", name)
        self._wait_for_screen()
        self.show(0)

    def _tab_is_open(self, name: str) -> bool:
        """Whether the tab of this screen is the selected one. The keyboard would not tell: some screens open on a
        button, which names no screen."""
        main, _ = self._pane()
        found = [e for e in main.descendants(control_type="TabItem")
                 if " ".join((e.element_info.name or "").split()) == name]
        if len(found) != 1:
            raise Stop(f"the tab {name} was found {len(found)} times")
        return bool(found[0].is_selected())

    def _bring_tab(self, name: str) -> None:
        """Scroll the row of tabs until this one lies wholly inside it. UltraTax names the two buttons the wrong way
        round: Less shows the tabs further right, by a whole page, and More goes back."""
        for _ in range(4):
            main, _ = self._pane()
            places = {" ".join((e.element_info.name or "").split()): e.rectangle() for kind in ("TabItem", "Button")
                      for e in main.descendants(control_type=kind) if e.element_info.name}
            tab, more = places.get(name), places.get("More")
            if tab is None:
                raise Stop(f"the tab {name} was not found")
            if more is None or tab.width() and tab.right <= more.left + 2:
                return
            names = [n for n, r in places.items() if r.width() and more.left - 2 > r.left and abs(r.top - more.top) < 6]
            order = [t.name for t in self.kind.pages]
            shown = [order.index(n) for n in names if n in order]
            self._click("Button", "More" if not tab.width() and shown and order.index(name) < min(shown) else "Less")
        raise Stop(f"the tab {name} could not be scrolled into view")

    def show(self, page: int) -> None:
        """Go to a screen of the open unit. The tab of the open screen is not clicked: that drops down its menu."""
        self.layout = self.kind.pages[page]
        self.name, self.type_over = self.layout.name, self.layout.type_over
        if not self._tab_is_open(self.layout.tab):
            self._bring_tab(self.layout.tab)
            for attempt in range(3):  # now and then a click is lost; it is repeated only while the tab is not open
                self._click("TabItem", self.layout.tab)
                until = time.time() + 4
                while time.time() < until:
                    if self._tab_is_open(self.layout.tab):
                        return
                    time.sleep(0.3)
            raise Stop(f"the screen {self.name} did not open")

    def open_part(self, part: str) -> None:
        """Open a statement of the open screen: from its field with Tab, with a click once Tab passes it by, or from
        its button."""
        import enter_1099  # which itself needs this module

        place = self.kind.parts[part]
        field, target = place.sheet.field, None
        self._statement = enter_1099.Statement(self._process, self._client, self._year, place.sheet, part)
        for name in ("rows", "all_rows", "activate", "add_row", "type_into"):
            setattr(self, name, getattr(self._statement, name))

        def reached(target):
            if self.focus().field != target:
                return False
            label = re.sub(r"data is .*", "", windows.focused_info().name or "") if not target else ""
            return bool(target) or place.button in label

        for target in (field, place.anchor) if field else (0, 0):
            self.go_to_top()
            for _ in range(90):
                if reached(target):
                    if target == field:
                        self.open_statement(field)
                    else:
                        self.click_statement(self.places({field: place.way})[field], field)
                    return
                if field and target == field and self.focus().field > field:
                    break
                self.forward()
        raise Stop(f"the statement {part} was not reached")

    def open_folder(self) -> None:
        self.layout = self.kind.pages[0]
        self.name = self.layout.name
        self.open()

    def head(self) -> dict:
        """field -> value of the few fields that tell units apart: read by clicks, which is faster than Tab. Nothing is
        typed, so a click that was lost, or that the screen moved away from, is repeated from the top."""
        for last in (False, False, True):
            try:
                return self._head_once()
            except Stop:
                if last:
                    raise
                time.sleep(0.5)

    def _head_once(self) -> dict:
        self.go_to_top()
        now, values = self.focus(), {}
        ways = {now.field: (0, 0)} | self.layout.beside.get(now.field, {})
        if any(f not in ways or ways[f][1] > screens.STILL for f in self.kind.telling):
            raise Stop(f"the screen opened on field {now.field}, from which a unit cannot be told")
        points = self.places(ways)
        for field in self.kind.telling:
            now = self.click_field(points[field], field)
            if now.field != field:
                raise Stop(f"a click for field {field} reached {now.field}")
            values[field] = now.value.strip()
        return values

    def come_back(self, name: str) -> list:
        """Leave the folder and return. The units of this name, as the tree shows them."""
        self.open_folder()
        return [n for n in self.unit_names() if re.sub(r"^\d+ *", "", n).casefold() == name.casefold()]

    def units(self) -> tuple:
        """(names in the tree, telling fields of each)."""
        self.open_folder()
        names, heads = self.unit_names(), []
        if len(set(names)) != len(names):
            raise Stop("two units have the same name in the tree")
        for name in names:
            self.open_unit_named(name)
            heads.append(self.head())
        return names, heads


def run(args, data, screen, ledger, report=print) -> int:
    form, kind, pages, lines, findings = k1.load(data, args.client)
    if args.command == "abandon":
        ledger.abandon(ledger.open_entry(form))
        report("Abandoned. This was not checked in UltraTax: a person must have removed what was typed.")
        return 0
    if args.command in ("resume", "verify"):
        entry = ledger.open_entry(form)
        if args.command == "resume" and not args.approved_by.strip():
            raise Stop("a person has to look at the unit first: --approved-by")
        if screen.statement_is_open():
            screen._press_done()
        names, heads = screen.units()
        ours = [n for n, h in zip(names, heads) if k1.is_ours(kind, h, pages[0], begun=True)]
        if len(ours) != 1:
            raise Stop(f"{len(ours)} units look like the one that was begun, expected one")
        screen.open_unit_named(ours[0])
        if args.command == "resume":
            return _enter(screen, ledger, entry, form, kind, pages, lines, report, begun=True)
        _finish(screen, ledger, entry, kind, pages, lines, report)
        return 0

    findings = ein.check_source(form.ein, form.name) + findings + ledger.check(form)
    report(f"{form.form}, to type:")
    for page, entries in pages.items():
        for item in entries.values():
            report(f"  {kind.pages[page].name} {item.label}: {item.text}")
    for part, rows in lines.items():
        for texts in rows:
            report(f"  {part}: " + ", ".join(f"{c} {t}" for c, t in texts.items()))
    enter_w2._show(findings, report)
    if args.command == "type" and not args.approved_by.strip():
        raise Stop("a person has to approve the points above: --approved-by")
    enter_w2.check_person(args, data, screen, report)
    names, heads = screen.units()
    place, found = k1.find_unit(kind, heads, pages[0])
    report(f"{len(names)} unit(s) in UltraTax. " + ("To add: a new one" if place is None else f"To fill in: unit {place + 1}"))
    enter_w2._show(found, report)
    readings = {}
    if place is not None:
        screen.open_unit_named(names[place])
        for page in sorted({*range(kind.common), *pages}):
            screen.show(page)
            readings[page] = screens.read(screen, kind.pages[page], pages.get(page, {}))
        k1.check_readings(kind, pages, readings)
        report("It holds no amounts, and nothing that differs from the form.")
        screen.show(0)
    if args.command == "plan":
        report("Nothing was typed.")
        return 0
    entry = ledger.begin(form, [], approved_by=args.approved_by)
    report(f"Entry {entry} started.")
    if place is None:
        screen.show(0)
        if names:  # without any unit the folder shows a blank one
            screen.add_unit()
    return _enter(screen, ledger, entry, form, kind, pages, lines, report, readings)


def _by_page(kind, pages, lines) -> list:
    """(page, its entries, names of its statements to fill)."""
    parts = {}
    for part in lines:
        parts.setdefault(kind.parts[part].page, []).append(part)
    return [(p, pages.get(p, {}), parts.get(p, [])) for p in sorted({*pages, *parts})]


def _enter(screen, ledger, entry, form, kind, pages, lines, report, readings=None, begun=False) -> int:
    try:
        for page, entries, parts in _by_page(kind, pages, lines):
            screen.show(page)
            if entries:
                values = dict((readings or {}).get(page) or screens.read(screen, kind.pages[page], entries))
                for part in parts:  # shows a total once lines are typed; the lines themselves are compared below
                    values.pop(kind.parts[part].sheet.field, None)
                screens.enter(screen, kind.pages[page], entries, values, report)
            for part in parts:
                screen.open_part(part)
                broker.enter_part(screen, part, lines[part], form, report, begun, kind.parts[part].sheet)
                screen._press_done()
        report("Leaving the unit and coming back:")
        ours = screen.come_back(pages[0][kind.head["name"]].text)  # its EIN and person are read back below
        if len(ours) != 1:
            raise Stop(f"{len(ours)} units have the name of this entity, expected one: verify looks at every unit")
        screen.open_unit_named(ours[0])
        _finish(screen, ledger, entry, kind, pages, lines, report)
    except BaseException:
        report(f"STOPPED. Entry {entry} stays open: a person has to look at the unit before anything else.")
        raise
    return 0


def _finish(screen, ledger, entry, kind, pages, lines, report) -> None:
    for page, entries, parts in _by_page(kind, pages, lines):
        screen.show(page)
        totals = {kind.parts[part].sheet.field for part in parts}
        extra = [f for f in screens.verify(screen, kind.pages[page], entries, report) if f not in totals] if entries else []
        for part in parts:
            screen.open_part(part)
            broker.verify_part(screen, part, lines[part], report, kind.parts[part].sheet)
            screen._press_done()
        if extra:
            report(f"  REVIEW: {kind.pages[page].name}: filled although nothing was typed there: {', '.join(map(str, extra))}")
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
        _, kind, *_ = k1.load(data, args.client)
        ledger = Ledger(enter_1099_int.LEDGER, os.environ.get("UT26_LEDGER_KEY", ""))
        return run(args, data, Screen(policy.process, args.client, data["year"], kind), ledger,
                   lambda text: print(guard.mask(text), flush=True))
    except (Stop, NotCleared, LedgerError, ValueError, KeyError, RuntimeError) as reason:  # RuntimeError: no desktop
        print(guard.mask(f"STOPPED: {reason}"))
        return 2


if __name__ == "__main__":
    sys.exit(main())
