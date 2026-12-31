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
                if self.sheet.fills and cell.column == self.sheet.code:  # as UltraTax does, whatever is there
                    r[self.sheet.payer] = replace(r[self.sheet.payer], value=self.sheet.fills)

    def type_payer_over(self, cell, text):
        assert cell.value == self.sheet.fills
        self.type_into(cell, text)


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
    ({"state": ""}, "without a state"), ({"payer": "A{TAB}"}, "not typed"), ({"box14": "1"}, "box14"),
])
def test_a_form_that_cannot_be_placed_is_refused_whole(changes, reason):
    with pytest.raises(Stop, match=reason):
        payers.load({**INT, **changes}, "TEST01")


@pytest.mark.parametrize("data, changes, reason", [
    (G, {"recipient": "J"}, "T or S"), (G, {"boxes": {"1": 5, "2": 5}}, "box 3"), (G, {"boxes": {"4": 5}}, "without an income"),
    (G, {"boxes": {"1": 5, "7": 5}}, "which"), (G, {"farm": "A"}, "which"), (G, {"boxes": {"1": 5, "10": 5}}, "family leave"),
    (G, {"boxes": {"1": 5, "11": 1, "12": 1}}, "no edition"), (G, {"trade_or_business": True}, "box 8"),
    (G, {"boxes": {"1": 5, "6": 5, "4": 1}}, "withheld from"), (G, {"boxes": {"7": 5, "4": 1}, "farm": "A"}, "withheld from"), (G, {"state": ""}, "without a state"), (G, {"state_id": "1"}, "state ID"),
    (REFUND, {"tax_year": 2024}, "box 3"), (REFUND, {"boxes": {"2": 5, "4": 1}}, "box 4"), (REFUND, {"state": ""}, "a state"),
])
def test_a_1099_g_goes_to_one_of_two_statements(data, changes, reason):
    assert payers.sheet_of({**G, "recipient": "S"}).columns["1"] == "Spouse Amount"
    with pytest.raises(Stop, match=reason):
        payers.load({**data, **changes}, "TEST01")


GRANTS, NEW_G, FARM = (json.loads(Path(f"samples/1099-g-{n}.json").read_text(encoding="utf-8")) for n in ("fake-3", "fake-4", "farm-fake"))


def test_every_payment_of_a_1099_g_gets_its_own_line(go):
    screen = FakeScreen(form="refund")
    out = go(screen, "type", GRANTS)
    assert "box 8" in out and "box 6" in out and "is finished" in out
    assert held(screen, payers.SHEETS["refund"]) == {"Description": "TRIAL GRANTS AGENCY", "TS": "T", "Refund Amount": "350",
                                                     "State": "NC", "Trade or Business": "X"}
    lines = [held(screen, payers.SHEETS["rtaa"], n) for n in (0, 1)]
    assert [(r["Federal Code"], r["Amount"]) for r in lines] == [("18", "640"), ("19", "1500")]
    with pytest.raises(Stop, match="STOP above"):
        go(screen, "type", GRANTS)


def test_the_state_tax_is_box_11_or_box_12(go):
    screen = FakeScreen(form="grants")
    go(screen, "type", NEW_G)
    assert held(screen, payers.SHEETS["grants"])["State W/H"] == "30"
    older = {**NEW_G, "boxes": {"4": 90, "6": 900, "11": 30}}
    with pytest.raises(Stop, match="STOP above"):  # the same document, whichever edition the numbers are from
        go(screen, "type", older)


def test_a_stop_between_two_lines_is_resumed(go):
    screen = FakeScreen(form="refund", shows=lambda column, text: "9" if text == "1500" else text)
    with pytest.raises(Stop, match="Amount: expected '1500'"):
        go(screen, "type", GRANTS)
    screen.shows, line = lambda column, text: text, screen.tables["Income", 20010][1]
    line["Amount"] = replace(line["Amount"], value="")
    assert "is finished" in go(screen, "resume", GRANTS)
    assert len(screen.tables["Income", 20010]) == 2 and len(screen.tables["Refunds", 20000]) == 1


