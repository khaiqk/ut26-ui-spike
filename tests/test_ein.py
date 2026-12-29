"""ein.py: made-up numbers only."""
import pytest

from spike import ein


def codes(findings):
    return [(f.level, f.code) for f in findings]


def test_a_good_ein_has_no_findings():
    assert ein.check_source("56-1112223", "Acme Inc") == []
    assert ein.check_source(" 561112223 ") == []


@pytest.mark.parametrize("text, code", [
    ("", "missing"), (None, "missing"), ("123-45-6789", "ssn"), ("56-111222", "format"),
    ("56-11122234", "format"), ("**-***2223", "format"), ("56-111222O", "format"),
    ("5-61112223", "format"), ("00-0000000", "placeholder"), ("12-3456789", "placeholder"),
])
def test_unusable_numbers_stop(text, code):
    assert codes(ein.check_source(text)) == [("stop", code)]


def test_unknown_prefix_is_a_question():
    assert codes(ein.check_source("07-1112223")) == [("review", "prefix")]
    assert len(ein.PREFIXES) == 83


def test_read_back_must_match_the_source():
    assert ein.check_entered("56-1112223", "561112223") == []
    assert codes(ein.check_entered("56-1112223", "")) == [("stop", "not-read")]
    assert codes(ein.check_entered("56-1112223", "**-***2223")) == [("stop", "not-read")]
    swapped = ein.check_entered("56-1112234", "56-1112243")
    assert codes(swapped) == [("stop", "mismatch")] and "8 and 9 are swapped" in swapped[0].message
    assert "1 digit(s) differ" in ein.check_entered("56-1112223", "56-1112224")[0].message


def test_name_and_number_are_compared_with_confirmed_ones():
    known = [("56-1112223", "ACME, Inc.")]
    assert ein.check_source("56-1112223", "Acme Incorporated", known) == []
    assert codes(ein.check_source("56-1112223", "Zenith LLC", known)) == [("review", "other-name")]
    assert codes(ein.check_source("56-1112232", "Acme", known)) == [("review", "other-ein")]
    assert ein.check_source("56-1112223", "", known) == []


def test_no_finding_shows_a_full_number():
    known = [("56-1112223", "Acme")]
    found = ein.check_source("56-1112232", "Acme", known) + ein.check_entered("56-1112223", "56-1112232")
    assert found and not any(n in f.message for f in found for n in ("1112223", "1112232"))
