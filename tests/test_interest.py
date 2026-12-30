"""interest.py and enter_1099_int.py on a fake statement. No UltraTax, made-up data only."""
from argparse import Namespace
from dataclasses import replace

import pytest

import enter_1099_int as script
from spike import interest
from spike.entries import Form, Ledger, NotCleared
from spike.interest import Cell, Stop

COLUMNS = ["F S", "TSJ", "Type Code", "Payer", "Interest Income", "Tax Exempt", "AMT Int Income (PAB)",
           "Early W/D Penalty", "Inv Exp", "Fed W/H", "State W/H", "US Ob ($ or %)", "In-State Muni ($ or %)",
           "In-State Source %", "State", "State Use"]
BANK = "FIRST TEST BANK"
FORM = Form("TEST01", 2026, "1099-INT", "07-1112223", "T", {"1": "1234", "4": "123"}, name="First Test Bank, Inc.")


def row(payer=BANK, tsj="T", **values):
    cells = {c: Cell(c, str(i), "", (i * 100, 0, i * 100 + 90, 20), c == "State Use")
             for i, c in enumerate(COLUMNS, 1)}
    for column, value in {"Payer": payer, "TSJ": tsj, **values}.items():
        cells[column] = replace(cells[column], value=value)
    return cells


class FakeScreen:
    def __init__(self, *rows, shows=lambda column, text: text):
        self.table, self.shows, self.typed = [dict(r) for r in rows], shows, []

    def rows(self):
        return [dict(r) for r in self.table]

    def type_into(self, cell, text):
        self.typed.append((cell.column, text))
        for r in self.table:
            if r[cell.column] is cell:
                r[cell.column] = replace(cell, value=self.shows(cell.column, text))


def records_of(rows, columns=COLUMNS):
    """What records.walk returns for a statement: grid, headers, rows, the add line and the totals."""
    out = []

    def add(parent, kind, name="", aid="", **more):
        out.append({"id": len(out), "parent": parent, "control_type": kind, "name": name, "automation_id": aid,
                    "has_value_pattern": True, "read_only": False, "value": "", "rect": [0, 0, 9, 9], **more})
        return len(out) - 1

    window = add(None, "Window", "Interest Income")
    tree = add(add(add(window, "Custom", aid="ultraGrid1"), "Custom", aid="Data Area"), "Tree")
    header = add(tree, "Header")
    for c in columns:
        add(header, "HeaderItem", c)
    for number, r in enumerate(rows):
        item = add(tree, "DataItem", aid=str(number))
        for c in columns:
            cell = add(item, "Edit", c, r[c].automation_id, value=r[c].value)
            add(cell, "Edit", aid="[Editor] Edit Area", value=r[c].value)
        child = add(add(item, "DataGrid", aid="0"), "DataItem", aid="0")
        add(child, "Edit", "OID Box", "19", value=" ")
    for kind in ("Edit", "Text"):  # the "add new item" line, then the totals
        item = add(tree, "DataItem", aid="-1")
        for c in columns:
            add(item, kind, c if kind == "Edit" else "", "1")
    return out


def test_parse_grid_reads_rows_and_leaves_out_the_add_line_and_totals():
    rows = interest.parse_grid(records_of([row(), row("OTHER", **{"Fed W/H": "5"})]))
    assert [r["Payer"].value for r in rows] == [BANK, "OTHER"]
    assert rows[1]["Fed W/H"].value == "5" and rows[0]["OID Box"].value == ""


def test_the_add_line_may_lack_the_cells_of_the_second_line():
    needed = frozenset({"Payer", "OID Box"})
    elements = [dict(e, name="OID Box") if e["name"] == "State Use" and e["control_type"] == "HeaderItem" else e
                for e in records_of([row()])]
    assert len(interest.parse_grid(elements, needed)) == 1
    assert "OID Box" not in interest.parse_grid(elements, needed, add_line=True)[0]


def test_parse_grid_stops_on_another_statement():
    with pytest.raises(Stop, match="not the Interest Income"):
        interest.parse_grid(records_of([], columns=["Code", "Description", "Amount"]))
    with pytest.raises(Stop, match="0 statement grids"):
        interest.parse_grid([])


def test_plan_fills_the_empty_row_of_the_payer():
    plan = interest.make_plan(FORM, [row("OTHER"), row()])
    assert plan == interest.Plan(1, [("Interest Income", "1234"), ("Fed W/H", "123")])
    cents = interest.make_plan(replace(FORM, amounts={"1": "1,234.5", "2": "0.05"}), [row()])
    assert cents.entries == [("Interest Income", "1235")]  # whole dollars, and 0.05 is none


