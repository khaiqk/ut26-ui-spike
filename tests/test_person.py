"""person.py and check_person. Made-up people only."""
from argparse import Namespace

import pytest

import enter_w2
from spike.ein import STOP
from spike.interest import Stop
from spike.person import Person, Return, approve, compare, last_four, same_name, told

PAT, SAM = Person("PAT Q", "EXAMPLE", "0001"), Person("Sam", "Example-Test", "0002")
JOINT, SINGLE = Return("2", PAT, SAM), Return("1", PAT)


def codes(recipient, document, shown=JOINT):
    findings = compare(recipient, document, shown)
    assert all(f.level == STOP for f in findings)
    assert not any(x in f.message for f in findings for x in ("0001", "0002", "0009", "EXAMPLE", "PAT"))
    return [f.code for f in findings]


@pytest.mark.parametrize("name", ["Pat Example", "EXAMPLE, PAT Q.", "Pat Quinn Example Jr"])
def test_the_name_may_be_written_in_another_order(name):
    assert codes("T", (name, "0001")) == []


def test_right_person():
    assert codes("S", ("SAM EXAMPLE TEST", "0002")) == []
    assert codes("J", ("SAM EXAMPLE TEST", "0002")) == codes("J", ("PAT EXAMPLE", "0001")) == []
    assert codes("T", ("PAT EXAMPLE", "0001"), SINGLE) == []


def test_wrong_person():
    assert codes("T", ("PAT EXAMPLE", "0009")) == ["person-ssn"]
    assert "other spouse" in compare("T", ("SAM EXAMPLE TEST", "0002"), JOINT)[0].message
    assert codes("T", ("LEE EXAMPLE", "0001")) == ["person-name"]
    assert codes("J", ("PAT EXAMPLE", "0002")) == ["person-name"]  # one's name with the other's number


@pytest.mark.parametrize("status", ["1", "3", "4", "5", ""])
def test_a_form_of_the_spouse_needs_a_joint_return(status):
    for recipient in "SJ":
        assert codes(recipient, ("SAM EXAMPLE TEST", "0002"), Return(status, PAT, SAM)) == ["filing-status"]


def test_what_cannot_be_compared_stops():
    assert codes("T", None) == ["person-unknown"]
    assert codes("T", ("PAT EXAMPLE", "")) == ["person-unknown"]
    assert codes("T", ("", "0001")) == ["person-unknown"]
    assert codes("T", ("PAT EXAMPLE", "0001"), Return("1", Person("PAT", "EXAMPLE", ""))) == ["person-unknown"]
    assert codes("T", ("PAT EXAMPLE", "0001"), Return("", PAT)) == ["filing-status"]


def test_a_blank_name_in_ultratax_fits_nobody():
    assert not same_name("PAT EXAMPLE", Person("", "EXAMPLE")) and not same_name("PAT EXAMPLE", Person("PAT", ""))


def test_only_four_digits_are_kept():
    assert last_four("000-00-1234") == "1234"
    assert last_four("") == last_four("1234") == ""
    assert "0001" not in repr(JOINT) and "EXAMPLE" not in repr(JOINT)
    with pytest.raises(Stop, match="four digits"):
        told({"person": {"name": "PAT", "ssn_last4": "000-00-0001"}})
    with pytest.raises(Stop, match="only name"):
        told({"person": {"ssn": "0001"}})
    assert told({}) is told({"person": {}}) is None


def check(document, shown, checked):
    lines = []
    data = {"recipient": "T"} | ({"person": dict(zip(("name", "ssn_last4"), document))} if document else {})
    enter_w2.check_person(Namespace(person_checked=checked), data, Namespace(read_person=lambda: shown), lines.append)
    return "\n".join(lines)


def test_a_person_can_vouch_for_a_name_but_not_for_another_ssn():
    assert "fit this client" in check(("PAT EXAMPLE", "0001"), JOINT, False)
    for document in (None, ("LEE EXAMPLE", "0001")):
        with pytest.raises(Stop):
            check(document, JOINT, False)
        assert "REVIEW" in check(document, JOINT, True)
    with pytest.raises(Stop):
        check(("PAT EXAMPLE", "0009"), JOINT, True)
    assert [f.level for f in approve(compare("S", None, SINGLE))] == [STOP]


@pytest.mark.parametrize("script", ["enter_w2", "enter_1099", "enter_form", "enter_broker", "enter_k1"])
@pytest.mark.parametrize("command", ["plan", "type"])
def test_every_script_stops_before_it_opens_anything(script, command, tmp_path):
    import importlib
    import json
    from pathlib import Path

    from spike.entries import Ledger

    sample = {"enter_w2": "w2-fake", "enter_1099": "1099-int-fake-2", "enter_form": "ssa1099-fake",
              "enter_broker": "1099-consolidated-fake", "enter_k1": "k1-1065-fake"}[script]
    data = json.loads(Path(f"samples/{sample}.json").read_text(encoding="utf-8"))
    data["person"] = {"name": "PAT EXAMPLE", "ssn_last4": "0009"}
    file = tmp_path / "ledger.jsonl"
    # A screen that can do nothing but tell whose return it is: touching anything else raises AttributeError.
    screen = Namespace(read_person=lambda: SINGLE)
    args = Namespace(command=command, client="TEST01", approved_by="XY", person_checked=True, units_checked=True, carried=False)
    lines = []
    with pytest.raises(Stop):
        importlib.import_module(script).run(args, data, screen, Ledger(file, "a key for this test only"), lines.append)
    assert "SSN on the document is not that of this client" in "\n".join(lines)
    assert not file.exists()
