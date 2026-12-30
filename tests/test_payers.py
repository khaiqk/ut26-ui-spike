"""payers.py and enter_1099.py on a fake statement. No UltraTax, made-up data only."""
import json
from argparse import Namespace
from dataclasses import replace
from pathlib import Path

import pytest

import enter_1099 as script
from spike import payers
from spike.entries import Ledger, LedgerError
from spike.interest import Cell, Stop
from spike.person import Person, Return

INT = json.loads(Path("samples/1099-int-fake-2.json").read_text(encoding="utf-8"))
G = json.loads(Path("samples/1099-g-fake.json").read_text(encoding="utf-8"))
REFUND = json.loads(Path("samples/1099-g-refund-fake.json").read_text(encoding="utf-8"))
DIV = json.loads(Path("samples/1099-div-fake.json").read_text(encoding="utf-8"))


def row(form="1099-INT", **values):
    sheet = payers.SHEETS[form]
    names = {"payer": sheet.payer, "tsj": sheet.person, "state": "State"}
    if not sheet.person:
        values.pop("tsj", None)
    cells = {c: Cell(c, "1", "", (0, 0, 9, 9), False) for c in sheet.needed}
    for key, value in values.items():
        column = names.get(key) or payers.SHEETS[form].columns[key.strip("b")]
        cells[column] = replace(cells[column], value=value)
    return cells


def blank(sheet):
    return {c: Cell(c, "1", "", (0, 0, 9, 9), False) for c in sheet.needed}


class FakeScreen:
    read_person = staticmethod(lambda: Return("2", Person(), Person()))

    def __init__(self, *rows, form="1099-INT", shows=lambda column, text: text):
        self.table, self.form, self.shows, self.typed, self.is_open, self.dones = list(rows), form, shows, [], False, 0
        self.active = 0

    def use(self, sheet, form):
        """One table for each statement; the first one used is the one the test gave."""
        key = sheet.screen, sheet.field
        self.tables = getattr(self, "tables", {}) or {key: self.table}
        self.table = self.tables.setdefault(key, [])
        self.sheet = sheet
        for r in self.table:  # columns that are shown only now
            for column in sheet.needed - set(r):
                r[column] = Cell(column, "1", "", (0, 0, 9, 9), False)

    _press_done = property(lambda self: self.done)

    def open_sheet(self):
        self.is_open = True

    reopen = open_sheet

    def statement_is_open(self):
        return self.is_open

    def done(self):
        assert self.is_open
        self.is_open, self.dones = False, self.dones + 1

    def rows(self):  # as on UltraTax, only the active row shows its second line of cells
        assert self.is_open
        return [{c: cell for c, cell in r.items() if i == self.active or c not in ("State ID No.", "Sec. 199A Div")}
                for i, r in enumerate(self.table)]

    def all_rows(self):
        assert self.is_open
        return [dict(r) for r in self.table]

    def activate(self, number):
        self.active = number

    def add_row(self):
        self.table.append(blank(self.sheet))
        self.active = len(self.table) - 1

    def type_into(self, cell, text):
        self.typed.append(cell.column)
        for r in self.table:
            if r[cell.column] is cell:
                shown = self.shows(cell.column, text)
                r[cell.column] = replace(cell, value=shown + "$" if "($ or %)" in cell.column else shown)


@pytest.fixture
def go(tmp_path):
    ledger = Ledger(tmp_path / "entries.jsonl", "a made-up key for the tests")

    def run(screen, command, data=INT, approved_by="XY", units_checked=False):
        lines = []
        script.run(Namespace(command=command, client="TEST01", approved_by=approved_by, person_checked=True, units_checked=units_checked),
                   data, screen, ledger, lines.append)
        return "\n".join(lines)
    return run


@pytest.mark.parametrize("data", [INT, DIV, G, REFUND])
@pytest.mark.parametrize("start", ["no row", "blank row", "other payer"])
def test_a_new_payer_gets_its_own_row_once(go, data, start):
    form = next(k for k, s in payers.SHEETS.items() if s == payers.sheet_of(data))
    screen = FakeScreen(*{"no row": [], "blank row": [row(form)], "other payer": [row(form, payer="OTHER", tsj="T")]}[start],
                        form=form)
    assert "Nothing was typed" in go(screen, "plan", data) and screen.typed == []
    assert "is finished" in go(screen, "type", data)
    assert len(screen.table) == (2 if start == "other payer" else 1) and not screen.is_open
    _, sheet, texts = payers.load(data, "TEST01")
    assert screen.typed == list(texts)
    with pytest.raises(Stop, match="STOP above"):
        go(screen, "type", data)
    assert len(screen.typed) == len(texts)


