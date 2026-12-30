"""k1.py and enter_k1.py on a fake folder of units. No UltraTax, made-up data only."""
import copy
import json
from argparse import Namespace
from pathlib import Path

import pytest

import enter_k1 as script
from spike import k1
from spike.entries import Ledger
from spike.interest import Stop
from spike.person import Person, Return
from spike.w2 import Focus

P, S, T = (json.loads(Path(f"samples/k1-{n}-fake.json").read_text(encoding="utf-8")) for n in ("1065", "1120s", "1041"))
TSJ, EIN, NAME = 20001, 20002, 20007  # on K1


def fields_of(kind):
    found = {i: {k1.UNIT} | {f for a, b in page.beside.items() for f in (a, *b)} for i, page in enumerate(kind.pages)}
    for form, boxes in k1.BOXES.items():
        for page, field in boxes.values() if k1.KINDS[form] is kind else ():
            found[page].add(field)
    found[0] |= set(kind.head.values())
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
        self.list_open, self.late = False, None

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
        assert set(shared) <= {(k1.OTHER, 20011)}, kind  # recapture of the housing credit has two codes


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
    _, _, pages, findings = k1.load(P, "TEST01")
    assert any("20A" in f.message for f in findings)
    assert not any("20A" in e.label for entries in pages.values() for e in entries.values())