@pytest.mark.parametrize("value, stops", [("", False), ("5", True)])
def test_a_blank_row_after_the_last_column_is_no_change(go, value, stops):
    screen = FakeScreen(form="refund")
    real = screen.type_into

    def type_into(cell, text):
        real(cell, text)
        if cell.column == "Trade or Business":
            screen.table.append(row("refund", b2=value))
    screen.type_into = type_into
    if stops:
        with pytest.raises(Stop, match="number of rows"):
            go(screen, "type", GRANTS)
    else:
        assert "is finished" in go(screen, "type", GRANTS)


def test_a_line_left_with_ultratax_own_description_is_taken_up_again(go):
    screen = FakeScreen(form="grants", shows=lambda column, text: "X" if column == "Description" else text)
    with pytest.raises(Stop, match="Description: expected"):
        go(screen, "type", NEW_G)
    screen.shows, line = lambda column, text: text, screen.table[0]
    line["Description"] = replace(line["Description"], value="Taxable grants")
    assert "is finished" in go(screen, "resume", NEW_G) and len(screen.table) == 1


def test_a_line_without_a_payer_is_a_question(go):
    screen = FakeScreen(row("grants", payer="Taxable grants", b6="900"), form="grants")
    with pytest.raises(Stop, match="STOP above"):
        go(screen, "type", NEW_G)
    assert screen.typed == []


@pytest.mark.parametrize("message, yes", [
    ("You have overruled a Calculated field from 'Taxable grants' to 'A CO', and your new value", True),
    ("You have overruled a Calculated field from 'Taxable grants' to 'B CO', and", False),
    ("You have overruled a Calculated field from '900' to 'A CO', and", False), ("Delete this line?", False)])
def test_only_the_notice_about_the_payer_is_accepted(message, yes):
    assert payers.overrule_allowed(message, payers.SHEETS["grants"], "A CO") is yes


def test_payments_to_a_farm_go_to_that_farm(go):
    screen = FakeScreen(form="farm")
    real = screen.type_into

    def type_into(cell, text):  # as UltraTax does
        real(cell, text)
        if cell.column == "Total Agriculture Payments":
            line = screen.table[0]
            line["Taxable Amount"] = replace(line["Taxable Amount"], value=text)
    screen.type_into = type_into
    go(screen, "type", FARM)
    assert held(screen, payers.SHEETS["farm"]) == {"Taxable Amount": "2400","Description": "TRIAL FARM SERVICE", "Total Agriculture Payments": "2400",
                                                   "Market Gain": "310"}


def test_another_taxable_amount_of_a_farm_stops(go):
    line = row("farm", payer="TRIAL FARM SERVICE", b7="2400", b9="310")
    line["Taxable Amount"] = replace(line["Taxable Amount"], value="2000")
    sheet = payers.SHEETS["farm"]
    with pytest.raises(Stop, match="Taxable Amount filled"):
        payers.check_row(line, sheet, payers.load(FARM, "TEST01", sheet)[2])


@pytest.mark.parametrize("units, tsj, reason", [([], "T", "0 units"), (["1 TRIAL ACRES", "2 TRIAL ACRES"], "T", "2 units"),
                                                (["1 OTHER"], "T", "0 units"), (["1 TRIAL ACRES"], "S", "does not belong"),
                                                (["1 TRIAL ACRES"], "", "does not belong"), (["1 TRIAL ACRES"], "T", None)])
def test_a_farm_is_found_by_its_description_and_person(units, tsj, reason):
    screen = script.Screen.__new__(script.Screen)
    screen.farm, screen.recipient, screen.unit_names = "Trial Acres", "T", lambda: units
    screen._click, screen._wait_for_screen, screen.places = lambda *a: None, lambda **k: "F", lambda ways: ways
    screen.focus = lambda: Namespace(field=20002)
    screen.click_field = lambda point, field: Namespace(field=field, value=tsj)
    if reason is None:
        screen._open_farm()
    else:
        with pytest.raises(Stop, match=reason):
            screen._open_farm()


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
    ("Income", 20010, [20000], True),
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


def test_marks_that_change_no_figure_are_told_and_not_typed():
    data = {"form": "1099-INT", "year": 2026, "recipient": "T", "ein": "07-1112223", "payer": "BOND BANK",
            "boxes": {"1": 50}, "cusip": "912828XX0", "fatca": True}
    texts = payers.load(data, "TEST01")[2]
    assert "912828XX0" not in texts.values()
    assert {"cusip", "fatca"} <= {f.code for f in payers.check_boxes(data)}


