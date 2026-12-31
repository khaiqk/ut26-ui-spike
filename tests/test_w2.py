"""w2.py and enter_w2.py on a fake W2 screen. No UltraTax, made-up data only."""
import copy
import json
from argparse import Namespace
from dataclasses import replace
from pathlib import Path

import pytest

import enter_w2 as script
from spike import interest, w2
from spike.entries import Ledger, LedgerError
from spike.interest import Cell, Stop
from spike.person import Person, Return
from tests.test_interest import records_of

SAMPLE = json.loads(Path("samples/w2-fake.json").read_text(encoding="utf-8"))
# Tab order as recorded in atlas/screens/w2.md; 0 is an S button.
# As on UltraTax: T, S leads back to the employer and on to 20004, but Tab never comes to it.
ORDER = [20001, 20002, 20000, 20004, 0, 0, 20010, 20011, 20012, 20013, 20016, *range(20026, 20031), 20032,
         20033, 20034, 20035, *range(20043, 20051), *range(20017, 20026), *range(20036, 20043), 20052, 20053,
         *range(20054, 20061), *range(20062, 20069), *range(20070, 20077), *range(20078, 20094), 20031]


def blank_line():
    return {c: Cell(c, str(i), "", (0, 0, 9, 9), c == "Unit")
            for i, c in enumerate(("Code", "Description", "Amount", "State", "Form", "Unit"), 1)}


class FakeScreen:
    read_person = staticmethod(lambda: Return("2", Person(), Person()))

    def __init__(self, shows=lambda field, text: text):
        self.values, self.lines, self.at, self.open, self.shows, self.log = {}, {}, 0, None, shows, []
        self.calculated = set()

    def check(self):
        pass

    def open_w2(self):
        self.at = 0

    def go_to_top(self):
        self.at = ORDER.index(20000)

    units, passes = (), True

    def read_units(self):
        return None if self.units is None else list(self.units)

    def add_unit(self):
        self.log.append("add unit")
        self.values, self.lines, self.at = {}, {}, 0

    def focus(self):
        assert self.open is None, "a statement is open"
        return w2.Focus(ORDER[self.at], self.values.get(ORDER[self.at], ""))

    def forward(self):
        return self._step(1)

    def back(self):
        return self._step(-1)

    def _step(self, by):  # Tab passes by what UltraTax worked out itself
        at = self.at + by
        passed = {20000, *(self.calculated if self.passes else ())}
        while 0 <= at < len(ORDER) and (ORDER[at] in passed or any(
                r["Code"].value or r["Amount"].value for r in self.lines.get(ORDER[at], []))):
            at += by
        self.at = at if 0 <= at < len(ORDER) else self.at
        return self.focus()

    def click_ein(self):
        self.at = ORDER.index(20001)
        return self.focus()

    def open_unit(self, place, count=None, ticked=None):
        self.log.append(f"open unit {place + 1}")

    def go_to_tsj(self):
        self.at = ORDER.index(20000)
        return self.focus()

    def places(self, offsets):
        assert ORDER[self.at] in {**w2.BESIDE, **w2.CARRIED_BESIDE}
        return {f: f for f in offsets}

    def click_field(self, point, field):
        self.at = ORDER.index(point)
        return self.focus()

    def accept_overrule(self, entries, leave=False):
        self.overruled = [*getattr(self, "overruled", []), *entries] if leave else []
        return False

    def click_statement(self, point, field):
        self.at = ORDER.index(point)
        self.open_statement(field)
        return w2.Focus(field, "")

    def type_text(self, field, text, over=""):
        assert field == ORDER[self.at] and self.values.get(field, "") == over
        self.log.append(field)
        self.values[field] = self.shows(field, text)
        self.calculated.discard(field)
        # what UltraTax fills in itself, as seen on 2026-12-30
        fills = {20026: {20028: text, 20029: "3410", 20030: text, 20032: "798"},
                 20028: {20029: "3720", 20030: text, 20032: "856"}, 20030: {20032: "870"},
                 20023: {20024: "NC", 20025: "27601"}}.get(field, {})
        if field == 20026 and self.values.get(20028) and 20028 not in self.calculated:
            fills = {}  # assumed: boxes 4 to 6 follow a box 3 that was typed, not box 1
        for f, v in fills.items():
            if f in self.calculated or f not in self.values:
                self.values[f] = v
                self.calculated.add(f)
        return self.values[field]

    def open_statement(self, field):
        assert field == ORDER[self.at]
        self.open = field
        self.lines.setdefault(field, [blank_line()])

    def rows(self):
        return [dict(r) for r in self.lines[self.open]]

    def add_line(self):
        self.lines[self.open].append(blank_line())
        return self.lines[self.open][-1]

    def type_into(self, cell, text):
        for r in self.lines[self.open]:
            if r[cell.column] is cell:
                r[cell.column] = replace(cell, value=text)

    def statement_is_open(self):
        return self.open is not None

    def leave_statement(self):
        self.close_statement(self.open)

    def close_statement(self, field):
        self.values[field] = "total"
        self.open = None


