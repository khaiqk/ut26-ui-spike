"""Enter a whole W-2: which field gets what, in which order, and whether it arrived.

No UltraTax in here: the screen is an object with a few methods, so the rules are tested on a fake one.
A field is known by its id (atlas/screens/w2.md), never by its label or by counting Tabs. Nothing is
overwritten and nothing is corrected: on anything unexpected the entry stops for a person to look.
"""
import re
from dataclasses import dataclass
from decimal import Decimal

from spike import ein as ein_check
from spike.entries import Form, clean_amounts
from spike.interest import Stop, amount_text

BOXES = {"1": 20026, "2": 20027, "3": 20028, "4": 20029, "5": 20030, "6": 20032, "7": 20033, "8": 20034,
         "10": 20035, "11": 20043}
TICKS = {"statutory": 20045, "retirement": 20046, "sick_pay": 20047}
EMPLOYER = {"name": 20002, "address": 20022, "city": 20023, "state": 20024, "zip": 20025}
STATE_LINES = 4
STATE_FIRST, STATE_STEP = 20052, 8  # line 1 starts at 20052, line 2 at 20060 ...
STATE_PARTS = {"state": 0, "wages": 2, "tax": 3, "local_wages": 4, "local_tax": 5, "locality": 7}
STATE_ID = 20018                    # 20018 to 20021, one per line
STATE_ID_LENGTH = 16                # what the field holds; the rest of a longer one is lost while typing
TTOC = (20049, 20050)               # box 14b
TSJ, EIN, CONTROL = 20000, 20001, 20017
STATEMENTS = {20044: "Box 12", 20048: "Other"}  # field beside the S button -> tab of the statement
STATEMENT_COLUMNS = {"Code", "Description", "Amount"}
KNOWN = {"form", "year", "recipient", "ein", "employer", "control_number", "boxes", "box12", "box13", "box14",
         "states", "corrected", "note", "person", "qualified_tips", "qualified_overtime"}
# Codes of box 12 that UltraTax wants on the screen OtherAdj instead: all cash tips, qualified overtime.
ELSEWHERE = ("TP", "TT")
MAX_TABS = 110
# UltraTax works these out from boxes 1, 3, 5 and 7, and Tab then passes them by.
FROM_BOX_1 = (20028, 20029, 20030, 20032)
STATE_WAGES = (20054, 20062, 20070, 20078)
# The only fields where a figure of UltraTax's own may be typed over with the one on the form.
TYPE_OVER = FROM_BOX_1 + STATE_WAGES
# Fields that Tab passes by once UltraTax filled them, by a field that Tab does reach: where their middle lies
# from the middle of that one, in pixels at 125% scaling (atlas/screens/w2.md). The id is checked after the click.
BESIDE = {
    20027: {20028: (-355, 81), 20029: (53, 81), 20030: (-355, 162), 20032: (0, 162)},
    20023: {20024: (472, 0), 20025: (-104, 41)},
    20045: {20044: (525, -122)},  # one statement for each, since opening one may move the screen
    20047: {20048: (-423, 80)},
    # State wages, from the state tax of the same line.
    20055: {20054: (-261, 0)}, 20063: {20062: (-261, 0)}, 20071: {20070: (-261, 0)}, 20079: {20078: (-261, 0)},
}
# The same for what a unit carried over from last year already holds, measured on screenshots of one.
CARRIED_BESIDE = {
    20001: {20002: (174, 42)},
    20027: {20017: (-1221, 0), 20018: (-834, 0), 20019: (-1211, 81), 20020: (-834, 81), 20021: (-1211, 162),
            20022: (-1012, 242), 20023: (-1169, 283), 20024: (-697, 283), 20025: (-1273, 323)},
    20043: {20045: (-161, 121), 20046: (130, 121), 20047: (423, 121)},
    **{20055 + 8 * n: {20052 + 8 * n: (-586, 0)} for n in range(STATE_LINES)},
}
CARRIED = tuple(f for beside in CARRIED_BESIDE.values() for f in beside)
LAST_FIELD = STATE_FIRST + STATE_STEP * STATE_LINES - 1  # 20083, the end of the state lines
IDENTITY = (TSJ, EIN, EMPLOYER["name"])
TEXT = re.compile(r"[A-Za-z0-9 .,'&/#-]+")


