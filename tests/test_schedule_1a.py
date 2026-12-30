"""schedule_1a.py and enter_schedule_1a.py on a fake statement. No UltraTax, made-up data only."""
import json
from argparse import Namespace
from dataclasses import replace
from pathlib import Path

import pytest

import enter_schedule_1a as script
from spike import schedule_1a
from spike.entries import Ledger
from spike.interest import Cell, Stop
from spike.person import Person, Return

DATA = json.loads(Path("samples/w2-fake-7.json").read_text(encoding="utf-8"))
UNITS = {"1": "OTHER ONE", "10": "TIPPED DINER SEVEN"}


def row(sheet, **values):
    values = {k.replace("_", " "): v for k, v in values.items()}
    return {c: Cell(c, "1", values.get(c, ""), (0, 0, 9, 9), False) for c in sheet.needed}


class FakeScreen:
    read_person = staticmethod(lambda: Return("1", Person(), Person()))

    def __init__(self, breaks="", units=UNITS, box7="3,000", person="T"):
        self.tables = {k: [row(s)] for k, s in schedule_1a.SHEETS.items()}
        self.sheet, self.breaks, self.units, self.box7, self.person, self.typed = None, breaks, units, box7, person, 0

    accept = staticmethod(lambda text: False)

    def statement_is_open(self):
        return self.sheet is not None

    def open_sheet(self, sheet):
        assert self.sheet is None
        self.sheet = sheet

    def done(self):
        assert self.sheet
        self.sheet = None

    def rows(self):
        return [dict(r) for r in self.tables[self.sheet.kind]]

    def add_row(self):
        self.tables[self.sheet.kind].append(row(self.sheet))

    def unit_choices(self, place):
        assert self.rows()[place]["Form"].value == "W"
        return self.units

    def type_into(self, cell, text, over=""):
        if self.breaks == cell.column:
            raise Stop("the keyboard left")
        self.typed += 1
        here = next(r for r in self.tables[self.sheet.kind] if r[cell.column] is cell)
        assert cell.value == over

        def put(column, value):
            here[column] = replace(here[column], value=value)
        put(cell.column, text)
        if cell.column == "Unit":
            put("TS", self.person)
            put(self.sheet.employer, self.units[text])
            if self.sheet.code:
                put(self.sheet.code, "102")
                put(self.sheet.amount, self.box7)


@pytest.fixture
def go(tmp_path):
    ledger = Ledger(tmp_path / "entries.jsonl", "a made-up key for the tests")

    def run(screen, command, data=DATA, approved_by="XY"):
        lines = []
        script.run(Namespace(command=command, client="TEST01", approved_by=approved_by, person_checked=True), data, screen,
                   ledger, lines.append)
        return "\n".join(lines)
    return run


def test_both_rows_are_linked_and_only_the_qualified_part_is_kept(go):
    screen = FakeScreen()
    assert "Nothing was typed" in go(screen, "plan") and not screen.typed
    text = go(screen, "type")
    assert "over the 3,000" in text and "is finished" in text
    tips, overtime = screen.tables["tips"][0], screen.tables["overtime"][0]
    assert (tips["Unit"].value, tips["Qualified Tips from W2"].value) == ("10", "2600")
    assert overtime["Qualified OT Compensation"].value == "850"
    with pytest.raises(Stop, match="STOP above"):
        go(screen, "type")


def test_a_row_of_another_employer_is_kept(go):
    screen = FakeScreen()
    old = row(schedule_1a.SHEETS["tips"], Form="W", Unit="1", TS="T", Employer="OTHER ONE", TTOC="102", Qualified_Tips_from_W2="50")
    screen.tables["tips"] = [old]
    assert "is finished" in go(screen, "type")
    assert screen.tables["tips"][0] == old and len(screen.tables["tips"]) == 2


def test_a_row_of_the_same_employer_stops(go):
    screen = FakeScreen()
    screen.tables["tips"] = [row(schedule_1a.SHEETS["tips"], Employer="Tipped Diner Seven", TS="T", Qualified_Tips_from_W2="50")]
    with pytest.raises(Stop, match="already about this employer"):
        go(screen, "type")
    assert not screen.typed


@pytest.mark.parametrize("units", ({"1": "OTHER ONE"}, {"3": "TIPPED DINER SEVEN", "4": "Tipped Diner Seven"}))
def test_without_exactly_one_such_w2_nothing_is_linked(go, units):
    with pytest.raises(Stop, match="W-2s of this employer"):
        go(FakeScreen(units=units), "type")


def test_a_w2_of_the_other_person_stops(go):
    with pytest.raises(Stop, match="TS"):
        go(FakeScreen(person="S"), "type")


@pytest.mark.parametrize("breaks", ("Form", "Unit", "Qualified Tips from W2", "Qualified OT Compensation"))
def test_resume_goes_on_with_the_same_row(go, breaks):
    screen = FakeScreen(breaks=breaks)
    with pytest.raises(Stop, match="keyboard left"):
        go(screen, "type")
    screen.breaks = ""
    assert "is finished" in go(screen, "resume")
    assert [len(t) for t in screen.tables.values()] == [1, 1]