def sample(**changes):
    return {**copy.deepcopy(SAMPLE), **changes}


def test_every_box_of_the_sample_gets_a_field():
    form, entries, statements = w2.load(SAMPLE, "TEST01")
    assert {b for b in entries} >= set(w2.BOXES.values()) | set(w2.TICKS.values()) | set(w2.EMPLOYER.values())
    assert entries[20062].text == "15000" and entries[20067].text == "TESTTOWN" and entries[20019].text == "300000002"
    assert [r["Code"] for r in statements[20044]] == ["C", "D", "DD", "W"]
    assert statements[20048] == [{"Description": "TEST OTHER", "Amount": "250"}]
    assert set(entries) | set(statements) <= set(ORDER)
    assert form.ein == "07-1112223" and w2.check_sums(SAMPLE) == []


@pytest.mark.parametrize("changes, reason", [
    ({"corrected": True}, "corrected"), ({"form": "1099-R"}, "not a W-2"), ({"extra": 1}, "extra"),
    ({"recipient": "J"}, "T or S"), ({"ein": "07-111"}, "EIN"), ({"boxes": {"1": 1, "9": 5}}, "box 9"),
    ({"boxes": {"1": -5}}, "negative"), ({"box13": ["other"]}, "box 13"), ({"control_number": "A+{TAB}"}, "not typed"),
    ({"box12": [{"code": "D", "amount": 1}, {"code": "D", "amount": 2}]}, "twice"),
    ({"box12": [{"code": "D", "amount": 0}]}, "box 12"), ({"box12": [{"code": "12", "amount": 1}]}, "not a code"),
    ({"box14": [{"amount": 5}]}, "box 14"), ({"states": [{}] * 5}, "four state"),
    ({"states": [{"county": "X"}]}, "unknown entry"), ({"employer": {"name": "X"}}, "address is missing"),
])
def test_a_form_that_cannot_be_placed_is_refused_whole(changes, reason):
    with pytest.raises(Stop, match=reason):
        w2.load(sample(**changes), "TEST01")


def test_sums_point_to_a_misread_box():
    wrong = sample(boxes={**SAMPLE["boxes"], "4": "3270"})
    assert [f.message for f in w2.check_sums(wrong)] == ["box 4 is not 6.2% of boxes 3 and 7"]
    assert w2.check_sums({"boxes": {"5": 300000, "6": 5250}}) == []  # Additional Medicare Tax


@pytest.mark.parametrize("kind, text, shown, same", [
    ("amount", "55000", "55,000", True), ("amount", "797.50", "798", False), ("ein", "071112223", "07-1112223", True),
    ("ein", "071112223", "07-1112232", False), ("digits", "27601", "27601-", True), ("tick", "X", "X", True),
    ("text", "TEST EMPLOYER", "Test  Employer", True), ("text", "TEST", "TEST EMPLOYER", False), ("tick", "X", "", False),
])
def test_matches(kind, text, shown, same):
    assert w2.matches(w2.Entry(1, "x", kind, text), shown) is same


@pytest.fixture
def go(tmp_path):
    ledger = Ledger(tmp_path / "entries.jsonl", "a made-up key for the tests")

    def run(screen, command, approved_by="", data=SAMPLE, units_checked=False, carried=False):
        lines = []
        script.run(Namespace(command=command, client="TEST01", approved_by=approved_by, person_checked=True, units_checked=units_checked, carried=carried), data, screen, ledger, lines.append)
        return "\n".join(lines)
    return run


def test_plan_touches_nothing_and_type_needs_approval(go):
    screen = FakeScreen()
    assert "Nothing was typed" in go(screen, "plan")
    with pytest.raises(Stop, match="approve"):
        go(screen, "type")
    assert screen.log == []


def test_the_whole_form_is_typed_read_back_and_finished_once(go):
    screen = FakeScreen(shows=lambda field, text: f"{int(text):,}" if field in w2.BOXES.values() else text)
    out = go(screen, "type", "XY")
    assert "is finished" in out and "REVIEW: fields filled" not in out
    assert screen.log[0] == "add unit" and screen.log[1] == 20000
    by_ultratax = {20029, 20032, 20024, 20025}  # boxes 4 and 6, state and zip came out right by themselves
    assert set(w2.load(SAMPLE, "TEST01")[1]) - set(screen.log) == by_ultratax
    assert len(screen.log) == len(set(screen.log))
    assert [r["Amount"].value for r in screen.lines[20044]] == ["150", "5000", "7000", "1200"]
    with pytest.raises(Stop, match="STOP above"):
        go(screen, "type", "XY")


