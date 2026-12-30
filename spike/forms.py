"""Which box of a form goes into which field, for forms that are one screen of plain fields (spike/screens.py)."""
from spike import ein as ein_check
from spike.entries import Form, clean_amounts
from spike.interest import Stop, amount_text
from spike.screens import Layout, compare
from spike.w2 import TEXT, Entry

# An SSA-1099 shows no EIN of its payer. The ledger wants nine digits, so these stand for the SSA.
SSA = "00-0000000"
PERSON = 20000  # T, S
SSA_1099 = Layout(name="SSA-1099", folder="Retirement", tab="SSA-1099", top="SSA1099",
                  # Tab passes box 5 by once UltraTax has worked it out.
                  beside={20002: {20000: (-4, -43)}, 20005: {20006: (646, 0)}, 20007: {20006: (813, -80)}},
                  type_over=(20006,))
SSA_BOXES = {"3": 20004, "4": 20005, "5": 20006, "medicare": 20007, "part_d": 20008, "6": 20010, "state_tax": 20020}


def load(data: dict, client: str) -> tuple:
    """(Form, Layout, entries by field, findings). Refuses anything it cannot place."""
    if data.get("corrected"):
        raise Stop("a corrected form replaces an earlier one: a person has to enter it")
    if data.get("form") == "SSA-1099":
        return _ssa(data, client)
    raise Stop(f"not a form this program knows: {data.get('form')}")


def find_unit(layout: Layout, entries: dict, units: list):
    """The place of the unit this form goes into, None for a new one. A unit of the other person is left alone.
    Raises Stop when a unit of the same person, or of nobody, holds something else, or holds this very form."""
    places = []
    for place, values in enumerate(units):
        person = values.get(PERSON, "")
        if person and person != entries[PERSON].text:
            continue
        settled, wrong = compare(layout, entries, values)
        if wrong:
            raise Stop(f"unit {place + 1} does not agree with the form: " + "; ".join(wrong))
        if settled == set(entries):
            raise Stop(f"UltraTax already holds this form, in unit {place + 1}")
        places.append(place)
    if len(places) > 1:
        raise Stop(f"{len(places)} units could take this form: a person has to look")
    return places[0] if places else None


def boxes(data: dict, fields: dict, known: set) -> dict:
    """The entries of the amounts in data["boxes"]."""
    unknown = set(data) - known - {"form", "year", "recipient", "boxes", "note", "corrected", "person"}
    amounts = clean_amounts(data["boxes"])
    if unknown or set(amounts) - set(fields):
        raise Stop(f"no agreed field for {', '.join(sorted(unknown | (set(amounts) - set(fields))))}, "
                   "so the form is not entered at all")
    if amounts and min(amounts.values()) < 0:
        raise Stop("a negative amount: a person has to look at this form")
    return {fields[box]: Entry(fields[box], f"Box {box}", "amount", amount_text(cents))
            for box, cents in amounts.items() if cents >= 50}


def text(field: int, label: str, value: str, kind="text") -> dict:
    value = str(value or "").strip()
    if value and not TEXT.fullmatch(value):
        raise Stop(f"{label}: a character that is not typed")
    return {field: Entry(field, label, kind, value)} if value else {}


def _ssa(data: dict, client: str) -> tuple:
    if data["recipient"] not in ("T", "S"):
        raise Stop("an SSA-1099 belongs to T or S")
    entries = {**text(PERSON, "T, S", data["recipient"]), **text(20002, "State", data.get("state")),
               **boxes(data, SSA_BOXES, {"state"})}
    cents, findings = clean_amounts(data["boxes"]), []
    if cents.get("5", 0) != cents.get("3", 0) - cents.get("4", 0):
        findings.append(ein_check.Finding(ein_check.REVIEW, "sum", "box 5 is not box 3 minus box 4"))
    form = Form(client=client, year=data["year"], form="SSA-1099", ein=SSA, recipient=data["recipient"],
                amounts=data["boxes"])
    return form, SSA_1099, entries, findings
