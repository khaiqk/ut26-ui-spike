"""screens.py, forms.py and enter_form.py on a fake screen of fields. No UltraTax, made-up data only."""
import json
from argparse import Namespace
from pathlib import Path

import pytest

import enter_form as script
from spike import forms, screens
from spike.entries import Ledger
from spike.interest import Stop
from spike.person import Person, Return
from spike.w2 import Focus

SSA = json.loads(Path("samples/ssa1099-fake.json").read_text(encoding="utf-8"))
SPOUSE = json.loads(Path("samples/ssa1099-fake-2.json").read_text(encoding="utf-8"))


class FakeScreen:
    """Tab goes through `order`; other fields are reached by a click. `fills`: field -> what UltraTax adds."""
    read_person = staticmethod(lambda: Return("2", Person(), Person()))


    def __init__(self, order, fills=None, shows=lambda field, text: text):
        self.order, self.fills, self.shows = order, fills or {}, shows
        self.values, self.at, self.typed, self.accepted = {}, order[0], [], 0
        self.all = [self.values]

    def go_to_top(self):
        self.at = self.order[0]

    def open(self):  # UltraTax comes back to the first unit
        self.show_unit(0, len(self.all))

    def units(self, entries=()):
        found = []
        for place in range(len(self.all)):
            self.show_unit(place, len(self.all))
            found.append(screens.read(self, forms.SSA_1099, dict(entries)))
        return found

    def show_unit(self, place, count):
        assert count == len(self.all)
        self.values = self.all[place]
        self.go_to_top()

    def add_unit(self):
        self.all.append({})
        self.show_unit(len(self.all) - 1, len(self.all))

    def focus(self):
        return Focus(self.at, self.values.get(self.at, ""))

    def forward(self):
        i = self.order.index(self.at) + 1 if self.at in self.order else 1
        self.at = self.order[min(i, len(self.order) - 1)]
        return self.focus()

    def places(self, offsets):
        return offsets

    def click_field(self, point, field):
        self.at = field
        return self.focus()

    def type_text(self, field, text, over=""):
        assert field == self.at and self.values.get(field, "") == over
        self.typed.append(field)
        self.values[field] = self.shows(field, text)
        for other, value in self.fills.get(field, {}).items():
            self.values[other] = value
        return self.values[field]

    def accept_overrule(self, entries, leave=False):
        if leave:
            self.accepted += 1
            self.forward()
        return leave


def ssa_screen(**more):
    return FakeScreen([20002, 20004, 20005, 20006, 20007, 20008, 20010, *range(20011, 20024)], **more)


@pytest.fixture
def go(tmp_path):
    ledger = Ledger(tmp_path / "entries.jsonl", "a made-up key for the tests")

    def run(screen, command, data=SSA, approved_by="XY"):
        lines = []
        script.run(Namespace(command=command, client="TEST01", approved_by=approved_by, person_checked=True), data, screen, ledger, lines.append)
        return "\n".join(lines)
    return run


@pytest.mark.parametrize("fills", [{}, {20005: {20006: "23,400"}}, {20005: {20006: "24,000"}}])
def test_ssa_goes_in_whole_and_only_once(go, fills):
    screen = ssa_screen(fills=fills)
    assert "Nothing was typed" in go(screen, "plan") and screen.typed == []
    assert "is finished" in go(screen, "type")
    entries = forms.load(SSA, "TEST01")[2]
    assert all(screens.matches(e, screen.values[f]) for f, e in entries.items())
    assert screen.accepted == (fills == {20005: {20006: "24,000"}})
    done = list(screen.typed)
    with pytest.raises(Stop, match="STOP above"):
        go(screen, "type")
    assert screen.typed == done


def test_a_screen_with_other_data_stops_before_typing(go):
    for field, value, reason in ((20004, "9", "Box 3 holds '9'"), (20015, "7", "field 20015 holds")):
        screen = ssa_screen()
        screen.values[field] = value
        with pytest.raises(Stop, match=reason):
            go(screen, "type")
        assert screen.typed == []


def test_the_same_form_typed_by_a_person_is_recognised(go):
    screen = ssa_screen()
    screen.values.update({f: e.text for f, e in forms.load(SSA, "TEST01")[2].items()})
    with pytest.raises(Stop, match="already holds this form"):
        go(screen, "type")


def test_the_spouse_gets_a_unit_of_their_own(go):
    screen = ssa_screen(fills={20005: {20006: "18,300"}})
    go(screen, "type")
    first = dict(screen.all[0])
    assert "To add: a new one" in go(screen, "plan", SPOUSE) and len(screen.all) == 1
    assert "is finished" in go(screen, "type", SPOUSE)
    assert screen.all[0] == first and len(screen.all) == 2
    entries = forms.load(SPOUSE, "TEST01")[2]
    assert all(screens.matches(e, screen.all[1][f]) for f, e in entries.items())


def test_a_second_form_of_the_same_person_is_left_to_a_person(go):
    screen = ssa_screen()
    go(screen, "type")
    with pytest.raises(Stop, match="unit 1 does not agree"):
        go(screen, "type", {**SSA, "boxes": {"3": 9000}})
    assert len(screen.all) == 1


def test_resume_finds_the_new_unit(go):
    screen = ssa_screen()
    go(screen, "type")
    screen.shows = lambda field, text: "1" if field == 20007 else text
    with pytest.raises(Stop, match="medicare: typed"):
        go(screen, "type", SPOUSE)
    screen.shows, screen.all[1][20007] = (lambda field, text: text), ""
    assert "is finished" in go(screen, "resume", SPOUSE) and len(screen.all) == 2


def test_a_wrong_field_stops_and_resume_goes_on(go):
    screen = ssa_screen(shows=lambda field, text: "1" if field == 20007 else text)
    with pytest.raises(Stop, match="medicare: typed '2220'"):
        go(screen, "type")
    with pytest.raises(Stop, match="STOP above"):
        go(screen, "type")
    screen.shows, screen.values[20007] = (lambda field, text: text), ""
    assert "is finished" in go(screen, "resume")
    assert screen.typed.count(20004) == 1


def test_a_field_that_cannot_be_reached_stops(go):
    with pytest.raises(Stop, match="cannot be reached: Box 6"):
        go(FakeScreen([20002, 20004, 20005, 20006, 20007, 20008]), "type")


@pytest.mark.parametrize("changes, reason", [
    ({"recipient": "J"}, "T or S"), ({"boxes": {"3": 1, "7": 1}}, "field for 7"), ({"corrected": True}, "corrected"),
    ({"claim": "x"}, "field for claim"), ({"boxes": {"3": -1}}, "negative"), ({"form": "1099-X"}, "not a form"),
])
def test_a_form_that_cannot_be_placed_is_refused_whole(changes, reason):
    with pytest.raises(Stop, match=reason):
        forms.load({**SSA, **changes}, "TEST01")


def test_box_5_is_checked():
    assert forms.load(SSA, "TEST01")[3] == []
    assert "box 5" in forms.load({**SSA, "boxes": {"3": 10, "5": 9}}, "TEST01")[3][0].message


def test_a_lost_click_to_the_top_is_repeated(go):
    """As seen on 2026-12-30: the keyboard stayed on the last field, so nothing beside the first one was reached."""
    screen, real, calls = ssa_screen(), FakeScreen.go_to_top, []

    def go_to_top():
        at_end = screen.at == screen.order[-1]
        if not at_end or calls and calls[-1] == "lost":
            calls.append("done")
            return real(screen)
        calls.append("lost")
    screen.go_to_top = go_to_top
    assert "is finished" in go(screen, "type") and "lost" in calls