def test_the_second_sample_goes_in_whole_and_only_boxes_3_and_5_are_typed_over(go):
    data = json.loads(Path("samples/w2-fake-2.json").read_text(encoding="utf-8"))
    assert w2.check_sums(data) == []
    screen = FakeScreen()
    base = screen.type_text
    figures = {20026: {20028: "47000", 20029: "2914", 20030: "47000", 20032: "682"}, 20028: {20029: "3100"},
               20030: {20032: "725"}, 20023: {20024: "VA", 20025: "23219"}, 20052: {20054: "47000"}}

    def type_text(field, text, over=""):
        shown = base(field, text, over)
        screen.values.update(figures.get(field, {}))
        screen.calculated.update({20054} if field == 20052 else ())
        return shown
    screen.type_text = type_text
    out = go(screen, "type", "XY", data)
    assert "is finished" in out and "REVIEW: fields filled" not in out
    assert out.count("typed over") == 2 and [len(r) for r in screen.lines.values()] == [2]


def test_the_third_sample_goes_in_whole_although_box_16_is_filled_from_box_1(go):
    data = json.loads(Path("samples/w2-fake-3.json").read_text(encoding="utf-8"))
    assert w2.check_sums(data) == []
    assert sum(int(line["wages"]) for line in data["states"]) == int(data["boxes"]["1"])
    screen = FakeScreen()
    base = screen.type_text

    def type_text(field, text, over=""):
        shown = base(field, text, over)
        if field in (20052, 20060):
            screen.values[field + 2] = "80000"
            screen.calculated.add(field + 2)
        if field == 20028:
            screen.values.update({20029: "5332", 20032: "1247"})
        if field == 20030:
            screen.values[20032] = "1247"
        if field == 20023:
            screen.values[20025] = "28202"
        return shown
    screen.type_text = type_text
    out = go(screen, "type", "XY", data)
    assert "is finished" in out and "REVIEW: fields filled" not in out
    assert (screen.values[20054], screen.values[20062]) == ("50000", "30000")


def test_a_wrong_value_stops_at_once_and_blocks_until_settled(go):
    screen = FakeScreen(shows=lambda field, text: "5500" if field == 20026 else text)
    with pytest.raises(Stop, match="Box 1: typed '55000'"):
        go(screen, "type", "XY")
    assert screen.log[-1] == 20026
    with pytest.raises(Stop, match="Box 1: expected"):
        screen.at = 0
        go(screen, "verify")
    with pytest.raises(Stop, match="STOP above"):
        go(screen, "type", "XY")
    assert "Abandoned" in go(screen, "abandon")
    with pytest.raises(LedgerError):
        go(screen, "abandon")


def test_resume_goes_on_in_the_unit_that_was_begun_and_in_no_other(go):
    screen = FakeScreen()
    real, screen.back = screen.back, lambda: screen.focus()  # the first run gets no further than T, S
    screen.click_ein = screen.focus
    with pytest.raises(Stop, match="EIN cannot be reached"):
        go(screen, "type", "XY")
    assert screen.log == ["add unit", 20000]
    screen.back = real
    with pytest.raises(Stop, match="look at the open unit"):
        go(screen, "resume")

    for values, reason in (({}, "not the one"), ({20000: "T", 20001: "99-9999999"}, "EIN already holds")):
        other = FakeScreen()
        other.values.update(values)
        with pytest.raises(Stop, match=reason):
            go(other, "resume", "XY")
        assert other.log == []

    assert "is finished" in go(screen, "resume", "XY")
    assert screen.log.count("add unit") == 1 and screen.log.count(20000) == 1
    with pytest.raises(LedgerError):
        go(screen, "resume", "XY")


def test_resume_finishes_a_unit_that_lacks_only_box_1_and_two_calculated_boxes(go):
    """The state in which the second run left the W-2 on 2026-12-30."""
    screen = FakeScreen()
    real, screen.click_field = screen.click_field, lambda point, field: w2.Focus(0, "")
    with pytest.raises(Stop, match="a click for field"):
        go(screen, "type", "XY")
    screen.click_field = real
    screen.values.update({20026: "", 20028: "59,000", 20029: "3,720", 20030: "59,000", 20032: "856"})
    screen.calculated = {20024, 20025, 20029, 20030, 20032}
    done = len(screen.log)
    assert "Box 12, line 4: already there" in go(screen, "resume", "XY")
    assert screen.log[done:] == [20026, 20030]
    assert [len(rows) for rows in screen.lines.values()] == [4, 1]