def test_last_years_row_is_filled_in(go):
    screen = FakeScreen(row(payer="OTHER", b1="5"), row(payer="Sample Savings Bank", tsj="T", state="NC"))
    assert "carried over from last year" in go(screen, "type")
    assert screen.typed == ["Interest Income", "Fed W/H", "State W/H", "State ID No."] and len(screen.table) == 2


@pytest.mark.parametrize("rows, reason", [
    ([row(payer="SAMPLE SAVINGS BANK", tsj="T"), row(payer="SAMPLE SAVINGS BANK", tsj="T")], "2 rows"),
    ([row(payer="SAMPLE SAVINGS BANK", tsj="T", state="VA")], "holds State 'VA'"),
    ([row(payer="SAMPLE SAVINGS BANK", tsj="T", b1="842.37", b4="84", b17="33")], "STOP above"),
    ([row(payer="SAMPLE SAVINGS BANK", tsj="T", b1="7")], "STOP above"),
    ([row(payer="SAMPLE SAVINGS BANK", tsj="S")], "STOP above"),
    ([row(payer="SAMPLE SAVINGS", tsj="T", b1="7")], "STOP above"),
])
def test_doubtful_rows_stop_before_typing(go, rows, reason):
    screen = FakeScreen(*rows)
    with pytest.raises(Stop, match=reason):
        go(screen, "type")
    assert screen.typed == []


def test_resume_goes_on_in_the_half_typed_row(go):
    screen = FakeScreen(row(payer="OTHER", tsj="T", b1="5"), shows=lambda column, text: "9" if column == "Fed W/H" else text)
    with pytest.raises(Stop, match="Fed W/H: expected '84'"):
        go(screen, "type")
    screen.shows = lambda column, text: text
    with pytest.raises(Stop, match="0 rows look like"):  # the wrong amount is still there
        go(screen, "resume")
    screen.table[1]["Fed W/H"] = replace(screen.table[1]["Fed W/H"], value="")
    out = go(screen, "resume")
    assert "Interest Income: already there" in out and "is finished" in out and len(screen.table) == 2


def test_type_needs_approval(go):
    with pytest.raises(Stop, match="approve"):
        go(FakeScreen(), "type", approved_by=" ")


@pytest.mark.parametrize("changes, reason", [
    ({"boxes": {"1": 5, "14": 1}}, "box 14"), ({"boxes": {"1": -5}}, "negative"), ({"corrected": True}, "corrected"),
    ({"state": ""}, "without a state"), ({"payer": "A{TAB}"}, "not typed"), ({"cusip": "1"}, "cusip"),
])
def test_a_form_that_cannot_be_placed_is_refused_whole(changes, reason):
    with pytest.raises(Stop, match=reason):
        payers.load({**INT, **changes}, "TEST01")


@pytest.mark.parametrize("data, changes, reason", [
    (G, {"recipient": "J"}, "T or S"), (G, {"boxes": {"1": 5, "2": 5}}, "either"), (G, {"boxes": {"4": 5}}, "either"),
    (G, {"boxes": {"1": 5, "7": 5}}, "box 7"), (G, {"state": ""}, "without a state"), (G, {"state_id": "1"}, "state ID"),
    (REFUND, {"tax_year": 2024}, "box 3"), (REFUND, {"boxes": {"2": 5, "4": 1}}, "box 4"), (REFUND, {"state": ""}, "a state"),
])
def test_a_1099_g_goes_to_one_of_two_statements(data, changes, reason):
    assert payers.sheet_of({**G, "recipient": "S"}).columns["1"] == "Spouse Amount"
    with pytest.raises(Stop, match=reason):
        payers.load({**data, **changes}, "TEST01")


def test_parts_larger_than_their_total_are_questioned():
    assert payers.check_boxes(DIV) == payers.check_boxes(INT) == []
    assert "1b is more" in payers.check_boxes({**DIV, "boxes": {"1a": 1, "1b": 2}})[0].message


def test_a_wrong_cell_or_a_change_elsewhere_stops_and_blocks_until_settled(go):
    screen = FakeScreen(shows=lambda column, text: "84" if column == "Interest Income" else text)
    with pytest.raises(Stop, match="expected '842', the cell shows '84'"):
        go(screen, "type")
    assert screen.typed[-1] == "Interest Income"
    with pytest.raises(Stop, match="STOP above"):
        go(screen, "type")
    with pytest.raises(Stop, match="0 rows hold"):
        go(screen, "confirm")
    go(screen, "abandon")
    with pytest.raises(LedgerError):
        go(screen, "abandon")

    screen = FakeScreen(row(payer="OTHER", b1="5"))
    real = screen.type_into

    def type_into(cell, text):
        real(cell, text)
        screen.table[0]["Fed W/H"] = replace(screen.table[0]["Fed W/H"], value="9")
    screen.type_into = type_into
    with pytest.raises(Stop, match="row 1 changed"):
        go(screen, "type")


