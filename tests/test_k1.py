"""k1.py and enter_k1.py on a fake folder of units. No UltraTax, made-up data only."""
import copy
import json
from argparse import Namespace
from dataclasses import replace
from pathlib import Path

import pytest

import enter_k1 as script
from spike import k1
from spike.entries import Ledger
from spike.interest import Cell, Stop
from spike.person import Person, Return
from spike.w2 import Focus

P, S, T = (json.loads(Path(f"samples/k1-{n}-fake.json").read_text(encoding="utf-8")) for n in ("1065", "1120s", "1041"))
TSJ, EIN, NAME = 20001, 20002, 20007  # on K1


def fields_of(kind):
    found = {i: {k1.UNIT} | {f for a, b in page.beside.items() for f in (a, *b)} for i, page in enumerate(kind.pages)}
    for form, boxes in k1.BOXES.items():
        for page, field in boxes.values() if k1.KINDS[form] is kind else ():
            found[page].add(field)
    for part in kind.parts.values():
        found[part.page].add(part.sheet.field or k1.UNIT)
    found[0] |= set(kind.head.values())
    for form, (_, page) in k1.FOREIGN_BOX.items():
        if k1.KINDS[form] is kind:
            found[page] |= {20002, *k1.FOREIGN_TEXT.values(), *k1.FOREIGN_AMOUNT.values(), *k1.FOREIGN_TAX.values()}
    if kind is k1.PASS:
        for page, fields in k1.BASIS_AMOUNT.values():
            found[page] |= {k1.CALCULATE, *fields.values()}
        found[k1.SHAREHOLDER] |= set(k1.ACQUIRED.values())
        found[k1.AT_RISK] |= {k1.RISK_CODE, *k1.RISK_AMOUNT.values()}
    for page, field in (kind.passive, kind.niit, kind.reit, (kind.qbi_page, kind.sstb), *((kind.qbi_page, f) for f in kind.qbi.values())):
        found[page].add(field)
    return {i: sorted(f) for i, f in found.items()}


def unit(kind=k1.PASS, **head):
    made = {i: {f: "" for f in fields} for i, fields in fields_of(kind).items()}
    made[0].update({int(k[1:]): v for k, v in head.items()})
    return made


OTHER = dict(_20001="T", _20002="07-9990000", _20007="ANOTHER ONE")