@dataclass(frozen=True)
class Entry:
    field: int
    label: str
    kind: str   # text, amount, ein, digits or tick
    text: str


@dataclass(frozen=True)
class Focus:
    """The field that has the keyboard. `field` is 0 on anything that is not a numbered field."""
    field: int
    value: str
    read_only: bool = False


def load(data: dict, client: str) -> tuple:
    """(Form for the ledger, entries by field, statement rows by field). Refuses anything it cannot place."""
    unknown = set(data) - KNOWN
    if data.get("form") != "W-2" or unknown:
        raise Stop(f"not a W-2 this program knows: {', '.join(sorted(unknown)) or data.get('form')}")
    if data.get("corrected"):
        raise Stop("a corrected W-2 replaces an earlier one: a person has to enter it")
    entries, statements = [], {}

    def add(field, label, kind, text):
        text = str(text or "").strip()
        if text and not TEXT.fullmatch(text):
            raise Stop(f"{label}: a character that is not typed")
        if kind == "amount":
            cents = clean_amounts({label: text}).get(label.lower(), 0)
            if cents < 0:
                raise Stop(f"{label}: a negative amount")
            text = amount_text(cents) if cents >= 50 else ""
        if text:
            entries.append(Entry(field, label, kind, text))

    add(TSJ, "T, S", "text", data["recipient"])
    if data["recipient"] not in ("T", "S"):
        raise Stop("a W-2 belongs to T or S")
    if ein_check.normalize(data["ein"]) is None:
        raise Stop("the EIN is not complete")
    add(EIN, "EIN", "ein", ein_check.normalize(data["ein"]))
    for part, field in EMPLOYER.items():
        if not data["employer"].get(part):
            raise Stop(f"the employer's {part} is missing")
        add(field, f"Employer's {part}", "digits" if part == "zip" else "text", data["employer"][part])
    add(CONTROL, "Control number", "text", data.get("control_number"))
    for box, amount in data["boxes"].items():
        if box not in BOXES:
            raise Stop(f"box {box} has no field")
        add(BOXES[box], f"Box {box}", "amount", amount)
    for tick in data.get("box13", ()):
        if tick not in TICKS:
            raise Stop(f"box 13: {tick} is not known")
        add(TICKS[tick], f"Box 13 {tick}", "tick", "X")

    statements[20044] = [_line(r, code=True) for r in data.get("box12", ()) if r.get("code") not in ELSEWHERE]
    statements[20048] = [_line(r, code=False) for r in data.get("box14", ())]
    codes = [r["Code"] for r in statements[20044]]
    if len(set(codes)) != len(codes):
        raise Stop("box 12 has the same code twice")

    codes = [r["ttoc"] for r in schedule_1a(data) if r["kind"] == "tips"]
    if len(codes) > len(TTOC):
        raise Stop("box 14b takes two occupation codes")
    for field, code in zip(TTOC, codes):
        add(field, "Box 14b occupation code", "text", code)

    lines = data.get("states", ())
    if len(lines) > STATE_LINES:
        raise Stop("more than four state lines")
    for number, line in enumerate(lines):
        if set(line) - set(STATE_PARTS) - {"id"}:
            raise Stop(f"state line {number + 1}: an unknown entry")
        if len(str(line.get("id") or "").strip()) > STATE_ID_LENGTH:
            raise Stop(f"state line {number + 1}: UltraTax takes {STATE_ID_LENGTH} characters of the state ID, this one is longer")
        add(STATE_ID + number, f"State ID, line {number + 1}", "text", line.get("id"))
        for part, offset in STATE_PARTS.items():
            kind = "text" if part in ("state", "locality") else "amount"
            add(STATE_FIRST + STATE_STEP * number + offset, f"{part}, line {number + 1}", kind, line.get(part))

    amounts = {e.label: e.text for e in entries if e.kind == "amount"}
    amounts.update({f"12 {r['Code']}": r["Amount"] for r in statements[20044]})
    amounts.update({f"14 {n}": r["Amount"] for n, r in enumerate(statements[20048])})
    amounts.update({f"1-A {n}": amount for n, amount in enumerate(row["amount"] for row in schedule_1a(data))})
    form = Form(client=client, year=data["year"], form="W-2", ein=data["ein"], recipient=data["recipient"],
                amounts=amounts, account=data.get("control_number") or "", name=data["employer"]["name"])
    return form, {e.field: e for e in entries}, {f: rows for f, rows in statements.items() if rows}


