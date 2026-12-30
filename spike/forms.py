"""Which box of a form goes into which field, for forms that are one screen of plain fields (spike/screens.py)."""
import re
from datetime import datetime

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

# 1099-R (atlas/screens/1099r.md). A person can have several, told apart by the EIN of the payer and the account.
_HEAD_R = {20000: (1005, -43), 20002: (261, 41), 20008: (1000, 0), 20009: (-157, 201), 20011: (-314, 282),
           20012: (-65, 282), 20013: (105, 282)}  # from the EIN; from box 1 when the EIN is filled and Tab begins there
R_1099 = Layout(name="1099R", folder="Retirement", tab="1099R", top="Retirement Dis", beside={
    20001: _HEAD_R, 20019: {20001: (-438, -201), **{f: (x - 438, y - 201) for f, (x, y) in _HEAD_R.items()}},
    20055: {20049: (1012, -122), 20053: (1012, -81)}, 20056: {20049: (746, -122), 20053: (746, -81)}})
R_EIN, R_ACCOUNT = 20001, 20055
R_BOXES = {"1": 20019, "2a": 20020, "3": 20034, "4": 20035, "5": 20036, "6": 20037, "7d": 20104, "8": 20040, "9b": 20043,
           "10": 20044}
R_PERCENT = {"8_percent": 20041, "9a": 20042}
R_TICKS = {"not_determined": 20023, "total_distribution": 20024, "ira_sep_simple": 20039, "fatca": 20046}
R_SECOND_CODE = {"D": 20091, "L": 20093}  # the second letter of box 7 is a mark of its own, for these two only
R_STATES = ({"state": 20047, "tax": 20048, "id": 20049}, {"state": 20051, "tax": 20052, "id": 20053})
R_LOCALS = ({"tax": 20058, "locality": 20060}, {"tax": 20062, "locality": 20064})
R_ADDRESS = {"address": 20009, "city": 20011, "address_state": 20012, "zip": 20013}
R_KNOWN = {"form", "year", "recipient", "ein", "payer", "account", "boxes", "ticks", "code", "roth_year", "payment_date",
           "states", "locals", "note", "corrected", "person", *R_ADDRESS}


def load(data: dict, client: str) -> tuple:
    """(Form, Layout, entries by field, findings). Refuses anything it cannot place."""
    if data.get("corrected"):
        raise Stop("a corrected form replaces an earlier one: a person has to enter it")
    if data.get("form") == "SSA-1099":
        return _ssa(data, client)
    if data.get("form") == "1099-R":
        return _r(data, client)
    raise Stop(f"not a form this program knows: {data.get('form')}")


def find_unit(layout: Layout, entries: dict, units: list):
    """The place of the unit this form goes into, None for a new one. A unit of the other person is left alone.
    Raises Stop when a unit of the same person, or of nobody, holds something else, or holds this very form."""
    if layout is R_1099:
        return _find_r(entries, units)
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


def _find_r(entries: dict, units: list):
    blank, carried = [], []
    amounts = {*R_BOXES.values(), *(line["tax"] for line in R_STATES + R_LOCALS)}
    for place, values in enumerate(units):
        if not any(values.values()):
            blank.append(place)
            continue
        ein = ein_check.normalize(values.get(R_EIN, ""))
        if ein is None:
            raise Stop(f"unit {place + 1} has no EIN: a person has to look")
        person, account = values.get(PERSON, ""), values.get(R_ACCOUNT, "")
        if ein != entries[R_EIN].text or person and person != entries[PERSON].text:
            continue
        ours = entries[R_ACCOUNT].text if R_ACCOUNT in entries else ""
        if account and ours and re.sub(r"\W", "", account).casefold() != re.sub(r"\W", "", ours).casefold():
            continue
        settled, wrong = compare(R_1099, entries, values)
        if settled == set(entries):
            raise Stop(f"UltraTax already holds this form, in unit {place + 1}")
        if any(values.get(f) for f in amounts):
            raise Stop(f"unit {place + 1} is of this payer and person, with amounts: a person has to look")
        if wrong:
            raise Stop(f"unit {place + 1} does not agree with the form: " + "; ".join(wrong))
        carried.append(place)
    if len(carried) > 1:
        raise Stop(f"{len(carried)} units could take this form: a person has to look")
    return (carried or blank or [None])[0]


def _lines(rows, fields: tuple, name: str) -> tuple:
    """(entries of the state or local lines, whether one of them has a distribution of its own)."""
    if len(rows) > len(fields):
        raise Stop(f"more than {len(fields)} {name} lines")
    entries, apart = {}, False
    for number, (row, places) in enumerate(zip(rows, fields), 1):
        if set(row) - set(places) - {"distribution"}:
            raise Stop(f"{name} line {number}: nothing is agreed for {', '.join(sorted(set(row) - set(places)))}")
        cents = clean_amounts({"tax": row.get("tax"), "distribution": row.get("distribution")})
        if any(c < 0 for c in cents.values()):
            raise Stop("a negative amount: a person has to look at this form")
        apart = apart or "distribution" in cents
        for key, field in places.items():
            label = f"{name.capitalize()} line {number}: {key}"
            if key != "tax":
                entries |= text(field, label, row.get(key))
            elif cents.get("tax", 0) >= 50:
                entries[field] = Entry(field, label, "amount", amount_text(cents["tax"]))
        if cents and not row.get("state" if "state" in places else "locality"):
            raise Stop(f"{name} line {number} does not say which {'state' if 'state' in places else 'locality'}")
    return entries, apart