class FakeScreen:
    """Tab passes by whatever is filled, except the unit number."""
    read_person = staticmethod(lambda: Return("2", Person(), Person()))


    def __init__(self, *units, breaks=None, kind=k1.PASS):
        self.kind, self.fields = kind, fields_of(kind)
        self.table, self.at, self.page, self.field, self.breaks, self.typed = list(units), 0, 0, k1.UNIT, breaks, []
        self.list_open, self.late, self.part, self.rows_of, self.breaks_in = False, None, None, {}, None

    values = property(lambda self: self.table[self.at][self.page])

    def units(self):
        self.page = 0
        return [str(i) for i in range(len(self.table))], [{f: u[0][f] for f in self.kind.telling} for u in self.table]

    def come_back(self, name):
        return [str(i) for i, u in enumerate(self.table) if u[0][self.kind.head["name"]].casefold() == name.casefold()]

    def open_unit_named(self, name):
        self.at, self.page = int(name), 0

    def add_unit(self):
        self.table.append(unit(self.kind))
        self.at = len(self.table) - 1

    def show(self, page):
        if not self.table:  # an empty folder shows a blank unit
            self.add_unit()
        assert page == 0 or self.table[self.at][0][20002], "Data must be entered on input screen K1 before proceeding."
        self.page, self.field = page, k1.UNIT

    def go_to_top(self):
        self.list_open = False
        self.field = k1.UNIT

    def focus(self):
        return Focus(self.field, str(self.at + 1) if self.field == k1.UNIT else self.values[self.field], self.field == k1.UNIT)

    def forward(self):
        if self.late == (self.page, self.field):  # this Tab is answered too late, once
            self.late = None
            return self.focus()
        later = [f for f in self.fields[self.page] if f > self.field and (self.page or f not in (TSJ, *self.kind.head.values()) or f != TSJ and not self.values[f])]
        self.field = later[0] if later else self.field
        return self.focus()

    def places(self, offsets):
        assert offsets == self.kind.pages[self.page].beside[self.field]
        return {f: (self.page, f) for f in offsets}

    def click_field(self, point, field):
        assert point == (self.page, field)
        if self.list_open:  # the click only closes the list of the field typed into
            self.list_open = False
            return self.focus()
        self.field = field
        return self.focus()

    def type_text(self, field, text, over=""):
        assert field == self.field and not self.values[field]
        if self.breaks == (self.page, field):
            raise Stop("the keyboard left")
        self.typed.append((self.page, field))
        self.list_open = field == TSJ and self.page == 0
        self.values[field] = f"{int(text):,}" if (self.page or field > 20027 and self.kind is k1.TRUST) and text.lstrip("-").isdigit() else text
        return self.values[field]


    def statement_is_open(self):
        return self.part is not None

    def _press_done(self):
        self.part = None

    def open_part(self, part):
        assert self.part is None and self.kind.parts[part].page == self.page
        self.part = part
        self.rows_of.setdefault((self.at, part), [])

    def all_rows(self):
        return [dict(r) for r in self.rows_of[self.at, self.part]]

    rows = all_rows

    def activate(self, number):
        pass

    def add_row(self):
        self.rows_of[self.at, self.part].append({c: Cell(c, "1", "", (0, 0, 9, 9), False) for c in self.kind.parts[self.part].sheet.needed})

    def type_into(self, cell, text):
        if self.breaks_in == (self.part, cell.column):
            raise Stop("the keyboard left")
        rows, sheet = self.rows_of[self.at, self.part], self.kind.parts[self.part].sheet
        row = next(r for r in rows if r[cell.column] is cell)
        self.typed.append((self.part, cell.column, text))
        row[cell.column] = replace(cell, value=f"{int(text):,}" if cell.column in sheet.columns.values() else text)
        if sheet.field:  # the field beside the button shows the total
            total = sum(int(r[c].value.replace(",", "") or 0) for r in rows for c in sheet.columns.values() if c != "Tax Exempt Amount")
            self.values[sheet.field] = f"{total:,}" if total else ""


@pytest.fixture
def go(tmp_path):
    ledger = Ledger(tmp_path / "entries.jsonl", "a made-up key for the tests")

    def run(screen, command, data=P, approved_by="XY"):
        lines = []
        script.run(Namespace(command=command, client="TEST01", approved_by=approved_by, person_checked=True), data, screen, ledger, lines.append)
        return "\n".join(lines)
    return run


def changed(base=P, **changes):
    return {**copy.deepcopy(base), **changes}


@pytest.mark.parametrize("data", (P, S))
def test_a_form_goes_into_a_new_unit_once(go, data):
    screen = FakeScreen(unit(**OTHER))
    assert "Nothing was typed" in go(screen, "plan", data) and not screen.typed
    assert "is finished" in go(screen, "type", data)
    assert len(screen.table) == 2 and not any(v for p in range(1, 7) for v in screen.table[0][p].values())
    assert screen.table[1][k1.ACTIVITY][20017].startswith("-")
    count = len(screen.typed)
    with pytest.raises(Stop, match="STOP above"):
        go(screen, "type", data)
    assert len(screen.typed) == count


def test_a_trust_goes_into_the_empty_folder_and_a_second_into_a_new_unit(go):
    screen = FakeScreen(kind=k1.TRUST)
    assert "is finished" in go(screen, "type", T) and len(screen.table) == 1
    assert "is finished" in go(screen, "type", changed(T, ein="07-3336664", name="OTHER TRUST")) and len(screen.table) == 2