def schedule_1a(data: dict) -> list:
    """What goes to the statements for qualified tips and overtime on the screen OtherAdj, one dict a row.

    Code TT of box 12 is the qualified overtime. Code TP is all cash tips reported, not the qualified part of
    them, so a person has to say that in `qualified_tips`, with the occupation code (TTOC) of box 14b."""
    codes = [r.get("code") for r in data.get("box12", ()) if r.get("code") in ELSEWHERE]
    if len(set(codes)) != len(codes):
        raise Stop("box 12 has the same code twice")
    on_form = {r["code"]: clean_amounts({"x": r.get("amount")}).get("x", 0) for r in data.get("box12", ())
               if r.get("code") in ELSEWHERE}
    rows, tips = [], 0
    for row in data.get("qualified_tips", ()):
        cents = clean_amounts({"x": row.get("amount")}).get("x", 0)
        if set(row) != {"ttoc", "amount"} or cents < 50 or not re.fullmatch(r"[1-8]\d\d", str(row["ttoc"])):
            raise Stop("qualified tips need an amount and an occupation code (TTOC) of three digits, 101 or above")
        tips += cents
        rows.append({"kind": "tips", "ttoc": str(row["ttoc"]), "amount": amount_text(cents)})
    if len({r["ttoc"] for r in rows}) != len(rows):
        raise Stop("the same occupation code twice")
    if "TP" in on_form and "qualified_tips" not in data:
        raise Stop("box 12 has code TP: a person has to say in qualified_tips how much of it qualifies, or []")
    if tips > on_form.get("TP", tips):
        raise Stop("more qualified tips than box 12 code TP shows")
    overtime = clean_amounts({"x": data.get("qualified_overtime")}).get("x", on_form.get("TT", 0))
    if overtime < 0 or on_form.get("TT", overtime) != overtime:
        raise Stop("qualified_overtime is not what box 12 code TT shows")
    if overtime >= 50:
        rows.append({"kind": "overtime", "amount": amount_text(overtime)})
    return rows


def _line(row: dict, code: bool) -> dict:
    """One statement row as column -> text."""
    first = "code" if code else "description"
    text = str(row.get(first) or "").strip()
    cents = clean_amounts({"x": row.get("amount")}).get("x", 0)
    if set(row) != {first, "amount"} or cents < 50 or not TEXT.fullmatch(text):
        raise Stop(f"box {'12' if code else '14'} needs a {first} and an amount on every line")
    if code and not re.fullmatch(r"[A-Z]{1,2}", text):
        raise Stop(f"box 12: {text} is not a code")
    return {"Code" if code else "Description": text, "Amount": amount_text(cents)}