def test_a_late_answer_to_tab_does_not_end_the_reading(go):
    screen, late = FakeScreen(), []
    go(screen, "type", "XY")
    _, entries, statements = w2.load(SAMPLE, "TEST01")
    real = screen.forward

    def forward():
        if not late and ORDER[screen.at] == w2.EIN:
            late.append(True)
            return screen.focus()
        return real()
    screen.forward = forward
    screen.go_to_top()
    w2.verify(screen, entries, statements, lambda _: None)
    assert late


def test_resume_goes_on_in_a_half_typed_statement(go):
    """The state in which the third run left the second W-2: Code typed, no amount, statement open."""
    screen = FakeScreen()
    real = screen.type_into

    def type_into(cell, text):
        real(cell, text)
        if text == "D":
            raise Stop("the keyboard is not in a cell")
    screen.type_into = type_into
    with pytest.raises(Stop, match="not in a cell"):
        go(screen, "type", "XY")
    screen.type_into = real
    out = go(screen, "resume", "XY")
    assert "Done pressed" in out and "is finished" in out and "Box 12, line 1: already there" in out
    assert [r["Code"].value for r in screen.lines[20044]] == ["C", "D", "DD", "W"]
    assert screen.log.count("add unit") == 1


SAME = {"ein": "07-1112223", "name": "TEST EMPLOYER ONE", "recipient": "T"}


@pytest.mark.parametrize("units, message, settled_by_a_person", [
    ([{**SAME, "amounts": {"Box 1": "55,000", "Box 2": "6,000"}}], "already holds this form", False),
    ([{**SAME, "amounts": {"Box 1": "41,000", "Box 2": "6,000"}}], "may be from the same payer", True),
    ([SAME], "may be from the same payer", True),  # box 1 is filled, with what could not be read
    ([{**SAME, "amounts": {"Box 1": "", "Box 2": ""}}], "fill it in instead", True),
    ([{"ein": "", "name": "", "recipient": "T", "amounts": {"Box 1": "55,000"}}], "neither an EIN nor a name", True),
    (None, "were not read", True),
])
def test_a_w2_that_ultratax_already_has_stops_before_a_unit_is_added(go, units, message, settled_by_a_person):
    other = {"ein": "07-9998887", "name": "ANOTHER COMPANY", "amounts": {"Box 1": "55,000", "Box 2": "6,000"}}
    screen = FakeScreen()
    screen.units = units if units is None else [other, *units]
    for command in ("plan", "type"):
        with pytest.raises(Stop, match="STOP above"):
            go(screen, command, "XY")
    assert screen.log == []
    if settled_by_a_person:
        assert message in go(screen, "plan", units_checked=True)
        assert "is finished" in go(screen, "type", "XY", units_checked=True)
    else:
        with pytest.raises(Stop, match="STOP above"):
            go(screen, "type", "XY", units_checked=True)
        assert screen.log == []


def test_w2s_of_other_employers_do_not_stop_a_new_one(go):
    screen = FakeScreen()
    screen.units = [{"ein": "07-9998887", "name": "ANOTHER COMPANY", "amounts": {"Box 1": "55,000"}}]
    out = go(screen, "type", "XY")
    assert "ANOTHER COMPANY, EIN *****8887, box 1 55,000" in out and "is finished" in out


THIS_YEAR = json.loads(Path("samples/w2-fake-2.json").read_text(encoding="utf-8"))
LAST_YEAR = {20000: "T", 20001: "07-3334445", 20002: "Sample Works Two, Inc.", 20022: "200 SAMPLE AVENUE",
             20023: "Richmond", 20024: "VA", 20025: "23219", 20046: "X", 20052: "VA"}
UNITS = [{"ein": "07-9998887", "name": "ANOTHER COMPANY", "amounts": {"Box 1": "55,000"}},
         {"ein": "07-3334445", "name": "Sample Works Two, Inc.", "recipient": "T", "amounts": {"Box 1": "", "Box 2": ""}}]


def carried_over(passed_by=True, **changes):
    """A unit as UltraTax carries it over: no amounts, a box 12 line without one, and Tab may pass by what is filled."""
    screen = FakeScreen()
    screen.units = UNITS
    screen.values.update({**LAST_YEAR, **{int(f[1:]): v for f, v in changes.items()}})
    screen.values = {f: v for f, v in screen.values.items() if v}
    screen.calculated, screen.passes = set(screen.values) - {20000} if passed_by else set(), passed_by
    screen.lines[20044] = [{**blank_line(), "Code": Cell("Code", "1", "S", (0, 0, 9, 9), False)},
                           {**blank_line(), "Code": Cell("Code", "1", "DD", (0, 0, 9, 9), False)}]
    return screen