@pytest.mark.parametrize("name, field, order, clicked", [
    ("Income", 20003, [20000, 20001, 20002, 20003], False),  # empty: Tab stops at it
    ("Income", 20003, [20000, 20001, 20002, 20008], True),   # filled: Tab passes it by
    ("Refunds", 20000, [20016], True),                       # filled: the screen opens below it
])
def test_the_statement_of_a_1099_g_is_found_empty_or_filled(name, field, order, clicked):
    screen = script.Screen.__new__(script.Screen)
    way, opened = iter(order[1:]), []
    screen.name, screen._field = name, field
    screen.focus = lambda: Namespace(field=order[0])
    screen.forward = lambda: Namespace(field=next(way))
    screen.places = lambda ways: ways
    screen.open_statement = lambda f: opened.append(("open", f))
    screen.click_statement = lambda point, f: opened.append(("click", f))
    screen.reopen()
    assert opened == [("click" if clicked else "open", field)]


def test_an_unknown_first_field_of_a_1099_g_stops():
    screen = script.Screen.__new__(script.Screen)
    screen.name, screen._field, screen.places = "Refunds", 20000, lambda ways: ways
    screen.focus = lambda: Namespace(field=20005)
    with pytest.raises(Stop):
        screen.reopen()


ALL_INT = {**INT, "payer": "ALL BOXES BANK", "foreign_income": {"interest": 90}, "foreign_country": "CANADA",
           "boxes": {"1": 1000, "3": 200, "6": 15, "8": 500, "9": 80, "13": 20}}
ALL_DIV = {**DIV, "payer": "ALL BOXES FUND", "foreign_income": {"ordinary": 700, "qualified": 600},
           "boxes": {"1a": 2000, "1b": 1500, "7": 45, "12": 300, "13": 60, "3": 125, "9": 40, "10": 30, "2e": 9}}


def held(screen, sheet, number=0):
    return {c: cell.value for c, cell in screen.tables[sheet.screen, sheet.field][number].items() if cell.value}


def test_interest_of_every_kind_goes_where_ultratax_wants_it(go):
    screen = FakeScreen()
    out = go(screen, "type", ALL_INT)
    row = held(screen, payers.SHEETS["1099-INT"])
    assert {c: row[c] for c in row if c not in ("Payer", "TSJ", "State", "State ID No.")} == {
        "Interest Income": "1200", "US Ob ($ or %)": "200$", "Tax Exempt": "480", "AMT Int Income (PAB)": "80",
        "Foreign Tax Paid": "15", "Foreign Amt (If different)": "90", "X if Foreign": "X"}
    assert "CANADA" in out and "own state" in out and "is finished" in out
    with pytest.raises(Stop, match="STOP above"):
        go(screen, "type", ALL_INT)


def test_what_is_there_already_is_recognised_with_derived_amounts(go, tmp_path):
    screen = FakeScreen()
    go(screen, "type", ALL_INT)
    lines = []
    args = Namespace(command="type", client="TEST01", approved_by="XY", person_checked=True, units_checked=True)
    with pytest.raises(Stop):  # another ledger knows nothing: only the row can tell
        script.run(args, ALL_INT, screen, Ledger(tmp_path / "other.jsonl", "a made-up key for the tests"), lines.append)
    assert "already holds this form" in "\n".join(lines) and len(screen.table) == 1


def test_distributions_go_to_a_record_of_their_own(go):
    screen, main, record = FakeScreen(form="1099-DIV"), payers.SHEETS["1099-DIV"], payers.SHEETS["distributions"]
    assert "Nothing was typed" in go(screen, "plan", ALL_DIV) and screen.typed == []
    out = go(screen, "type", ALL_DIV)
    assert held(screen, record) == {"Payer": "ALL BOXES FUND", "TSJ": "T", "Year of Distribution": "2026",
        "Nondividend Distribution": "125", "Cash Liquidation Distribution": "40", "Noncash Liquidation Distribution": "30"}
    row = held(screen, main)
    assert row["Tax Exempt Amount"] == "300" and row["Foreign Tax Paid"] == "45" and row["Foreign Qual Div"] == "600"
    assert "does not reach the return" in out and "2e" in out and not screen.is_open