def check_sums(data: dict) -> list:
    """Differences inside the paper form that point to a misread number. Questions, not errors."""
    cents = clean_amounts(data["boxes"])
    found = []
    for tax, base, rate, name in (("4", ("3", "7"), 62, "6.2% of boxes 3 and 7"), ("6", ("5",), 14.5, "1.45% of box 5")):
        expected = sum(cents.get(b, 0) for b in base) * rate / 1000
        # More than 1.45% is right above $200,000, where Additional Medicare Tax is withheld too.
        high = tax == "6" and cents.get("5", 0) > 200_000_00 and cents.get("6", 0) > expected
        if abs(cents.get(tax, 0) - expected) > 100 and not high:
            found.append(ein_check.Finding(ein_check.REVIEW, "sum", f"box {tax} is not {name}"))
    return found


def matches(entry: Entry, shown: str) -> bool:
    """Whether what a field shows is what was meant."""
    shown = (shown or "").strip()
    if entry.kind == "amount":
        try:
            return clean_amounts({"x": shown}) == clean_amounts({"x": entry.text})
        except ValueError:
            return False
    if entry.kind == "ein":
        return not ein_check.check_entered(entry.text, shown)
    if entry.kind == "digits":
        return re.sub(r"\D", "", shown) == re.sub(r"\D", "", entry.text)
    return " ".join(shown.split()).casefold() == entry.text.casefold()


def agrees(entry: Entry, shown: str, carried: bool) -> bool:
    """matches(), but last year's spelling of the employer's name may stay when it is the same company."""
    if carried and entry.field == EMPLOYER["name"]:
        return ein_check.company_key(entry.text) == ein_check.company_key(shown)
    return matches(entry, shown)


def unit_to_fill(form: Form, units) -> int:
    """The place of the one unit carried over from last year that this W-2 belongs in: same EIN, same person,
    boxes 1 and 2 read and blank. Raises Stop when there is none, or more than one."""
    wanted = ein_check.normalize(form.ein)
    found = [i for i, u in enumerate(units or ())
             if ein_check.normalize(u.get("ein")) == wanted and u.get("recipient", form.recipient) == form.recipient
             and "amounts" in u and not clean_amounts(u["amounts"])]
    if len(found) != 1:
        raise Stop(f"{len(found)} units without amounts have this EIN and person, expected one")
    return found[0]


def unit_places(items: list) -> tuple:
    """(number of units, place of the open one) in the menu of W-2 units, given (id, state) of its items. The
    items have no text: units lie above the one separator and Add Unit below it. Raises Stop on any other menu."""
    lines = [i for i, (_, state) in enumerate(items) if state & 0x800]
    count = lines[0] if lines else 0
    if len(lines) != 1 or count != len(items) - 2 or [i for i, _ in items[:count]] != list(range(40000, 40000 + count)):
        raise Stop("the menu of W-2 units looks different than it did when it was read")
    ticked = [i for i, (_, state) in enumerate(items[:count]) if state & 0x8]
    if len(ticked) != 1:
        raise Stop("the menu does not show which W-2 is open")
    return count, ticked[0]


def as_unit(recipient: str, ein: str, name: str, seen: dict) -> dict:
    """One W-2 as entries.check_units wants it. `seen`: the values of the fields that Tab came to."""
    unit = {"ein": ein, "name": name}
    if recipient.strip():
        unit["recipient"] = recipient.strip()
    if BOXES["1"] in seen:  # passed by otherwise, so filled, but with what is not known: no "amounts" then
        unit["amounts"] = {f"Box {box}": seen[BOXES[box]] for box in ("1", "2") if BOXES[box] in seen}
    return unit


# What a person has to look at before another unit is added, besides the usual approval.
ABOUT_UNITS = ("maybe-in-ultratax", "empty-unit", "unit-not-comparable", "similar-name", "not-read")


def _to_ein(screen) -> Focus:
    """From T, S back to the EIN. Tab goes on from T, S to the fields below the employer's name. On a unit
    carried over from last year Shift+Tab passes by the EIN too; a click reaches it."""
    last = None
    for _ in range(4):
        focus = screen.back()
        if focus.field == EIN:
            return focus
        if focus.field == last:
            break
        last = focus.field
    focus = screen.click_ein()
    if focus.field != EIN:
        raise Stop("the EIN cannot be reached from T, S")
    return focus


