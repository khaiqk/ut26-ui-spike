"""Does this form belong to the person on this tax return? Compared before anything is typed.

The document gives the recipient's name and the last four digits of the SSN; screen 1040 of UltraTax gives both for
taxpayer and spouse, and the filing status. No UltraTax in here. No message holds a name or a digit of an SSN.
"""
import re
from dataclasses import dataclass, field

from spike.ein import REVIEW, STOP, Finding
from spike.interest import Stop

JOINT = "2"  # 1 = Single, 2 = MFJ, 3 = MFS, 4 = HOH, 5 = QSS
# Field ids on General > 1040, and how far each lies from the middle of the filing status, in pixels at 125% scaling
# on 2026-12-30. The id is checked after every click.
STATUS = 20000
FIELDS = {"T": {"ssn": 20010, "first": 20011, "last": 20012}, "S": {"ssn": 20036, "first": 20037, "last": 20038}}
BESIDE = {20010: (-652, 484), 20011: (-684, 524), 20012: (-747, 565),
          20036: (-88, 484), 20037: (-120, 524), 20038: (-183, 565)}


@dataclass(frozen=True)
class Person:
    first: str = field(default="", repr=False)
    last: str = field(default="", repr=False)
    last4: str = field(default="", repr=False)


@dataclass(frozen=True)
class Return:
    status: str
    taxpayer: Person
    spouse: Person = Person()


def last_four(ssn: str) -> str:
    """The last four digits of an SSN as UltraTax shows it, or "" when it is blank or not whole."""
    digits = re.sub(r"\D", "", ssn or "")
    return digits[-4:] if len(digits) == 9 else ""


def told(data: dict):
    """(name, last four digits) of the recipient as the document has them, or None when the form does not say."""
    person = data.get("person")
    if person is None:
        return None
    if not isinstance(person, dict) or set(person) - {"name", "ssn_last4"}:
        raise Stop("person holds only name and ssn_last4")
    name, last4 = str(person.get("name") or "").strip(), str(person.get("ssn_last4") or "").strip()
    if last4 and not re.fullmatch(r"\d{4}", last4):
        raise Stop("ssn_last4 has to be exactly four digits: the whole number does not belong in this file")
    return (name, last4) if name or last4 else None


def _words(name: str) -> list:
    return re.sub(r"[^\w ]", "", name.replace("-", " ").casefold()).split()


def same_name(name: str, person: Person) -> bool:
    """Whether the name on a document has this person's last name and first given name, in any order."""
    words, first, last = set(_words(name)), _words(person.first), _words(person.last)
    return bool(first and last) and set(last) | {first[0]} <= words


def compare(recipient: str, document, shown: Return) -> list:
    """Findings on whose form this is. A wrong SSN or filing status is never open to approval; whatever could not be
    compared, and a name written differently, is: codes `person-unknown` and `person-name`."""
    if recipient in ("S", "J") and shown.status != JOINT:
        return [Finding(STOP, "filing-status", f"a form of {recipient}, but the filing status of this client is not married filing jointly")]
    if shown.status not in ("1", "2", "3", "4", "5"):
        return [Finding(STOP, "filing-status", "the filing status of this client is blank or unknown")]
    if document is None:
        return [Finding(STOP, "person-unknown", "the form data does not say whose name and SSN are on the document")]
    name, last4 = document
    people = {"T": shown.taxpayer, "S": shown.spouse}
    mine = [people[p] for p in ("TS" if recipient == "J" else recipient)]
    findings = []
    if last4:
        fits = [p for p in mine if p.last4 == last4]
        if not fits and all(p.last4 for p in mine):
            others = [p for p in people.values() if p not in mine and p.last4 == last4]
            return [Finding(STOP, "person-ssn", "the SSN on the document is that of the other spouse: is T or S wrong?" if others
                            else "the SSN on the document is not that of this client")]
        if not fits:
            findings.append(Finding(STOP, "person-unknown", "UltraTax shows no whole SSN to compare with"))
        else:
            mine = fits
    else:
        findings.append(Finding(STOP, "person-unknown", "the form data has no last four digits of the SSN"))
    if not name:
        findings.append(Finding(STOP, "person-unknown", "the form data has no name of the recipient"))
    elif not any(same_name(name, p) for p in mine):
        findings.append(Finding(STOP, "person-name", "the name on the document is not the one in UltraTax"))
    return findings


APPROVABLE = ("person-unknown", "person-name")


def approve(findings: list) -> list:
    """The findings after a person compared name and SSN on paper with this client."""
    return [Finding(REVIEW, f.code, f.message) if f.code in APPROVABLE else f for f in findings]