def test_a_unit_without_amounts_is_filled_in(go):
    screen = FakeScreen(unit(**OTHER), unit(_20001="T", _20002="07-1114441", _20007="Sample Partners Four", _20013="NC"))
    assert "To fill in: unit 2" in go(screen, "type")
    assert len(screen.table) == 2 and (0, EIN) not in screen.typed


@pytest.mark.parametrize("page, field, value", ((k1.ACTIVITY, 20015, "24,000"), (k1.ACTIVITY, 20015, "5"),
                                                (k1.OTHER, 20009, "12"), (0, 20020, "1 OLD ROAD")))
def test_a_unit_that_holds_something_else_or_amounts_stops(go, page, field, value):
    made = unit(_20001="T", _20002="07-1114441", _20007="SAMPLE PARTNERS FOUR")
    made[page][field] = value
    screen = FakeScreen(made)
    with pytest.raises(Stop, match="already holds|does not agree"):
        go(screen, "type")
    assert not screen.typed


@pytest.mark.parametrize("head", (dict(_20001="T", _20002=""), dict(_20001="", _20002="07-1114441")))
def test_a_unit_that_cannot_be_told_stops(go, head):
    screen = FakeScreen(unit(**head))
    with pytest.raises(Stop, match="STOP above"):
        go(screen, "type")
    assert not screen.typed


def test_a_unit_of_the_other_spouse_is_told(go):
    screen = FakeScreen(unit(_20001="S", _20002="07-1114441"))
    assert "another or no person" in go(screen, "plan") and "To add" in go(screen, "plan")


@pytest.mark.parametrize("breaks", ((0, 20001), (k1.ACTIVITY, 20026), (k1.QBI, 20019)))
def test_resume_goes_on_in_the_same_unit(go, breaks):
    screen = FakeScreen(unit(**OTHER), breaks=breaks)
    with pytest.raises(Stop, match="keyboard left"):
        go(screen, "type")
    screen.breaks = None
    assert "is finished" in go(screen, "resume")
    assert len(screen.table) == 2 and len(screen.typed) == len(set(screen.typed))


def test_a_late_answer_to_tab_does_not_end_the_reading(go):
    screen = FakeScreen(unit(**OTHER))
    screen.late = (k1.ACTIVITY, 20017)
    assert "is finished" in go(screen, "type")
    assert len(screen.typed) == len(set(screen.typed))


def test_verify_finds_a_changed_figure(go):
    screen = FakeScreen(breaks=(k1.QBI, 20020))
    with pytest.raises(Stop):
        go(screen, "type")
    screen.table[0][k1.QBI][20020] = "40,001"
    with pytest.raises(Stop, match="ubia"):
        go(screen, "verify")


@pytest.mark.parametrize("data", (
    changed(boxes={"1": 5, "15A": 10}), changed(boxes={"5": -5}), changed(qbi={"other": 1}), changed(amended=True),
    changed(passive_code=None), changed(niit_code=None), changed(partner_type=None), changed(S, partner_type=1),
    changed(recipient="X"), changed(name=""), changed(zip=""), changed(capital=5), changed(form="K-1 990"), changed(T, partner_type=1), changed(T, boxes={"6": -5}), changed(T, qbi={"royalty": 5})))
def test_what_cannot_be_placed_refuses_the_whole_form(data):
    with pytest.raises(Stop):
        k1.load(data, "TEST01")


def test_every_field_belongs_to_one_box():
    for kind, boxes in k1.BOXES.items():
        shared = [p for p in boxes.values() if list(boxes.values()).count(p) > 1]
        assert set(shared) <= {(k1.OTHER, 20011), (k1.SELF, 20021)}, kind  # the housing credit and its recapture have two codes


