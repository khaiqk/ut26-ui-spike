"""broker.py and enter_broker.py on a fake screen. No UltraTax, made-up data only."""
import copy
import json
from argparse import Namespace
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import pytest

import enter_broker as script
from spike import broker, payers
from spike.entries import Ledger
from spike.interest import Cell, Stop, amount_text
from spike.person import Person, Return
from spike.w2 import Focus

FORM = json.loads(Path("samples/1099-consolidated-fake.json").read_text(encoding="utf-8"))
ORDER = [20000, 20001, 20002, 20003, 20008, 20009, 20010, 20011, 20012, 20018, 20021, 20022, 20029]


def blank_unit():
    return {"fields": {f: "" for f in [*ORDER, broker.TSJ]}, "int": [], "div": [], "sales": [], "div foreign": [], "distributions": []}


class FakeScreen:
    read_person = staticmethod(lambda: Return("2", Person(), Person()))

    def __init__(self, *units, breaks=None):
        self.table, self.at, self.part, self.field, self.active = list(units) or [blank_unit()], 0, None, 0, 0
        self.breaks, self.typed, self.knows = breaks, [], ""

    unit = property(lambda self: self.table[self.at])

    def open(self):
        self.field = self.at = 0

    def go_to_top(self):
        self.field = ORDER[0]

    def focus(self):
        return Focus(self.field, self.unit["fields"].get(self.field, ""), False)

    def forward(self):
        self.field = ORDER[min(ORDER.index(self.field) + 1, len(ORDER) - 1)]
        if self.field == broker.NAME and self.unit["fields"][broker.NAME] and self.knows:
            self.field = broker.ACCOUNT
        return self.focus()

    def places(self, offsets):
        return offsets

    def click_field(self, point, field):
        assert point == broker.LAYOUT.beside[self.field][field]
        self.field = field
        return self.focus()

    def type_text(self, field, text, over=""):
        assert field == self.field and not self.unit["fields"][field]
        self.typed.append(field)
        self.unit["fields"][field] = text
        if field == broker.EIN and self.knows:  # UltraTax remembers the name of this payer, and Tab passes it by
            self.unit["fields"][broker.NAME] = self.knows
        return text

    def units(self):
        return [dict(u["fields"]) for u in self.table]

    def show_unit(self, place, count):
        self.at = place

    def add_unit(self):
        self.table.append(blank_unit())
        self.at, self.field = len(self.table) - 1, ORDER[0]

    def statement_is_open(self):
        return self.part is not None

    def _press_done(self):
        self.part = None

    def open_part(self, part):
        assert self.part is None
        self.part, self.active = part, 0
        if part.endswith(" state"):
            self.unit[part] = self.unit[part.split()[0]]
        if part == "int premium":  # another line of the same statement
            self.unit[part] = self.unit["int"]

    def done(self, part):
        assert self.part == part
        self.part = None

    def all_rows(self):
        return [dict(r) for r in self.unit[self.part]]

    rows = all_rows

    def activate(self, number):
        self.active = number

    def add_row(self):
        columns = broker.SHEETS[self.part].needed | ({broker.TERM, broker.GAIN, "8949 Box", "Type", "Quantity Sold", "Desc",
            "Stock/Other Symbol", "Date Acq'd", "Date Sold", "Adj Code", "State", broker.FORCE} if self.part == "sales" else set())
        self.unit[self.part].append({c: Cell(c, "1", "", (0, 0, 9, 9), False) for c in columns})

    def type_into(self, cell, text):
        if self.breaks == cell.column:
            raise Stop("the keyboard left")
        row = next(r for r in self.unit[self.part] if r[cell.column] is cell)
        self.typed.append(cell.column)
        row[cell.column] = replace(cell, value=text)
        if self.part == "sales":
            n = lambda c: int(row[c].value or 0)  # noqa: E731
            row[broker.GAIN] = replace(row[broker.GAIN], value=f"{n('Sales Price') - n('Cost/ Basis') + n('Adj to G/L'):,}")
            if row["Date Acq'd"].value == broker.VARIOUS:
                row[broker.TERM] = replace(row[broker.TERM], value="1")  # whatever Force says
            elif row["Date Acq'd"].value not in ("", broker.VARIOUS) and row["Date Sold"].value:
                days = [datetime.strptime(row[c].value, "%m/%d/%y") for c in ("Date Acq'd", "Date Sold")]
                row[broker.TERM] = replace(row[broker.TERM], value={"S": "1", "L": "2"}[broker.term(*days)])


@pytest.fixture
def go(tmp_path):
    ledger = Ledger(tmp_path / "entries.jsonl", "a made-up key for the tests")

    def run(screen, command, data=FORM, approved_by="XY"):
        lines = []
        script.run(Namespace(command=command, client="TEST01", approved_by=approved_by, person_checked=True), data, screen, ledger, lines.append)
        return "\n".join(lines)
    return run


def changed(**changes):
    return {**copy.deepcopy(FORM), **changes}


def sale(**changes):
    return changed(sales=[{**FORM["sales"][0], **changes}])