@pytest.mark.parametrize("form, rows, reason", [
    (FORM, [row("OTHER")], "adding a row"),
    (FORM, [row(), row()], "exactly one"),
    (FORM, [row(**{"Interest Income": "7"})], "exactly one"),
    (FORM, [row(**{"US Ob ($ or %)": "50.000%"})], "exactly one"),
    (FORM, [row(tsj="S")], "belongs to S"),
    (replace(FORM, amounts={"1": 1, "3": 5}), [row()], "box 3"),
    (replace(FORM, amounts={"1": -1}), [row()], "negative"),
    (replace(FORM, name=""), [row()], "no payer"),
])
def test_plan_stops(form, rows, reason):
    with pytest.raises(Stop, match=reason):
        interest.make_plan(form, rows)


def enter(screen):
    rows = screen.rows()
    interest.enter(screen, interest.make_plan(FORM, rows), rows, report=lambda text: None)


def test_enter_types_every_amount_and_accepts_another_way_of_writing_it():
    screen = FakeScreen(row("OTHER"), row(), shows=lambda column, text: f"{int(text):,}.00")
    enter(screen)
    assert screen.typed == [("Interest Income", "1234"), ("Fed W/H", "123")]
    assert interest.find_entered(FORM, screen.rows()) == 1


def test_enter_stops_after_the_first_wrong_cell():
    screen = FakeScreen(row(), shows=lambda column, text: text[:-1])
    with pytest.raises(Stop, match="typed 1234, the cell shows '123'"):
        enter(screen)
    assert len(screen.typed) == 1


def test_enter_stops_when_something_else_changes():
    screen = FakeScreen(row(), row("OTHER"))
    original = screen.type_into

    def type_into(cell, text):
        original(cell, text)
        screen.table[1]["Fed W/H"] = replace(screen.table[1]["Fed W/H"], value="9")

    screen.type_into = type_into
    with pytest.raises(Stop, match="row 2, Fed W/H changed"):
        enter(screen)


def test_enter_types_nothing_when_the_screen_changed_since_the_plan():
    screen = FakeScreen(row())
    rows = screen.rows()
    plan = interest.make_plan(FORM, rows)
    screen.table[0]["Payer"] = replace(screen.table[0]["Payer"], value="OTHER")
    with pytest.raises(Stop):
        interest.enter(screen, plan, rows)
    assert screen.typed == []


@pytest.fixture
def go(tmp_path):
    """Runs the script with the made-up sample form."""
    ledger = Ledger(tmp_path / "entries.jsonl", "a made-up key for the tests")

    def run(screen, command, approved_by=""):
        lines = []
        args = Namespace(command=command, client="TEST01", form="samples/1099-int-fake.json", payer_from_row=1,
                         approved_by=approved_by)
        script.run(args, screen, ledger, lines.append)
        return "\n".join(lines)
    return run


def test_plan_types_nothing_and_type_needs_approval(go):
    screen = FakeScreen(row())
    assert "Nothing was typed" in go(screen, "plan")
    with pytest.raises(Stop, match="approve"):
        go(screen, "type")
    assert screen.typed == []


def test_type_then_confirm_then_a_second_time_is_stopped(go):
    screen = FakeScreen(row())
    assert "read back" in go(screen, "type", "XY")
    assert len(screen.typed) == 3
    assert "is finished" in go(screen, "confirm")
    with pytest.raises(Stop):  # the row is no longer empty
        go(screen, "type", "XY")
    screen.table = [row()]     # and even with an empty row the ledger knows the form
    with pytest.raises(Stop, match="STOP above"):
        go(screen, "type", "XY")
    assert len(screen.typed) == 3


def test_an_interrupted_entry_blocks_the_next_one_until_abandoned(go):
    screen = FakeScreen(row(), shows=lambda column, text: "9")
    with pytest.raises(Stop):
        go(screen, "type", "XY")
    with pytest.raises(Stop, match="0 rows hold this form"):
        go(screen, "confirm")
    with pytest.raises((Stop, NotCleared)):
        go(screen, "type", "XY")
    assert len(screen.typed) == 1
    with pytest.raises(Stop):  # a half-typed amount is still there
        go(screen, "abandon")
    screen.table = [row()]
    assert "abandoned" in go(screen, "abandon")
    screen.shows = lambda column, text: text
    assert "read back" in go(screen, "type", "XY")