@pytest.mark.parametrize("base, boxes, match", (
    (P, {"17B": 5}, "17b ordinary"), (P, {"20F": 5, "20G": 5}, "same field"), (S, {"19B": 5}, "no agreed field"),
    (T, {"12G": 5}, "12g after 1986"), (P, {"13B": -5}, "negative")))
def test_a_split_or_shared_box_is_not_guessed(base, boxes, match):
    with pytest.raises(Stop, match=match):
        k1.load(changed(base, boxes=boxes), "TEST01")


def test_the_reit_dividends_go_to_a_screen_of_their_own():
    for data, place in ((P, (k1.REIT, 20006)), (S, (k1.REIT, 20006)), (T, (2, 20031))):
        pages = k1.load(changed(data, qbi={"reit_dividends": 70}), "TEST01")[2]
        assert pages[place[0]][place[1]].text == "70"


def test_box_20a_is_told_but_not_typed():
    _, _, pages, _, findings = k1.load(P, "TEST01")
    assert any("20A" in f.message for f in findings)
    assert not any("20A" in e.label for entries in pages.values() for e in entries.values())


P5, S4, T4 = (json.loads(Path(f"samples/k1-{n}.json").read_text(encoding="utf-8")) for n in ("1065-fake-5", "1120s-fake-4", "1041-fake-4"))


@pytest.mark.parametrize("data", (P5, S4, T4))
def test_boxes_that_are_lines_of_a_statement(go, data):
    kind = k1.KINDS[data["form"]]
    screen = FakeScreen(kind=kind)
    said = go(screen, "type", data)
    assert "is finished" in said and "NOT typed" in said
    assert {p for _, p in screen.rows_of} == set(k1.load(data, "TEST01")[3])
    with pytest.raises(Stop, match="STOP above"):
        go(screen, "type", data)


@pytest.mark.parametrize("breaks", (("interest", "Tax Exempt Amount"), ("other deductions", "Amount"), ("credits", "Credit Form"),
                                    ("recapture", "Amount")))
def test_resume_goes_on_in_a_half_typed_statement(go, breaks):
    screen = FakeScreen()
    screen.breaks_in = breaks
    with pytest.raises(Stop, match="keyboard left"):
        go(screen, "type", P5)
    screen.breaks_in = None
    assert "is finished" in go(screen, "resume", P5)
    assert len(screen.typed) == len(set(screen.typed))


def test_a_changed_line_and_a_foreign_line_are_found(go):
    screen = FakeScreen(breaks=(k1.QBI, 20020))
    data = changed(P5, qbi={"ordinary": 5, "ubia": 7})
    with pytest.raises(Stop):
        go(screen, "type", data)
    screen.breaks = None
    row = screen.rows_of[0, "credits"][0]
    row["Amount"] = replace(row["Amount"], value="9")
    with pytest.raises(Stop, match="look like the one that was begun"):
        go(screen, "resume", data)


def test_a_unit_with_a_statement_total_is_not_filled_in(go):
    made = unit(_20001="T", _20002=P5["ein"], _20007=P5["name"])
    made[k1.ACTIVITY][20064] = "12"
    screen = FakeScreen(made)
    with pytest.raises(Stop, match="does not agree"):
        go(screen, "type", P5)
    assert not screen.typed


def test_exempt_interest_shares_the_line_of_the_taxable_interest():
    _, _, pages, lines, _ = k1.load(changed(P, boxes={"5": 90, "18A": 40}), "TEST01")
    assert lines["interest"] == [{"Payer": P["name"], "Interest Income": "90", "Tax Exempt Amount": "40"}]
    assert 20026 not in pages[k1.ACTIVITY]
    assert k1.load(changed(P, boxes={"5": 90}), "TEST01")[2][k1.ACTIVITY][20026].text == "90"


def test_the_statements_do_not_share_a_box_with_the_fields():
    for kind in k1.KINDS:
        assert not set(k1.LINES[kind]) & set(k1.BOXES[kind]) and set(k1.LINES[kind].values()) <= set(k1.KINDS[kind].parts)