def _r(data: dict, client: str) -> tuple:
    if data["recipient"] not in ("T", "S"):
        raise Stop("a 1099-R belongs to T or S")
    ein, ticks, code = ein_check.normalize(data["ein"]), set(data.get("ticks") or ()), str(data.get("code") or "").strip().upper()
    amounts = {b: v for b, v in data["boxes"].items() if b not in R_PERCENT}
    if ein is None or not str(data.get("payer") or "").strip():
        raise Stop("the EIN or the name of the payer is missing")
    if ticks - set(R_TICKS):
        raise Stop(f"no agreed field for {', '.join(sorted(ticks - set(R_TICKS)))}")
    if not re.fullmatch(r"[1-9A-Z]", code[:1]) or code[1:] not in ("", *R_SECOND_CODE):
        raise Stop(f"box 7: {code or 'nothing'} is not one code, or one with D or L: a person has to enter this form")
    entries = {**text(PERSON, "T, S", data["recipient"]), R_EIN: Entry(R_EIN, "EIN", "ein", ein),
               **text(20002, "Payer's name", data["payer"]),
               **boxes({**data, "boxes": amounts}, R_BOXES, R_KNOWN), **text(20038, "Box 7a", code[:1])}
    if code[1:]:
        entries |= text(R_SECOND_CODE[code[1:]], f"Code {code[1:]}", "X", "tick")
    cents = clean_amounts(amounts)
    if str(amounts.get("2a") if amounts.get("2a") is not None else "").strip() and "2a" not in cents:
        entries |= text(20020, "Box 2a", "0")  # nothing taxable is not the same as not saying it
    for box, field in R_PERCENT.items():
        percent = clean_amounts({"x": data["boxes"].get(box)}).get("x", 0)
        if not 0 <= percent <= 10000:
            raise Stop(f"box {box} is not a percentage")
        if percent:
            entries[field] = Entry(field, f"Box {box}", "amount", f"{percent / 100:.2f}".rstrip("0").rstrip("."))
    entries |= {R_TICKS[t]: Entry(R_TICKS[t], f"Mark {t}", "tick", "X") for t in ticks}
    if data.get("roth_year"):
        if not re.fullmatch(r"(19|20)\d\d", str(data["roth_year"])):
            raise Stop("box 11 is not a year")
        entries |= text(20045, "Box 11", data["roth_year"])
    if data.get("payment_date"):
        try:
            day = datetime.strptime(str(data["payment_date"]), "%m/%d/%Y")
        except ValueError:
            raise Stop("box 13 is not a date like 01/31/2026") from None
        entries |= text(20056, "Box 13", day.strftime("%m/%d/%y"))
    states, apart = _lines(data.get("states") or (), R_STATES, "state")
    towns, town_apart = _lines(data.get("locals") or (), R_LOCALS, "local")
    entries |= states | towns | text(R_ACCOUNT, "Account number", data.get("account"))
    if data.get("city") and not (data.get("address_state") and data.get("zip")):
        raise Stop("a city without its state and zip: UltraTax may fill both in from the city")
    for key, field in R_ADDRESS.items():
        entries |= text(field, f"Payer's {key}", data.get(key), "digits" if key == "zip" else "text")

    findings = ein_check.check_source(data["ein"], data["payer"])

    def ask(code, message):
        findings.append(ein_check.Finding(ein_check.REVIEW, code, message))

    if cents.get("2a", 0) > cents.get("1", 0):
        ask("sum", "box 2a is more than box 1")
    if "not_determined" in ticks or "2a" not in cents and 20020 not in entries:
        ask("taxable", "the payer did not determine the taxable amount, or left box 2a blank: a person has to say what is taxable")
    if "ira_sep_simple" in ticks:
        ask("ira", "an IRA: a person has to look whether there is a basis (Form 8606)")
    if cents.get("5"):
        ask("box-5", "UltraTax makes no adjustment for box 5")
    if apart:
        ask("state-distribution", "box 16 is NOT typed: its field was grey on a blank screen, and UltraTax's help names it for some states only")
    if town_apart:
        ask("local-distribution", "box 19 is NOT typed: its field was grey on a blank screen, and UltraTax's help names it for Maryland only")
    if states:
        ask("state", "the field State at the top is left blank: a person has to say to which state return this belongs")
    form = Form(client=client, year=data["year"], form="1099-R", ein=data["ein"], recipient=data["recipient"],
                amounts=data["boxes"], account=data.get("account") or "", name=data["payer"])
    return form, R_1099, entries, findings