def _type(screen, entry, focus, report) -> None:
    if focus.read_only:
        raise Stop(f"{entry.label} is read-only")
    if matches(entry, focus.value):
        report(f"  {entry.label}: already there")
    elif focus.value.strip():
        raise Stop(f"{entry.label} already holds something else: not overwritten")
    else:
        shown = screen.type_text(entry.field, entry.text)
        if not matches(entry, shown):
            raise Stop(f"{entry.label}: typed {entry.text!r}, the field shows {shown!r}")
        report(f"  {entry.label}: typed")


def partly(shown: str, text: str) -> bool:
    """Whether a field shows only the beginning of what was typed."""
    shown, text = shown.strip().casefold(), text.strip().casefold()
    return len(shown) < len(text) and text.startswith(shown)


def overrule_allowed(message: str, entries: dict, fields=TYPE_OVER) -> bool:
    """Whether UltraTax's Overrule notice is about a calculated box 3 to 6 or 16 that got the amount on the form."""
    told = re.match(r"You have overruled a Calculated field from '([^']+)' to '([^']+)'", message)
    return bool(told) and any(matches(entries[f], told[2]) for f in fields if f in entries)


def read_carried(screen, entries: dict, begun=False) -> set:
    """Read a unit carried over from last year from top to bottom and compare it with the form. Types nothing.

    Returns the fields that already hold what the form says. Raises Stop with every difference at once: anything
    filled that the form does not have, or has otherwise. With `begun` the unit was gone on with before, so
    figures that UltraTax worked out may differ and are left to enter()."""
    screen.go_to_top()
    focus = screen.focus()
    if focus.field == EIN:
        focus = screen.go_to_tsj()
    if focus.field != TSJ:
        raise Stop("the field T, S cannot be reached")
    values = {TSJ: focus.value}
    focus = _to_ein(screen)
    for _ in range(MAX_TABS):
        values[focus.field] = focus.value
        if focus.field >= LAST_FIELD:
            break
        last, focus = focus.field, screen.forward()
        if focus.field and focus.field == last:
            break
    amounts = [STATE_FIRST + STATE_STEP * n + part for n in range(STATE_LINES) for part in STATE_PARTS.values()]
    unread = {f: f for f in (*CARRIED, *entries, *BOXES.values(), *amounts) if f not in values}
    for table in (CARRIED_BESIDE, BESIDE):
        _passed_by(screen, unread, lambda field, focus: values.update({field: focus.value}), table)

    settled, wrong = set(), [f"field {f} is filled, but could not be read" for f in unread]
    for field, value in sorted(values.items()):
        entry = entries.get(field)
        if not value.strip() or not field or field in STATEMENTS:
            continue
        if entry and agrees(entry, value, True):
            settled.add(field)
        elif not (begun and field in TYPE_OVER):
            wrong.append(f"{entry.label if entry else f'field {field}'} holds {value.strip()!r}, "
                         f"the form says {entry.text if entry else 'nothing'!r}")
    if EIN not in settled:
        wrong.insert(0, "this is not the unit of that EIN")
    if wrong:
        raise Stop("last year's unit does not agree with the form: " + "; ".join(wrong))
    return settled


def merge_lines(field: int, rows: list, lines: list) -> list:
    """`lines` in the places where a statement carried over from last year wants them: a row with the same code
    (box 14: description) gets the amount, other rows stay as they are, and new lines follow. Raises Stop when a
    row holds an amount that is not on the form, or when its line is linked to another form."""
    left, merged = list(lines), []
    for row in rows:
        if not _filled(row):
            continue
        key = "Code" if field == 20044 else "Description"
        line = next((x for x in left if _cell_matches(key, x[key], row)), None)
        if line is None:
            if row["Amount"].value:
                raise Stop(f"{STATEMENTS[field]} holds an amount that is not on the form")
            line = {c: row[c].value for c in ("Code", "Description", "Amount")}
        else:
            left.remove(line)
            if field == 20048 and any(c.startswith("Form") and cell.value for c, cell in row.items()):
                raise Stop("Other: this line is linked to another form, which a person has to look at")
        merged.append(line)
    return merged + left