@pytest.mark.parametrize("passed_by", [True, False])
def test_last_years_unit_is_filled_in_and_no_other_is_added(go, passed_by):
    screen = carried_over(passed_by)
    with pytest.raises(Stop, match="STOP above"):
        go(screen, "type", "XY", THIS_YEAR)
    out = go(screen, "type", "XY", THIS_YEAR, carried=True)
    assert "is finished" in out and "Box 12, line 1: from last year, not on the form" in out
    assert screen.log[0] == "open unit 2" and "add unit" not in screen.log
    assert not set(screen.log) & set(LAST_YEAR)  # nothing that was there is typed again
    assert screen.values[20002] == "Sample Works Two, Inc." and screen.values[20026] == "47000"
    assert [(r["Code"].value, r["Amount"].value) for r in screen.lines[20044]] == [("S", ""), ("DD", "6500"), ("D", "3000")]


def test_plan_reads_last_years_unit_and_types_nothing(go):
    screen = carried_over()
    out = go(screen, "plan", data=THIS_YEAR, carried=True)
    assert "W-2 2 was carried over" in out and "Nothing was typed" in out and screen.log == ["open unit 2"]


def test_another_doubtful_unit_is_named_by_its_own_number(go):
    screen = carried_over()
    screen.units = [UNITS[1], UNITS[0], {"ein": "", "name": "", "amounts": {"Box 1": "55,000"}}]
    with pytest.raises(Stop, match="STOP above"):
        go(screen, "type", "XY", THIS_YEAR, carried=True)
    assert screen.log == []
    out = go(screen, "plan", data=THIS_YEAR, carried=True, units_checked=True)
    assert "REVIEW: unit 3 in UltraTax shows neither" in out and "REVIEW: unit 1" not in out


def test_a_blank_t_s_of_last_year_is_filled_in(go):
    screen = carried_over(f20000="")
    assert "T, S: typed" in go(screen, "type", "XY", THIS_YEAR, carried=True)


@pytest.mark.parametrize("changes, reason", [
    ({"f20022": "9 OLD ROAD"}, "address holds '9 OLD ROAD'"), ({"f20045": "X"}, "field 20045 holds 'X'"),
    ({"f20060": "NC"}, "field 20060 holds 'NC'"), ({"f20002": "OTHER COMPANY"}, "name holds"),
    ({"f20000": "S"}, "T, S holds"), ({"f20028": "9"}, "Box 3 holds '9'"), ({"f20001": "07-0000001"}, "not the unit"),
])
def test_last_years_unit_that_disagrees_stops_before_anything_is_typed_or_recorded(go, changes, reason):
    screen = carried_over(**changes)
    with pytest.raises(Stop, match=reason):
        go(screen, "type", "XY", THIS_YEAR, carried=True)
    assert screen.log == ["open unit 2"]
    with pytest.raises(LedgerError):  # no entry was begun
        go(screen, "abandon", data=THIS_YEAR)


def test_which_unit_is_filled_in_has_to_be_certain():
    form = w2.load(THIS_YEAR, "TEST01")[0]
    unit = UNITS[1]
    assert w2.unit_to_fill(form, UNITS) == 1
    for units in (None, [], [unit, unit], [{**unit, "recipient": "S"}], [{**unit, "ein": "4445"}],
                  [{**unit, "amounts": {"Box 1": "5"}}], [{k: v for k, v in unit.items() if k != "amounts"}]):
        with pytest.raises(Stop, match="expected one"):
            w2.unit_to_fill(form, units)


def test_a_stop_in_last_years_unit_can_be_gone_on_with(go):
    screen = carried_over()
    real, screen.accept_overrule = screen.accept_overrule, lambda *a, **k: (_ for _ in ()).throw(Stop("a notice"))
    with pytest.raises(Stop, match="a notice"):
        go(screen, "type", "XY", THIS_YEAR, carried=True)
    screen.accept_overrule = real
    assert "is finished" in go(screen, "resume", "XY", THIS_YEAR, carried=True)
    assert len([r for r in screen.lines[20044] if r["Code"].value]) == 3


def test_lines_of_last_year_keep_their_place_and_links_are_left_to_a_person():
    def row(code, description, amount="", form=""):
        return {c: Cell(c, "1", v, (0, 0, 9, 9), False)
                for c, v in (("Code", code), ("Description", description), ("Amount", amount), ("Form/Sch", form))}
    line = {"Description": "TEST DUES", "Amount": "300"}
    linked = row("3", "MEDICAL", form="K-1")
    assert w2.merge_lines(20048, [linked], [line])[1] == line
    with pytest.raises(Stop, match="linked"):
        w2.merge_lines(20048, [linked], [{"Description": "Medical", "Amount": "9"}])
    with pytest.raises(Stop, match="not on the form"):
        w2.merge_lines(20044, [row("S", "", "5")], [{"Code": "D", "Amount": "5"}])