def test_a_form_with_distributions_only(go):
    screen = FakeScreen(form="1099-DIV")
    only = {**DIV, "boxes": {"3": 125}, "state": "", "state_id": ""}
    assert "is finished" in go(screen, "type", only)
    assert list(screen.tables) == [("Info", 0)] and len(screen.table) == 1


def test_a_stop_between_the_two_statements_can_be_resumed(go):
    screen = FakeScreen(form="1099-DIV")
    screen.shows = lambda column, text: "9" if column == "Nondividend Distribution" else text
    with pytest.raises(Stop, match="expected '125'"):
        go(screen, "type", ALL_DIV)
    screen.shows, typed = lambda column, text: text, len(screen.typed)
    with pytest.raises(Stop, match="0 rows look like"):  # the wrong amount is there: nothing is added beside it
        go(screen, "resume", ALL_DIV)
    assert len(screen.table) == 1 and len(screen.typed) == typed
    screen.table.clear()  # a person took the row out
    assert "is finished" in go(screen, "resume", ALL_DIV)
    assert [len(t) for t in screen.tables.values()] == [1, 1]


def test_last_years_distributions_are_not_this_years(go):
    record = payers.SHEETS["distributions"]
    old = {**blank(record), **{c: Cell(c, "1", v, (0, 0, 9, 9), False) for c, v in
           {"Payer": "ALL BOXES FUND", "TSJ": "T", "Year of Distribution": "2025", "Nondividend Distribution": "125"}.items()}}
    screen = FakeScreen(old)
    screen.tables = {("Info", 0): screen.table}
    assert "is finished" in go(screen, "type", {**DIV, **{"payer": "ALL BOXES FUND", "boxes": {"3": 125}}})
    assert len(screen.table) == 2 and held(screen, record)["Year of Distribution"] == "2025"


@pytest.mark.parametrize("data, changes, reason", [
    (INT, {"boxes": {"1": 5, "6": 1}}, "how much"), (DIV, {"boxes": {"1a": 5, "7": 1}, "foreign_income": {"interest": 5}}, "how much"),
    (G, {"foreign_income": "all"}, "no agreed column"), (INT, {"boxes": {"1": 5, "8": 1, "13": 2}}, "negative"),
    (DIV, {"boxes": {"1a": 5, "3": -1}}, "negative"),
])
def test_what_a_person_has_to_say_first(data, changes, reason):
    with pytest.raises(Stop, match=reason):
        payers.parts({**data, **changes}, "TEST01")


def test_a_percentage_is_not_an_amount():
    assert payers.matches("US Ob ($ or %)", "200", "200$") and not payers.matches("US Ob ($ or %)", "100", "100.000")


PREMIUM = {**INT, "payer": "PREMIUM BANK", "boxes": {"1": 300, "3": 200, "10": 40, "11": 25, "12": 15, "4": 9}, "state": "",
           "state_id": ""}


def lines_of(screen):
    return [(r["Payer"].value, r["Type Code"].value, r["Interest Income"].value) for r in screen.table]


def test_bond_premium_is_a_second_line_with_code_6(go):
    screen = FakeScreen(row(payer="OTHER", tsj="T", b1="5"))
    out = go(screen, "type", PREMIUM)
    assert lines_of(screen) == [("OTHER", "", "5"), ("PREMIUM BANK", "", "540"), ("PREMIUM BANK", "6", "40")]
    assert "is finished" in out and "before or after" in out
    with pytest.raises(Stop, match="STOP above"):
        go(screen, "type", PREMIUM)


def test_equal_amounts_on_both_lines_are_told_apart(go):
    screen = FakeScreen()
    assert "is finished" in go(screen, "type", {**PREMIUM, "boxes": {"1": 25, "11": 25}})
    assert lines_of(screen) == [("PREMIUM BANK", "", "25"), ("PREMIUM BANK", "6", "25")]


@pytest.mark.parametrize("stop_at", [("Interest Income", "540"), ("Interest Income", "40"), ("Type Code", "6")])
def test_a_stop_on_either_line_can_be_resumed(go, stop_at):
    screen = FakeScreen()
    real = screen.type_into

    def type_into(cell, text):
        if (cell.column, text) == stop_at:
            raise Stop("the keyboard left")
        real(cell, text)
    screen.type_into = type_into
    with pytest.raises(Stop, match="keyboard"):
        go(screen, "type", PREMIUM)
    screen.type_into = real
    assert "is finished" in go(screen, "resume", PREMIUM)
    assert lines_of(screen) == [("PREMIUM BANK", "", "540"), ("PREMIUM BANK", "6", "40")]