def test_a_person_says_which_payment_of_a_1099_g_the_tax_was_withheld_from():
    boxes = {"1": 500, "6": 300, "7": 200, "4": 40, "11": 10}
    said = {**G, "boxes": boxes, "farm": "A"}
    rows = dict((sheet.line or sheet.screen, taken) for sheet, taken in payers.government({**said, "withheld_from": "1"}))
    held = [taken for taken in rows.values() if "4" in taken]
    assert len(held) == 1 and "1" in held[0] and "11" in held[0]
    for wrong in ("2", "7", "4"):
        with pytest.raises(Stop, match="withheld from"):
            payers.government({**said, "withheld_from": wrong})
    with pytest.raises(Stop, match="which are blank"):
        payers.government({**G, "boxes": {"1": 500}, "withheld_from": "1"})


STATES = [{**INT, "state": "NC", "state_id": "NC-1", "boxes": {"1": 1000, "2": 9, "17": 40},
           "more_states": [{"state": "VA", "state_id": "VA-1", "tax": "30.40"}, {"state": "GA", "tax": 20}]},
          {**DIV, "state": "NC", "state_id": "NC-1", "boxes": {"1a": 1000, "16": 40},
           "more_states": [{"state": "VA", "state_id": "VA-1", "tax": "30.40"}, {"state": "GA", "tax": 20}]}]


def states_of(screen):
    income = "Interest Income" if "Interest Income" in screen.table[0] else "Ordinary Dividend"
    return [(r["State"].value, r["State W/H"].value, r[income].value) for r in screen.table]


@pytest.mark.parametrize("data", STATES)
def test_every_further_state_is_a_line_of_its_own_with_nothing_but_the_tax(go, data):
    screen = FakeScreen(form=data["form"])
    assert "Nothing was typed" in go(screen, "plan", data) and not screen.table
    assert "is finished" in go(screen, "type", data)
    assert states_of(screen) == [("NC", "40", "1000"), ("VA", "30", ""), ("GA", "20", "")]
    with pytest.raises(Stop, match="STOP above"):
        go(screen, "type", data)


@pytest.mark.parametrize("data", STATES)
@pytest.mark.parametrize("stop_at", [("State", "NC"), ("State", "VA"), ("State", "GA"), ("State W/H", "20")])
def test_a_stop_on_the_line_of_a_state_can_be_resumed(go, data, stop_at):
    screen = FakeScreen(form=data["form"])
    real = screen.type_into

    def type_into(cell, text):
        if (cell.column, text) == stop_at:
            raise Stop("the keyboard left")
        real(cell, text)
    screen.type_into = type_into
    with pytest.raises(Stop, match="keyboard"):
        go(screen, "type", data)
    screen.type_into = real
    assert "is finished" in go(screen, "resume", data)
    assert states_of(screen) == [("NC", "40", "1000"), ("VA", "30", ""), ("GA", "20", "")]


@pytest.mark.parametrize("changes, reason", [
    ({"more_states": [{"state": "Virginia", "tax": 5}]}, "two letters"), ({"more_states": [{"state": "VA", "tax": -5}]}, "negative"),
    ({"more_states": [{"state": "VA", "tax": 5}] * 2}, "the same"), ({"boxes": {"17": 5}}, "without any income"),
    ({"country_code": "France"}, "two letters")])
def test_states_and_countries_that_cannot_be_placed(changes, reason):
    with pytest.raises(Stop, match=reason):
        payers.parts({**STATES[0], **changes}, "TEST01")


def test_the_country_is_typed_once_and_another_one_stops_before_typing(go):
    screen = FakeScreen()
    screen.held, asked = "", []

    def country(code, type_it=False):
        asked.append(type_it)
        if screen.held not in ("", code):
            raise Stop("two countries")
        screen.held = screen.held or (code if type_it else "")
        return bool(screen.held)
    screen.country = country
    assert "is finished" in go(screen, "type", {**INT, "country_code": "FR"}) and screen.held == "FR" and asked == [False, True]
    typed = len(screen.typed)
    with pytest.raises(Stop, match="two countries"):
        go(screen, "type", {**INT, "country_code": "CA", "payer": "ANOTHER BANK", "ein": "07-5556667"})
    assert len(screen.typed) == typed