def test_units_are_told_from_add_unit_by_the_separator():
    menu = [(40000, 0x100), (40001, 0x108), (40002, 0x100), (0, 0x803), (40004, 0x100)]
    assert w2.unit_places(menu) == (3, 1)
    no_tick = [(i, s & ~8) if s < 0x800 else (i, s) for i, s in menu]
    for other in (menu[:3], menu[:4], menu + menu[-1:], [(40001, 0x108), *menu[2:]], no_tick, []):
        with pytest.raises(Stop, match="menu"):
            w2.unit_places(other)


def test_a_unit_whose_box_1_was_passed_by_has_no_known_amounts():
    assert "amounts" not in w2.as_unit("T", "07-1112223", "X", {20027: "6,000"})
    assert w2.as_unit(" ", "", "", {20026: "", 20027: ""}) == {"ein": "", "name": "", "amounts": {"Box 1": "", "Box 2": ""}}


def test_nothing_is_overwritten():
    _, entries, statements = w2.load(SAMPLE, "TEST01")
    for field, reason in ((20001, "EIN already holds"), (20030, "Box 5 already holds")):
        screen = FakeScreen()
        screen.values[field] = "9"
        with pytest.raises(Stop, match=reason):
            w2.enter(screen, entries, statements, lambda text: None)
    screen = FakeScreen()
    screen.lines[20044] = [{**blank_line(), "Code": Cell("Code", "1", "S", (0, 0, 9, 9), False)}]
    with pytest.raises(Stop, match="Box 12, line 1: Code already holds"):
        w2.enter(screen, entries, statements, lambda text: None)
    # a box the form does not mention must be blank too: otherwise this is not a new unit
    screen = FakeScreen()
    screen.values[20033] = "9"
    with pytest.raises(Stop, match="not blank"):
        w2.enter(screen, {k: v for k, v in entries.items() if k != 20033}, statements, lambda text: None)


def test_what_ultratax_works_out_is_compared_and_only_boxes_3_to_6_are_typed_over():
    _, entries, statements = w2.load(SAMPLE, "TEST01")
    screen, lines = FakeScreen(), []
    w2.enter(screen, entries, statements, lines.append)
    assert [screen.values[f] for f in w2.FROM_BOX_1] == ["59000", "3720", "60000", "870"]
    assert "  Box 4: already there" in lines and "  Employer's zip: already there" in lines
    assert sum("typed over" in line for line in lines) == 2  # box 3 and box 5; 4 and 6 follow from them

    screen = FakeScreen()
    zip_code = {20025: replace(entries[20025], text="99999")}
    with pytest.raises(Stop, match="zip already holds something else"):
        w2.enter(screen, {**entries, **zip_code}, statements, lambda text: None)


def test_state_wages_that_ultratax_filled_differently_are_typed_over_but_nothing_else_is():
    _, entries, statements = w2.load(SAMPLE, "TEST01")

    def run(state_field, filled_field):
        screen, lines = FakeScreen(), []
        base = screen.type_text

        def type_text(field, text, over=""):
            shown = base(field, text, over)
            if field == state_field:
                screen.values[filled_field] = "55000"
                screen.calculated.add(filled_field)
            return shown
        screen.type_text = type_text
        w2.enter(screen, entries, statements, lines.append)
        return screen, lines
    for state_field, wages, text in ((20052, 20054, "40000"), (20060, 20062, "15000")):
        screen, lines = run(state_field, wages)
        assert screen.values[wages] == text
        assert any("wages, line" in line and "typed over the 55000" in line for line in lines)
    with pytest.raises(Stop, match="did not reach: tax, line 1"):
        run(20052, 20055)


def test_only_the_notice_about_a_box_of_the_form_is_accepted():
    _, entries, _ = w2.load(SAMPLE, "TEST01")
    told = "You have overruled a {} field from '55,000' to '{}', and your new value will be used in the calculation."
    assert w2.overrule_allowed(told.format("Calculated", "60,000"), entries)
    assert w2.overrule_allowed(told.format("Calculated", "15,000"), entries)  # box 16, line 2
    for kind, new in (("Calculated", "61,000"), ("Calculated", ""), ("Proforma", "60,000")):
        assert not w2.overrule_allowed(told.format(kind, new), entries)
    assert not w2.overrule_allowed("Delete this unit?", entries)