@pytest.mark.parametrize("base, more, match", (
    (P, dict(boxes={"13V": 5}), "has to give description, type_code"),
    (P, dict(boxes={"13V": 5}, details={"13V": {"description": "X", "type_code": "9"}}), "not one that is known"),
    (P, dict(boxes={"11F": 5}, details={"11F": {"description": "(X)"}}), "description that can be typed"),
    (P, dict(boxes={"11ZZ": 5}), "11zz schedule 1, 11zz schedule e"), (P, dict(boxes={"11E": -5}), "negative"),
    (P, dict(boxes={"15J": -5}), "negative"), (P, dict(boxes={"18A": -5}), "negative"),
    (P, dict(boxes={"15C": 5, "15D": 5}), "same field"), (P, dict(boxes={"20H": 5}), "no agreed field"),
    (P, dict(boxes={"1": 5}, details={"1": {"description": "X"}}), "need none"),
    (P, dict(boxes={"1": 5}, person_handles=["15J"]), "belongs under boxes"),
    (T, dict(boxes={"13E": 5}), "no agreed field"), (T, dict(boxes={"13R other": 5}, details={"13R other": {"type_code": "1"}}), "not one")))
def test_a_line_that_is_not_clear_refuses_the_form(base, more, match):
    with pytest.raises(Stop, match=match):
        k1.load(changed(base, **more), "TEST01")


def test_a_loss_can_be_a_line():
    data = changed(P, boxes={"11ZZ schedule E": -1500}, details={"11ZZ schedule E": {"description": "OTHER LOSS"}})
    assert k1.load(data, "TEST01")[3]["other income"] == [{"Description": "OTHER LOSS", "Amount": "-1500"}]


FOREIGN = {"category": "C", "country_code": "CA", "country": "Canada", "date": "12/31/26",
           "gross_income": 400, "qualified_dividends": 300, "tax_dividends": 40, "tax_interest": 10}
F6, F5, F4 = (json.loads(Path(f"samples/k1-{n}.json").read_text(encoding="utf-8")) for n in ("1065-fake-6", "1120s-fake-5", "1041-fake-5"))


@pytest.mark.parametrize("data, screens", ((F6, {k1.FOREIGN, k1.PARTNER}), (F5, {k1.FOREIGN, k1.SHAREHOLDER}), (F4, {4})))
def test_foreign_taxes_and_basis_have_screens_of_their_own(go, data, screens):
    screen = FakeScreen(kind=k1.KINDS[data["form"]])
    assert "is finished" in go(screen, "type", data)
    assert screens == {p for p, _ in screen.typed if p >= screen.kind.common}


@pytest.mark.parametrize("base, box", ((P, "21"), (S, "16F"), (T, "14B")))
def test_foreign_taxes_have_to_add_up(base, box):
    page = k1.FOREIGN_BOX[base["form"]][1]
    pages = k1.load(changed(base, boxes={box: 50}, foreign=FOREIGN), "TEST01")[2]
    assert pages[page][20057].text == "40" and pages[page][20033].text == "400"
    for boxes, foreign in (({box: 51}, FOREIGN), ({}, FOREIGN), ({box: 50}, None), ({box: 50}, {**FOREIGN, "country": ""}),
                           ({box: 50}, {**FOREIGN, "category": "X"}), ({box: 50}, {**FOREIGN, "date": "accrued"}),
                           ({box: 50}, {**FOREIGN, "losses": 5}), ({box: 50}, {**FOREIGN, "gross_income": -400})):
        with pytest.raises(Stop, match="foreign|add up"):
            k1.load(changed(base, boxes=boxes, foreign=foreign), "TEST01")


@pytest.mark.parametrize("base, basis", (
    (P, {"cash": 5}), (P, {"beginning": 5, "acquired": "gift"}), (S, {"beginning": 5}), (S, {"beginning": 5, "acquired": "won"}),
    (P, {"beginning": -5}), (P, {"beginning": 5, "loans": 5}), (T, {"beginning": 5})))
