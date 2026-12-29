"""Check an EIN before and after it is typed.

What this can tell: the number is well formed, its prefix is one the IRS hands out, it matches the
source document, and it agrees with what earlier forms said about the same company. What it cannot
tell: that the IRS has this number on file under this name. Only IRS TIN Matching, or a person with
the paper, can. No finding contains a full number.
"""
import re
from dataclasses import dataclass
from difflib import SequenceMatcher

from spike import guard

STOP = "stop"      # do not type, or do not go on
REVIEW = "review"  # a person decides

# https://www.irs.gov/businesses/small-businesses-self-employed/how-eins-are-assigned-and-valid-ein-prefixes
# read on 2026-12-30. The IRS adds prefixes now and then, so an unknown one is a question, not an error.
PREFIXES = frozenset(
    "10 12 60 67 50 53 01 02 03 04 05 06 11 13 14 16 21 22 23 25 34 51 52 54 55 56 57 58 59 65 "
    "30 32 35 36 37 38 61 15 24 40 44 94 95 80 90 33 39 41 42 43 46 48 62 63 64 66 68 71 72 73 74 "
    "75 76 77 85 86 87 88 91 92 93 98 99 20 26 27 45 47 81 82 83 84 31".split())

_EIN = re.compile(r"\d{2}-?\d{7}")
_SSN = re.compile(r"\d{3}-\d{2}-\d{4}")
_COMPANY_ENDINGS = frozenset({"inc", "incorporated", "llc", "llp", "lp", "ltd", "co", "corp",
                              "corporation", "company", "pllc", "pc", "the"})


@dataclass(frozen=True)
class Finding:
    level: str
    code: str
    message: str


def normalize(text):
    """The nine digits of an EIN written as 12-3456789 or 123456789, else None. Never guesses."""
    text = (text or "").strip()
    return text.replace("-", "") if _EIN.fullmatch(text) else None


def company_key(name) -> str:
    """A company name without case, punctuation and legal form, for comparing two spellings."""
    words = re.sub(r"[^a-z0-9 ]", "", (name or "").lower().replace("&", " and ")).split()
    return " ".join(w for w in words if w not in _COMPANY_ENDINGS) or " ".join(words)


def similar_company(a, b) -> bool:
    """Whether two different names may still be one company: a shortened or slightly misspelled name."""
    a, b = company_key(a), company_key(b)
    if not a or not b:
        return False
    words = set(a.split()), set(b.split())
    return words[0] <= words[1] or words[1] <= words[0] or SequenceMatcher(None, a, b).ratio() >= 0.8


def check_source(text, name="", known=()) -> list:
    """Findings on the EIN of a source document, before anything is typed.

    `known` holds (ein, name) pairs a person has already confirmed, e.g. from last year's return.
    """
    raw = (text or "").strip()
    if not raw:
        return [Finding(STOP, "missing", "the form has no EIN")]
    if _SSN.fullmatch(raw):
        return [Finding(STOP, "ssn", "the number is written like an SSN, not like an EIN")]
    ein = normalize(raw)
    if ein is None:
        return [Finding(STOP, "format", "not nine digits: misread, cut or masked")]
    findings = []
    if len(set(ein)) == 1 or ein in ("123456789", "987654321"):
        findings.append(Finding(STOP, "placeholder", "a made-up number, not a real EIN"))
    elif ein[:2] not in PREFIXES:
        findings.append(Finding(REVIEW, "prefix", f"prefix {ein[:2]} is not on the IRS list: probably misread"))
    company = company_key(name)
    for other, other_name in known:
        other, other_company = normalize(other), company_key(other_name)
        if other is None or not company or not other_company:
            continue
        if other == ein and other_company != company:
            findings.append(Finding(REVIEW, "other-name", f"{_show(ein)} is known under another name"))
        if other != ein and other_company == company:
            findings.append(Finding(REVIEW, "other-ein",
                                    f"this name is known with {_show(other)}, not {_show(ein)}: "
                                    + _difference(other, ein)))
    return findings


def check_entered(source, entered) -> list:
    """Findings on the EIN read back from UltraTax after typing, against the source document."""
    expected, actual = normalize(source), normalize(entered)
    if expected is None:
        return [Finding(STOP, "source", "the source EIN is not usable")]
    if actual is None:
        return [Finding(STOP, "not-read", "no complete EIN could be read back from the field")]
    if actual != expected:
        return [Finding(STOP, "mismatch", f"the field holds {_show(actual)}, the form says {_show(expected)}: "
                        + _difference(expected, actual))]
    return []


def _show(ein: str) -> str:
    return guard.mask(f"{ein[:2]}-{ein[2:]}")


def _difference(a: str, b: str) -> str:
    places = [i for i in range(9) if a[i] != b[i]]
    if len(places) == 2 and places[1] == places[0] + 1 and a[places[0]] == b[places[1]] and a[places[1]] == b[places[0]]:
        return f"digits {places[0] + 1} and {places[1] + 1} are swapped"
    return f"{len(places)} digit(s) differ"