def test_a_click_that_reaches_another_field_stops():
    _, entries, statements = w2.load(SAMPLE, "TEST01")
    screen = FakeScreen()
    screen.click_field = lambda point, field: w2.Focus(20033, "1,000")
    with pytest.raises(Stop, match="reached 20033"):
        w2.enter(screen, entries, statements, lambda text: None)


def test_a_click_that_lands_beside_once_is_measured_again():
    """As on 2026-12-31: UltraTax scrolled after box 4 was typed over, and the click for box 5 reached box 11."""
    _, entries, statements = w2.load(SAMPLE, "TEST01")
    screen, clicks = FakeScreen(), []
    good = screen.click_field

    def click_field(point, field):
        clicks.append(field)
        return w2.Focus(20043, "") if len(clicks) == 2 else good(point, field)
    screen.click_field = click_field
    w2.enter(screen, entries, statements, lambda text: None)
    assert clicks[1] == clicks[2]  # the same field, once more
    assert [screen.values[f] for f in w2.FROM_BOX_1] == ["59000", "3720", "60000", "870"]


def test_after_a_stop_only_ultratax_own_figure_in_box_5_is_typed_over():
    """As on 2026-12-31: boxes 3 and 4 were typed over, and Tab then stopped on box 5."""
    _, entries, statements = w2.load(SAMPLE, "TEST01")
    typed = {f: entries[f].text for f in (20026, 20028, 20029)}
    for shown, ok in ((typed[20028], True), ("12345", False)):
        screen = FakeScreen()
        screen.passes = False
        screen.values = {**typed, 20030: shown}
        if ok:
            w2.enter(screen, entries, statements, lambda text: None)
            assert screen.values[20030] == "60000"
        else:
            with pytest.raises(Stop, match="Box 5 already holds"):
                w2.enter(screen, entries, statements, lambda text: None)


def test_only_box_1_counts_as_ultratax_own_state_wages():
    _, entries, _ = w2.load(SAMPLE, "TEST01")
    for field in w2.STATE_WAGES:
        assert w2._worked_out(field, f"{int(entries[20026].text):,}", entries)
        assert not w2._worked_out(field, "777", entries)


def test_no_amount_is_typed_when_tab_passes_by_the_employer(monkeypatch):
    _, entries, statements = w2.load(SAMPLE, "TEST01")
    monkeypatch.setitem(globals(), "ORDER", [f for f in ORDER if f != 20002])
    screen = FakeScreen()
    with pytest.raises(Stop, match="passed by the employer"):
        w2.enter(screen, entries, statements, lambda text: None)
    assert not set(screen.log) & set(w2.BOXES.values())


def test_a_field_that_tab_does_not_reach_stops(monkeypatch):
    _, entries, statements = w2.load(SAMPLE, "TEST01")
    monkeypatch.setitem(globals(), "ORDER", [f for f in ORDER if f != 20059])
    with pytest.raises(Stop, match="did not reach: locality, line 1"):
        w2.enter(FakeScreen(), entries, statements, lambda text: None)


def test_fields_ultratax_filled_itself_are_reported():
    _, entries, statements = w2.load(SAMPLE, "TEST01")
    screen = FakeScreen()
    w2.enter(screen, entries, statements, lambda text: None)
    screen.values[20053] = "XX"
    screen.at = 0
    assert w2.verify(screen, entries, statements, lambda text: None) == [20053]


def test_the_add_line_of_a_statement_is_told_apart_from_the_totals():
    columns = ["Code", "Description", "Amount"]
    elements = records_of([], columns)
    assert interest.parse_grid(elements, w2.STATEMENT_COLUMNS, "W-2") == []
    lines = interest.parse_grid(elements, w2.STATEMENT_COLUMNS, "W-2", add_line=True)
    assert [set(line) for line in lines] == [set(columns)]


def test_a_late_tab_does_not_end_the_typing():
    """As seen on 2026-12-30: the keyboard stayed on the employee's city, so the state line was never reached."""
    data = json.loads(Path("samples/w2-fake-5.json").read_text(encoding="utf-8"))
    data["employer"]["zip"] = "27601"  # the one the fake screen fills in
    entries, statements = w2.load(data, "T1")[1:3]
    screen, late = FakeScreen(), [20037]

    def forward():
        if screen.focus().field in late:
            late.clear()
            return screen.focus()
        return screen._step(1)
    screen.forward = forward
    w2.enter(screen, entries, statements, lambda *_: None)
    screen.go_to_top()
    assert not late and w2.verify(screen, entries, statements, lambda *_: None) is not None


SEVEN = json.loads(Path("samples/w2-fake-7.json").read_text(encoding="utf-8"))