def _passed_by_statements(screen, statements: dict, report, carried=False) -> None:
    """Compare the statements whose field Tab passed by because they hold lines. Nothing is typed into them."""
    def compare(lines, focus):
        rows = screen.rows()
        check_statement(focus.field, merge_lines(focus.field, rows, lines) if carried else lines, rows)
        screen.close_statement(focus.field)  # stops unless the keyboard comes back to this very field
        report(f"  {STATEMENTS[focus.field]}: read, as on the form")

    _passed_by(screen, statements, compare)


def _to_anchor(screen, anchor: int) -> None:
    """Walk with Tab from the top to a field that the others are measured from."""
    for _ in range(2):  # a Tab that is answered too late looks like the end of the W-2: then once more
        screen.go_to_top()
        focus = _to_ein(screen) if screen.focus().field == TSJ else screen.focus()
        for _ in range(MAX_TABS):
            if focus.field == anchor:
                return
            last, focus = focus.field, screen.forward()
            if focus.field and focus.field == last:
                break
        if focus.field == anchor:
            return
    raise Stop(f"field {anchor} cannot be reached")


def _passed_by(screen, pending: dict, handle, table=None) -> None:
    """Visit the fields that Tab passed by, with a click, and call handle(entry, focus) on each."""
    for anchor, beside in (table or BESIDE).items():
        moved = 0
        while fields := [f for f in beside if f in pending]:
            _to_anchor(screen, anchor)
            points = screen.places({f: beside[f] for f in fields})
            for field in fields:
                focus = (screen.click_statement if field in STATEMENTS else screen.click_field)(points[field], field)
                if focus.field != field:
                    moved += 1  # UltraTax may scroll after a field is typed over: measure again, twice at most
                    if field in STATEMENTS or moved > 2:
                        raise Stop(f"a click for field {field} reached {focus.field}")
                    break
                handle(pending.pop(field), focus)


def _worked_out(field: int, shown: str, entries: dict) -> bool:
    """Is `shown` the figure that UltraTax works out itself? State wages and box 3 follow box 1, box 5
    follows box 3 or 1, box 4 is 6.2% of box 3 and box 6 is 1.45% of box 5. After a stop Tab no longer passes
    all of them by, so a figure of UltraTax's own can be met on the way (2026-12-31)."""
    box = dict.fromkeys(STATE_WAGES, (1, "1"))
    box |= zip(FROM_BOX_1, ((1, "1"), (Decimal("0.062"), "1 3"), (1, "1 3"), (Decimal("0.0145"), "1 3 5")))
    if field not in box or not re.fullmatch(r"[\d,]+", shown.strip()):
        return False
    rate, sources = box[field]
    amounts = [Decimal(entries[BOXES[b]].text) for b in sources.split() if BOXES[b] in entries]
    return any(abs(Decimal(shown.replace(",", "")) - rate * amount) <= 1 for amount in amounts)