def test_a_whole_form_goes_into_the_blank_unit_once(go):
    screen = FakeScreen()
    assert "Nothing was typed" in go(screen, "plan") and not screen.typed
    assert "is finished" in go(screen, "type")
    assert len(screen.table) == 1 and [len(screen.unit[p]) for p in ("int", "div", "sales")] == [1, 1, 3]
    count = len(screen.typed)
    with pytest.raises(Stop, match="STOP above"):
        go(screen, "type")
    assert len(screen.typed) == count


def test_a_name_that_ultratax_fills_in_is_compared_not_typed(go):
    screen = FakeScreen()
    screen.knows = FORM["payer"]
    assert "is finished" in go(screen, "type") and broker.NAME not in screen.typed
    screen = FakeScreen()
    screen.knows = "SOMEBODY ELSE"
    with pytest.raises(Stop, match="holds 'SOMEBODY ELSE'"):
        go(screen, "type", changed(account="TEST-7"))


def test_another_account_gets_a_unit_of_its_own(go):
    screen = FakeScreen()
    go(screen, "type")
    assert "To add: a new one" in go(screen, "type", changed(account="TEST-9002", sales=None))
    assert len(screen.table) == 2 and not screen.table[1]["sales"]


def test_equal_sales_are_two_rows(go):
    screen = FakeScreen()
    go(screen, "type", changed(sales=[FORM["sales"][0]] * 2))
    assert len(screen.unit["sales"]) == 2


@pytest.mark.parametrize("column", ["Sales Price", "Adj Code", "Fed W/H"])
def test_resume_goes_on_after_a_stop(go, column):
    screen = FakeScreen(breaks=column)
    with pytest.raises(Stop, match="keyboard left"):
        go(screen, "type")
    screen.breaks = None
    assert "is finished" in go(screen, "resume")
    assert [len(screen.unit[p]) for p in ("int", "div", "sales")] == [1, 1, 3]
    assert len(screen.typed) == len(FakeScreenTyped(go))


def FakeScreenTyped(go):
    screen = FakeScreen()
    go(screen, "type", changed(account="TEST-9003"))
    return screen.typed


@pytest.mark.parametrize("fields, reason", [
    ({20000: "07-1231234", 20002: "TEST-9001", 20010: "5"}, "with amounts"),
    ({20000: "07-1231234", 20002: "test 9001", 20001: "OTHER"}, "differs|OTHER"),
    ({20001: "SAMPLE BROKERAGE ONE"}, "no EIN"),
])
def test_a_unit_that_may_be_this_form_stops_before_typing(go, fields, reason):
    unit = blank_unit()
    unit["fields"].update(fields)
    screen, lines = FakeScreen(unit), broker.find_unit([unit["fields"]], broker.load(FORM, "TEST01")[1])[1]
    assert any(__import__("re").search(reason, f.message) for f in lines)
    with pytest.raises(Stop, match="STOP above"):
        go(screen, "type")
    assert screen.typed == []


def test_last_years_unit_is_filled_in(go):
    unit = blank_unit()
    unit["fields"].update({20000: "07-1231234", 20001: "Sample Brokerage One", 20002: "TEST-9001", broker.TSJ: "T"})
    screen = FakeScreen(blank_unit(), unit)
    assert "To fill in: unit 2" in go(screen, "type") and len(screen.table) == 2


@pytest.mark.parametrize("data, reason", [
    (sale(acquired="VARIOUS", term=None), "term"), (sale(acquired="unknown"), "like 01/31"), (sale(digital="yes"), "digital"),
    (changed(totals=[{"term": "S", "proceeds": 5, "cost": 1}]), "totals need"), (changed(totals=[{"term": "S", "proceeds": 5, "cost": 1, "count": 2}] * 2), "same term"),
    (sale(term="L"), "term"), (sale(sold="06/15/2025"), "outside the year"),
    (sale(adjustment="5"), "code"), (sale(code="W"), "code"), (sale(covered=None), "basis"), (sale(cusip="1"), "cusip"),
    (sale(acquired="02/10/1969"), "1970"), (sale(desc=""), "description"), (sale(cost="-1"), "negative"), (changed(misc={"3": 1}), "misc"),
    (changed(corrected=True), "corrected"), (changed(int={"1": 5, "14": 5}), "box 14"), (changed(div={"1a": 5, "3": -5}), "negative"), (changed(div={"1a": 5, "14": 5}), "box 14"),
    (changed(div={"1a": 5, "7": 1}), "how much of the income is foreign"), (changed(foreign_income="all"), "int and div apart"), (changed(int=None, div=None, sales=None), "without"),
    (changed(ein="123"), "EIN"),
])
def test_what_cannot_be_placed_is_refused_whole(data, reason):
    with pytest.raises((Stop, ValueError), match=reason):
        broker.load(data, "TEST01")


def test_a_gain_that_ultratax_works_out_differently_stops():
    texts = broker.load(FORM, "TEST01")[2]["sales"][2]
    row = {c: Cell(c, "1", t, (0, 0, 9, 9), False) for c, t in {**texts, broker.GAIN: "0", broker.TERM: "1"}.items()}
    broker.check_worked_out(row, texts)
    for column, value, reason in ((broker.GAIN, "-300", "gain"), (broker.TERM, "2", "term")):
        with pytest.raises(Stop, match=reason):
            broker.check_worked_out({**row, column: replace(row[column], value=value)}, texts)