def test_tips_and_overtime_are_not_typed_into_box_12():
    _, _, statements = w2.load(SEVEN, "TEST01")
    assert [r["Code"] for r in statements[20044]] == ["DD"]
    assert w2.schedule_1a(SEVEN) == [{"kind": "tips", "ttoc": "102", "amount": "2600"}, {"kind": "overtime", "amount": "850"}]


@pytest.mark.parametrize("changes, match", (
    ({"qualified_tips": [{"ttoc": "102", "amount": 3001}]}, "more qualified tips"),
    ({"qualified_tips": [{"ttoc": "000", "amount": 5}]}, "occupation code"),
    ({"qualified_tips": [{"ttoc": "102", "amount": 5}, {"ttoc": "102", "amount": 6}]}, "twice"),
    ({"qualified_overtime": 851}, "code TT"),
    ({"states": [{"state": "VA", "id": "30-078182838F-001"}]}, "16 characters")))
def test_tips_overtime_and_ids_that_do_not_fit_stop_before_typing(changes, match):
    with pytest.raises(Stop, match=match):
        w2.load({**SEVEN, **changes}, "TEST01")


def test_code_tp_needs_a_person_to_say_what_qualifies():
    with pytest.raises(Stop, match="qualified_tips"):
        w2.load({k: v for k, v in SEVEN.items() if k != "qualified_tips"}, "TEST01")
    assert w2.schedule_1a({**SEVEN, "qualified_tips": []}) == [{"kind": "overtime", "amount": "850"}]


@pytest.mark.parametrize("answers, folded", [(["A"], 0), (["", "A"], 1), ([Stop("the click would land on Pane"), "A"], 1),
                                             (["", "", ""], 2)])
def test_units_that_push_the_next_folder_away_are_folded(answers, folded):
    screen, way, folds = script.Screen.__new__(script.Screen), iter(answers), []

    def click(kind, name):
        screen.answer = next(way)
        if isinstance(screen.answer, Stop):
            raise screen.answer
    screen._click_once, screen._wait_for_screen = click, lambda seconds: screen.answer
    screen._fold_units = lambda: folds.append(1)
    if answers[-1] == "A":
        screen.go_elsewhere()
    else:
        with pytest.raises(Stop, match="did not open"):
            screen.go_elsewhere()
    assert len(folds) == folded


@pytest.mark.parametrize("shown, text, yes", [("TRIAL BR", "TRIAL BROKERAGE", True), ("", "5", True), ("TRIAL BROKERAGE", "TRIAL BROKERAGE", False),
                                              ("OTHER", "TRIAL BROKERAGE", False), ("1,234", "1234", False)])
def test_a_field_that_shows_only_the_beginning_is_read_again(shown, text, yes):
    assert w2.partly(shown, text) is yes


def test_a_unit_whose_click_was_missed_is_read_again():
    import enter_form
    import enter_w2

    class Menu(enter_form.Screen):
        def __init__(self):
            self.layout, self.shown, self.clicks = None, 0, 0

        def open_unit(self, place, count=None, ticked=None):
            if ticked and self.shown == ticked - 1:
                raise enter_w2.Missed("not opened")
            self.clicks += 1
            self.shown = place if self.clicks != 3 else self.shown  # the third click is lost
            return 4

    screen = Menu()
    real, enter_form.screens.read = enter_form.screens.read, lambda s, layout, entries: {"unit": s.shown}
    try:
        assert [u["unit"] for u in screen.units()] == [0, 1, 2, 3]
    finally:
        enter_form.screens.read = real


def menu_screen(monkeypatch, *menus):
    import enter_w2

    screen, answers = enter_w2.Screen("x.exe", "TEST01", 2026), iter(menus)
    monkeypatch.setattr(screen, "_unit_menu", lambda: next(answers))
    monkeypatch.setattr(enter_w2.windows, "menu_items", lambda menu: menu)
    monkeypatch.setattr(enter_w2.windows, "menu_point", lambda menu, place: (10, 10 * place))
    monkeypatch.setattr(enter_w2.windows, "click", lambda point: None)
    monkeypatch.setattr(enter_w2.w2, "unit_places", lambda menu: menu)
    monkeypatch.setattr(enter_w2.time, "sleep", lambda seconds: None)
    return screen


def test_a_unit_menu_that_comes_late_is_asked_for_again(monkeypatch):
    assert menu_screen(monkeypatch, None, (7, 0)).open_unit(0) == 7


def test_a_single_unit_has_no_menu(monkeypatch):
    assert menu_screen(monkeypatch, None, None).open_unit(0) is None


def test_units_are_never_cut_short_by_a_missing_menu(monkeypatch):
    with pytest.raises(Stop, match="not every unit"):
        menu_screen(monkeypatch, None, None).open_unit(3, 7, 2)