def enter(screen, entries: dict, statements: dict, report=print, settled=None) -> None:
    """Go through a new, blank W-2 with Tab and type every entry. Statements are filled on the way.

    For a unit carried over from last year `settled` is what read_carried returned; those fields are left alone."""
    carried = settled is not None
    pending, open_statements = {f: e for f, e in entries.items() if f not in (settled or ())}, dict(statements)
    focus = screen.focus()
    if focus.field == EIN and TSJ in pending:
        focus = screen.go_to_tsj()
        if focus.field != TSJ:
            raise Stop("the field T, S cannot be reached")
    if focus.field not in (TSJ, EIN):
        raise Stop("the screen does not start on T, S or the EIN")
    if focus.field == TSJ:
        if TSJ in pending:
            _type(screen, pending.pop(TSJ), focus, report)
        focus = _to_ein(screen)

    seen = []
    by_click = {f for beside in BESIDE.values() for f in beside}
    for walk in range(2):  # UltraTax can answer a Tab so late that the W-2 seems to end there: then once more
        if walk:
            screen.go_to_top()
            focus = screen.focus() if screen.focus().field == EIN else _to_ein(screen)
        for _ in range(MAX_TABS):
            field = focus.field
            seen.append(field)
            if field >= BOXES["1"] and any(f in pending for f in IDENTITY):
                raise Stop(f"Tab passed by the employer or T, S; order: {seen}")
            if field in TYPE_OVER and field in pending and focus.value.strip() \
                    and not matches(pending[field], focus.value) \
                    and (carried or _worked_out(field, focus.value, entries)):
                pass  # UltraTax's own figure: carried, since read_carried found it blank; settled below
            elif field in pending:
                _type(screen, pending.pop(field), focus, report)
            elif field in (EIN, *BOXES.values()) and field not in entries and focus.value.strip():
                raise Stop("this W-2 is not blank")
            if field in open_statements:
                fill_statement(screen, field, open_statements.pop(field), report, carried)
            if not pending and not open_statements:
                return
            focus = screen.forward()
            if focus.field and focus.field == field:
                break
        if not (set(pending) | set(open_statements)) - by_click:
            break

    def settle(entry, focus):
        if entry.field in TYPE_OVER and not focus.read_only and focus.value.strip() and not matches(entry, focus.value):
            shown = screen.type_text(entry.field, entry.text, over=focus.value)
            if not matches(entry, shown):
                raise Stop(f"{entry.label}: typed {entry.text!r}, the field shows {shown!r}")
            screen.accept_overrule({entry.field: entry}, leave=True)
            report(f"  {entry.label}: typed over the {focus.value} that UltraTax had worked out")
        else:
            _type(screen, entry, focus, report)

    _passed_by(screen, pending, settle)
    _passed_by(screen, open_statements, lambda lines, focus: _fill_open(screen, focus.field, lines, report, carried))
    if not pending and not open_statements:
        return
    missing = [e.label for e in pending.values()] + [STATEMENTS[f] for f in open_statements]
    raise Stop(f"Tab did not reach: {', '.join(missing)}; order: {seen}")


def fill_statement(screen, field: int, lines: list, report=print, carried=False) -> None:
    """Open the statement of `field`, type `lines` into it, read them back and press Done."""
    screen.open_statement(field)
    _fill_open(screen, field, lines, report, carried)


def _fill_open(screen, field: int, lines: list, report, carried=False) -> None:
    """The same for a statement that is open. Lines typed before a stop are kept, and gone on with."""
    before = [r for r in screen.rows() if _filled(r)]
    if carried:
        lines = merge_lines(field, before, lines)
    if len(before) > len(lines):
        raise Stop(f"{STATEMENTS[field]} already has {len(before)} line(s)")
    for number, row in enumerate(before):
        for column in STATEMENT_COLUMNS:
            if row[column].value and column in lines[number] and not _cell_matches(column, lines[number][column], row):
                raise Stop(f"{STATEMENTS[field]}, line {number + 1}: {column} already holds something else")
    for number, line in enumerate(lines):
        typed = False
        for column, text in line.items():
            rows = screen.rows()
            if len(rows) > number:
                cell = rows[number][column]
                if (cell.value or not text) and _cell_matches(column, text, rows[number]):
                    continue
            elif len(rows) == number and column == next(iter(line)):
                cell = screen.add_line()[column]
            else:
                raise Stop(f"{STATEMENTS[field]}: line {number + 1} did not come up")
            if cell.value or cell.read_only:
                raise Stop(f"{STATEMENTS[field]}, line {number + 1}: {column} cannot be filled")
            screen.type_into(cell, text)
            typed = True
        check_statement(field, lines[:max(number + 1, len(before))], screen.rows(), number + 1)
        report(f"  {STATEMENTS[field]}, line {number + 1}: "
               f"{'typed and read back' if typed else 'already there' if line['Amount'] else 'from last year, not on the form, left without amount'}")
    screen.close_statement(field)