def test_various_dates_digital_assets_and_totals(go):
    data = json.loads((Path(__file__).parents[1] / "samples" / "1099-consolidated-fake-6.json").read_text("utf-8"))
    screen = FakeScreen()
    assert "sales are typed as totals" in go(screen, "type", data)
    rows = [{c: v.value for c, v in r.items()} for r in screen.unit["sales"]]
    assert [(r["8949 Box"], r["Date Acq'd"], r[broker.FORCE]) for r in rows] == [
        ("A/D", "Various", "2"), ("G/J", "03/02/26", ""), ("H/K", "Various", "1"), ("X", "Various", "1"), ("X", "Various", "2")]
    assert rows[3]["Date Sold"] == "Various" and rows[3]["Desc"] == "14 SALES SHORT TERM"


def test_terms_and_dates():
    day = lambda t: datetime.strptime(t, "%m/%d/%Y")  # noqa: E731
    assert broker.term(day("02/10/2025"), day("02/10/2026")) == "S" and broker.term(day("02/10/2025"), day("02/11/2026")) == "L"
    assert broker.term(day("02/29/2024"), day("03/01/2025")) == "L"
    assert payers.matches("Date Sold", "06/05/2026", "6/05/26") and not payers.matches("Date Sold", "06/05/2026", "6/06/26")
    assert amount_text(525040) == "5250"


def test_foreign_tax_of_a_consolidated_form(go):
    screen, data = FakeScreen(), changed(div={"1a": 900, "7": 12, "12": 40}, foreign_income={"div": {"ordinary": 300}})
    assert "is finished" in go(screen, "type", data)
    row = screen.unit["div foreign"][0]
    assert (row["Foreign Tax Paid"].value, row["Foreign Ord Div"].value, row["X if Foreign"].value) == ("12", "300", "X")
    assert not screen.unit["div"] and row["Tax Exempt Amount"].value == "40"


def test_bond_premium_of_a_consolidated_form_is_a_second_line(go):
    screen, data = FakeScreen(), changed(int={"1": 400, "11": 25})
    assert "is finished" in go(screen, "type", data)
    assert [(r["Interest Income"].value, r["Type Code"].value) for r in screen.unit["int"]] == [("400", ""), ("25", "6")]


@pytest.mark.parametrize("div, rows", [({"1a": 460, "3": 150, "9": 70, "10": 40}, 1), ({"3": 150}, 0)])
def test_distributions_go_into_their_own_record(go, div, rows):
    screen, data = FakeScreen(), changed(div=div)
    assert "basis" in go(screen, "type", data)
    held = {c: cell.value for c, cell in screen.unit["distributions"][0].items() if cell.value}
    assert held["Nondividend Distribution"] == "150" and held["Year of Distribution"] == "2026" and "TSJ" not in held
    assert len(screen.unit["div"]) == rows and len(screen.unit["distributions"]) == 1
    with pytest.raises(Stop, match="STOP above"):
        go(screen, "type", data)


@pytest.mark.parametrize("year, stops", [("2025", False), ("2026", True)])
def test_the_record_of_an_earlier_year_stays(go, year, stops):
    screen = FakeScreen()
    screen.part = "distributions"
    screen.add_row()
    screen.part, row = None, screen.unit["distributions"][0]
    for column, value in (("Payer", "SAMPLE BROKERAGE ONE"), ("Year of Distribution", year), ("Nondividend Distribution", "9")):
        row[column] = replace(row[column], value=value)
    if stops:
        with pytest.raises(Stop, match="not on this form"):
            go(screen, "type", changed(div={"3": 150}))
    else:
        go(screen, "type", changed(div={"3": 150}))
        assert [r["Nondividend Distribution"].value for r in screen.unit["distributions"]] == ["9", "150"]


def test_state_tax_and_the_country_of_a_consolidated_form(go):
    lines = [{"state": "CO", "state_id": "CO-1", "tax": "40"}, {"state": "NC", "state_id": "NC-1", "tax": "30"}]
    data = changed(int_states=lines, div_states=lines[:1], country_code="FR",
                   sales=[{**FORM["sales"][0], "state": "CO", "state_tax": "12.60"}])
    screen = FakeScreen()
    assert "is finished" in go(screen, "type", data)
    assert [(r["State"].value, r["State W/H"].value, bool(r["Interest Income"].value)) for r in screen.unit["int"]] == [
        ("CO", "40", True), ("NC", "30", False)]
    assert screen.unit["div"][0]["State W/H"].value == "40" and screen.unit["fields"][broker.COUNTRY] == "FR"
    assert (screen.unit["sales"][0]["State"].value, screen.unit["sales"][0]["State W/H"].value) == ("CO", "13")
    with pytest.raises(Stop, match="needs its state"):
        broker.load(changed(sales=[{**FORM["sales"][0], "state_tax": "12"}]), "TEST01")