def test_an_unclear_basis_refuses_the_form(base, basis):
    with pytest.raises(Stop, match="basis"):
        k1.load(changed(base, basis=basis), "TEST01")


def test_a_basis_of_nothing_still_asks_for_the_worksheet():
    pages, findings = k1.load(changed(P, basis={"beginning": 0}), "TEST01")[2::2]
    assert set(pages[k1.PARTNER]) == {k1.CALCULATE} and any(f.code == "basis" for f in findings)


def test_a_loan_repaid_has_its_field_and_is_told():
    data = json.loads((Path(__file__).parents[1] / "samples" / "k1-1120s-fake-6.json").read_text("utf-8"))
    pages, findings = k1.load(data, "TEST01")[2], k1.load(data, "TEST01")[4]
    assert pages[k1.BASIS][20052].text == "450" and "loan" in {f.code for f in findings}


def test_at_risk_has_a_screen_of_its_own(go):
    data = json.loads(Path("samples/k1-1065-fake-7.json").read_text(encoding="utf-8"))
    screen = FakeScreen(kind=k1.KINDS[data["form"]])
    assert "is finished" in go(screen, "type", data)
    assert {f for p, f in screen.typed if p == k1.AT_RISK} == {20007, 20009, 20010, 20021, 20022, 20025, 20026}


@pytest.mark.parametrize("base, risk", (
    (T, {"code": 1, "beginning": 5, "beginning_amt": 5}), (P, {"code": 4, "beginning": 5, "beginning_amt": 5}),
    (P, {"code": 1, "beginning": 5}), (P, {"code": 1, "beginning": 5, "beginning_amt": 5, "increase": 1}),
    (S, {"code": 2, "beginning": -5, "beginning_amt": 5}), (S, {"code": 2, "beginning": 5, "beginning_amt": 5, "loans": 1})))
def test_an_unclear_amount_at_risk_refuses_the_form(base, risk):
    with pytest.raises(Stop, match="at_risk"):
        k1.load(changed(base, at_risk=risk), "TEST01")


@pytest.mark.parametrize("opens_at, clicks", ((1, 1), (2, 2), (3, 2)))
def test_a_missed_click_on_add_unit_is_seen(monkeypatch, opens_at, clicks):
    clock, pressed = [0], []
    monkeypatch.setattr(script.time, "time", lambda: clock[0])
    monkeypatch.setattr(script.time, "sleep", lambda s: clock.__setitem__(0, clock[0] + s))
    monkeypatch.setattr(script.Screen.__mro__[1], "add_unit", lambda self: pressed.append(1))
    screen = object.__new__(script.Screen)
    screen.kind = k1.PASS
    screen.focus = lambda: Focus(20002, "" if len(pressed) >= opens_at else "07-1231234")
    if opens_at > 2:
        with pytest.raises(Stop, match="no unit was added"):
            screen.add_unit()
    else:
        screen.add_unit()
    assert len(pressed) == clicks


@pytest.mark.parametrize("kind, box", [("K-1 1065", "11B i"), ("K-1 1065", "11B ii"), ("K-1 1120S", "10B i"), ("K-1 1120S", "10B ii")])
def test_a_casualty_loss_is_typed_without_its_sign_and_a_gain_is_refused(kind, box):
    data = {"form": kind, "year": 2026, "recipient": "T", "ein": "07-0000001", "name": "SAMPLE", "state": "NC",
            "passive_code": 3, "niit_code": 2, "boxes": {box: -120}} | ({"partner_type": 1} if kind == "K-1 1065" else {})
    page, field = k1.BOXES[kind][box.lower()]
    assert k1.load(data, "c")[2][page][field].text == "120"
    with pytest.raises(Stop, match="is a gain"):
        k1.load(data | {"boxes": {box: 120}}, "c")
