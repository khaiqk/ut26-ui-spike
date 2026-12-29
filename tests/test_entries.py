"""entries.py: made-up forms only."""
from dataclasses import replace

import pytest

from spike.entries import CONSOLIDATED, Form, Ledger, LedgerError, NotCleared, check_units, clean_amounts

KEY = "a made-up key for the tests"
W2 = Form("TEST01", 2026, "W-2", "56-1112223", "T", {"1": "50,000.00", "2": 4000}, account="A-1")


@pytest.fixture
def ledger(tmp_path):
    return Ledger(tmp_path / "ledger" / "entries.jsonl", KEY)


def codes(findings):
    return [(f.level, f.code) for f in findings]


def enter(ledger, form, **options):
    entry = ledger.begin(form, units=[], **options)
    ledger.finish(entry)
    return entry


def test_the_same_form_is_stopped_the_second_time(ledger):
    assert ledger.check(W2) == []
    enter(ledger, W2)
    same = Form("test01 ", 2026, "w-2", "561112223", "T", {"1": 50000, "2": "$4,000", "3": 0, "4": ""}, account="a1")
    assert codes(ledger.check(same)) == [("stop", "duplicate")]
    with pytest.raises(NotCleared) as error:
        ledger.begin(same, units=[])
    assert codes(error.value.findings) == [("stop", "duplicate")]
    # one of them without an account number is still the same form
    assert codes(ledger.check(replace(W2, account=""))) == [("stop", "duplicate")]


def test_similar_forms_are_a_question_and_others_pass(ledger):
    enter(ledger, W2)
    assert codes(ledger.check(replace(W2, account="B-2"))) == [("review", "same-amounts")]
    assert codes(ledger.check(replace(W2, recipient="S"))) == [("review", "same-amounts")]
    assert codes(ledger.check(replace(W2, amounts={"1": 1}))) == [("review", "same-payer")]
    assert codes(ledger.check(replace(W2, amounts={"1": 1}, corrected=True))) == [("review", "corrected")]
    for other in (replace(W2, client="TEST02"), replace(W2, year=2025), replace(W2, ein="56-1112224"),
                  replace(W2, form="1099-R"), replace(W2, recipient="S", amounts={"1": 1})):
        assert ledger.check(other) == []


def test_a_person_can_approve_a_second_form(ledger):
    enter(ledger, W2)
    second = replace(W2, amounts={"1": 1})
    with pytest.raises(NotCleared):
        ledger.begin(second, units=[])
    enter(ledger, second, approved_by="MT")
    assert codes(ledger.check(second)) == [("review", "same-payer"), ("stop", "duplicate")]


def test_an_unfinished_entry_blocks_until_it_is_settled(ledger):
    entry = ledger.begin(W2, units=[])
    with pytest.raises(NotCleared) as error:
        ledger.begin(W2, units=[], approved_by="MT")
    assert codes(error.value.findings) == [("stop", "unfinished")]
    ledger.abandon(entry)
    assert ledger.check(W2) == []
    with pytest.raises(LedgerError):
        ledger.finish(entry)


def test_consolidated_and_single_1099_of_one_payer_collide(ledger):
    enter(ledger, replace(W2, form=CONSOLIDATED))
    assert codes(ledger.check(replace(W2, form="1099-DIV", amounts={"1a": 5}))) == [("stop", "two-screens")]
    assert ledger.check(replace(W2, form="1099-R")) == []


def test_the_ledger_survives_a_restart_and_holds_no_client_data(ledger):
    enter(ledger, W2)
    assert codes(Ledger(ledger._path, KEY).check(W2)) == [("stop", "duplicate")]
    text = ledger._path.read_text(encoding="utf-8")
    assert not any(secret in text for secret in ("TEST01", "1112223", "50000", "5000000", "A-1"))


def test_a_ledger_that_cannot_be_trusted_stops_everything(ledger):
    enter(ledger, W2)
    with pytest.raises(LedgerError, match="another key"):
        Ledger(ledger._path, KEY + "!")
    with pytest.raises(LedgerError):
        Ledger(ledger._path, "short")
    with ledger._path.open("a", encoding="utf-8") as file:
        file.write('{"id": "cut o')
    with pytest.raises(LedgerError, match="damaged"):
        ledger.check(W2)


def test_units_already_in_ultratax(ledger):
    unit = {"ein": "56-1112223", "amounts": {"1": 50000}}
    assert check_units(W2, []) == []
    assert check_units(W2, [{"ein": "56-9999999"}]) == []
    assert codes(check_units(W2, [unit])) == [("stop", "in-ultratax")]
    assert codes(check_units(W2, [dict(unit, recipient="S")])) == [("review", "maybe-in-ultratax")]
    assert codes(check_units(W2, [dict(unit, amounts={"1": 7})])) == [("review", "maybe-in-ultratax")]
    assert codes(check_units(W2, [{"ein": "**-***2223"}])) == [("review", "maybe-in-ultratax")]
    assert codes(check_units(W2, [{"ein": ""}])) == [("review", "unit-not-comparable")]
    assert codes(check_units(W2, None)) == [("review", "not-read")]
    with pytest.raises(NotCleared):
        ledger.begin(W2, units=[unit])


def test_units_without_an_ein_are_compared_by_name():
    interest = replace(W2, form="1099-INT", amounts={"1": 10}, name="First Test Bank, Inc.")
    row = {"name": "FIRST TEST BANK", "recipient": "T", "amounts": {"1": 10}}
    assert codes(check_units(interest, [row])) == [("stop", "in-ultratax")]
    assert codes(check_units(interest, [dict(row, amounts={"1": 11})])) == [("review", "maybe-in-ultratax")]
    assert codes(check_units(interest, [dict(row, amounts={"1": ""})])) == [("review", "empty-unit")]
    assert codes(check_units(interest, [dict(row, name="First Test Bank NA")])) == [("review", "similar-name")]
    assert codes(check_units(interest, [dict(row, name="Frist Test Bank")])) == [("review", "similar-name")]
    assert check_units(interest, [dict(row, name="Harbor Savings")]) == []
    assert codes(check_units(replace(interest, name=""), [row])) == [("review", "unit-not-comparable")]


def test_amounts_and_incomplete_forms():
    assert clean_amounts({"1": "(1,234.50)", "2": " ", "3": None, "4": 0.1}) == {"1": -123450, "4": 10}
    with pytest.raises(ValueError):
        clean_amounts({"1": "12x"})
    for bad in ({"ein": "**-***2223"}, {"recipient": ""}, {"amounts": {"1": 0}}, {"client": " "}):
        with pytest.raises(ValueError):
            replace(W2, **bad)