def _cell_matches(column: str, text: str, row: dict) -> bool:
    return matches(Entry(0, column, "amount" if column == "Amount" else "text", text), row[column].value)


def _filled(row: dict) -> bool:
    return any(row[c].value for c in STATEMENT_COLUMNS)


def check_statement(field: int, lines: list, rows: list, upto: int = 99) -> None:
    """Raises Stop unless there are as many filled rows as `lines` and the first `upto` of them are equal."""
    rows = [r for r in rows if _filled(r)]
    if len(rows) != len(lines):
        raise Stop(f"{STATEMENTS[field]} shows {len(rows)} line(s), expected {len(lines)}")
    for number, (line, row) in enumerate(zip(lines[:upto], rows), 1):
        for column, text in line.items():
            if not _cell_matches(column, text, row):
                raise Stop(f"{STATEMENTS[field]}, line {number}, {column}: expected {text!r}, "
                           f"shows {row[column].value!r}")


def verify(screen, entries: dict, statements: dict, report=print, carried=False) -> list:
    """Read the W-2 again from the top, statements included. Raises Stop on a difference; returns the
    ids of fields that hold something although nothing was typed there."""
    pending, open_statements, extra = dict(entries), dict(statements), []
    focus = screen.focus()
    if focus.field == EIN and TSJ in pending:
        focus = screen.go_to_tsj()
        if focus.field != TSJ:
            raise Stop("the field T, S cannot be reached")
    if focus.field == TSJ:
        if TSJ in pending and not matches(pending[TSJ], focus.value):
            raise Stop(f"T, S: expected {pending[TSJ].text!r}, the field shows {focus.value!r}")
        pending.pop(TSJ, None)
        focus = _to_ein(screen)
    def compare(entry, focus):
        if not agrees(entry, focus.value, carried):
            raise Stop(f"{entry.label}: expected {entry.text!r}, the field shows {focus.value!r}")

    by_click = {f for table in (BESIDE, CARRIED_BESIDE if carried else {}) for beside in table.values() for f in beside}
    for walk in range(2):  # UltraTax can answer a Tab so late that the W-2 seems to end there: then once more
        if walk:
            screen.go_to_top()
            focus = screen.focus() if screen.focus().field == EIN else _to_ein(screen)
        for _ in range(MAX_TABS):
            field = focus.field
            if field in pending:
                entry = pending.pop(field)
                if not agrees(entry, focus.value, carried):
                    raise Stop(f"{entry.label}: expected {entry.text!r}, the field shows {focus.value!r}")
            elif field and field not in STATEMENTS and focus.value.strip() and field not in entries:
                extra.append(field)
            if field in open_statements:
                screen.open_statement(field)
                rows, lines = screen.rows(), open_statements.pop(field)
                check_statement(field, merge_lines(field, rows, lines) if carried else lines, rows)
                screen.close_statement(field)
            last, focus = field, screen.forward()
            if focus.field and focus.field == last:
                break
        if not walk and (set(pending) | set(open_statements)) - by_click:
            continue
        if carried:
            _passed_by(screen, pending, compare, CARRIED_BESIDE)
        _passed_by(screen, pending, compare)
        _passed_by_statements(screen, open_statements, report, carried)
        break
    if pending or open_statements:
        raise Stop("not read back: " + ", ".join([e.label for e in pending.values()]
                                                 + [STATEMENTS[f] for f in open_statements]))
    report(f"  {len(entries)} fields and {sum(map(len, statements.values()))} statement lines read back")
    return sorted(set(extra))
