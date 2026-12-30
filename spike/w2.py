"""Enter a whole W-2: which field gets what, in which order, and whether it arrived.

No UltraTax in here: the screen is an object with a few methods, so the rules are tested on a fake one.
A field is known by its id (atlas/screens/w2.md), never by its label or by counting Tabs. Nothing is
overwritten and nothing is corrected: on anything unexpected the entry stops for a person to look.
"""
import re
from dataclasses import dataclass

from spike import ein as ein_check
from spike.entries import Form, clean_amounts
from spike.interest import Stop

BOXES = {"1": 20026, "2": 20027, "3": 20028, "4": 20029, "5": 20030, "6": 20032, "7": 20033, "8": 20034,
         "10": 20035, "11": 20043}
TICKS = {"statutory": 20045, "retirement": 20046, "sick_pay": 20047}
EMPLOYER = {"name": 20002, "address": 20022, "city": 20023, "state": 20024, "zip": 20025}
STATE_LINES = 4
STATE_FIRST, STATE_STEP = 20052, 8  # line 1 starts at 20052, line 2 at 20060 ...
STATE_PARTS = {"state": 0, "wages": 2, "tax": 3, "local_wages": 4, "local_tax": 5, "locality": 7}
STATE_ID = 20018                    # 20018 to 20021, one per line
TSJ, EIN, CONTROL = 20000, 20001, 20017
STATEMENTS = {20044: "Box 12", 20048: "Other"}  # field beside the S button -> tab of the statement
STATEMENT_COLUMNS = {"Code", "Description", "Amount"}
KNOWN = {"form", "year", "recipient", "ein", "employer", "control_number", "boxes", "box12", "box13", "box14",
         "states", "corrected", "note"}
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
            text = amount_text(cents) if cents else ""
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

    statements[20044] = [_line(r, code=True) for r in data.get("box12", ())]
    statements[20048] = [_line(r, code=False) for r in data.get("box14", ())]
    codes = [r["Code"] for r in statements[20044]]
    if len(set(codes)) != len(codes):
        raise Stop("box 12 has the same code twice")

    lines = data.get("states", ())
    if len(lines) > STATE_LINES:
        raise Stop("more than four state lines")
    for number, line in enumerate(lines):
        if set(line) - set(STATE_PARTS) - {"id"}:
            raise Stop(f"state line {number + 1}: an unknown entry")
        add(STATE_ID + number, f"State ID, line {number + 1}", "text", line.get("id"))
        for part, offset in STATE_PARTS.items():
            kind = "text" if part in ("state", "locality") else "amount"
            add(STATE_FIRST + STATE_STEP * number + offset, f"{part}, line {number + 1}", kind, line.get(part))

    amounts = {e.label: e.text for e in entries if e.kind == "amount"}
    amounts.update({f"12 {r['Code']}": r["Amount"] for r in statements[20044]})
    amounts.update({f"14 {n}": r["Amount"] for n, r in enumerate(statements[20048])})
    form = Form(client=client, year=data["year"], form="W-2", ein=data["ein"], recipient=data["recipient"],
                amounts=amounts, account=data.get("control_number") or "", name=data["employer"]["name"])
    return form, {e.field: e for e in entries}, {f: rows for f, rows in statements.items() if rows}


def _line(row: dict, code: bool) -> dict:
    """One statement row as column -> text."""
    first = "code" if code else "description"
    text = str(row.get(first) or "").strip()
    cents = clean_amounts({"x": row.get("amount")}).get("x", 0)
    if set(row) != {first, "amount"} or cents <= 0 or not TEXT.fullmatch(text):
        raise Stop(f"box {'12' if code else '14'} needs a {first} and an amount on every line")
    if code and not re.fullmatch(r"[A-Z]{1,2}", text):
        raise Stop(f"box 12: {text} is not a code")
    return {"Code" if code else "Description": text, "Amount": amount_text(cents)}


def amount_text(cents: int) -> str:
    return str(cents // 100) if cents % 100 == 0 else f"{cents // 100}.{cents % 100:02d}"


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
    """From T, S back to the EIN. Tab goes on from T, S to the fields below the employer's name."""
    for _ in range(4):
        focus = screen.back()
        if focus.field == EIN:
            return focus
    raise Stop("the EIN cannot be reached from T, S")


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


def overrule_allowed(message: str, entries: dict) -> bool:
    """Whether UltraTax's Overrule notice is about a calculated box 3 to 6 or 16 that got the amount on the form."""
    told = re.match(r"You have overruled a Calculated field from '([^']+)' to '([^']+)'", message)
    return bool(told) and any(matches(entries[f], told[2]) for f in TYPE_OVER if f in entries)


def _passed_by_statements(screen, statements: dict, report) -> None:
    """Compare the statements whose field Tab passed by because they hold lines. Nothing is typed into them."""
    def compare(lines, focus):
        check_statement(focus.field, lines, screen.rows())
        screen.close_statement(focus.field)  # stops unless the keyboard comes back to this very field
        report(f"  {STATEMENTS[focus.field]}: read, as on the form")

    _passed_by(screen, statements, compare)


def _passed_by(screen, pending: dict, handle) -> None:
    """Visit the fields that Tab passed by, with a click, and call handle(entry, focus) on each."""
    for anchor, beside in BESIDE.items():
        fields = [f for f in beside if f in pending]
        if not fields:
            continue
        screen.go_to_top()
        focus = _to_ein(screen) if screen.focus().field == TSJ else screen.focus()
        for _ in range(MAX_TABS):
            if focus.field == anchor:
                break
            focus = screen.forward()
        else:
            raise Stop(f"field {anchor} cannot be reached")
        points = screen.places({f: beside[f] for f in fields})
        for field in fields:
            focus = (screen.click_statement if field in STATEMENTS else screen.click_field)(points[field], field)
            if focus.field != field:
                raise Stop(f"a click for field {field} reached {focus.field}")
            handle(pending.pop(field), focus)


def enter(screen, entries: dict, statements: dict, report=print) -> None:
    """Go through a new, blank W-2 with Tab and type every entry. Statements are filled on the way."""
    pending, open_statements = dict(entries), dict(statements)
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
    for _ in range(MAX_TABS):
        field = focus.field
        seen.append(field)
        if field >= BOXES["1"] and any(f in pending for f in IDENTITY):
            raise Stop(f"Tab passed by the employer or T, S; order: {seen}")
        if field in pending:
            _type(screen, pending.pop(field), focus, report)
        elif field in (EIN, *BOXES.values()) and field not in entries and focus.value.strip():
            raise Stop("this W-2 is not blank")
        if field in open_statements:
            fill_statement(screen, field, open_statements.pop(field), report)
        if not pending and not open_statements:
            return
        focus = screen.forward()
        if focus.field and focus.field == field:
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
    _passed_by(screen, open_statements, lambda lines, focus: _fill_open(screen, focus.field, lines, report))
    if not pending and not open_statements:
        return
    missing = [e.label for e in pending.values()] + [STATEMENTS[f] for f in open_statements]
    raise Stop(f"Tab did not reach: {', '.join(missing)}; order: {seen}")


def fill_statement(screen, field: int, lines: list, report=print) -> None:
    """Open the statement of `field`, type `lines` into it, read them back and press Done."""
    screen.open_statement(field)
    _fill_open(screen, field, lines, report)


def _fill_open(screen, field: int, lines: list, report) -> None:
    """The same for a statement that is open. Lines typed before a stop are kept, and gone on with."""
    before = [r for r in screen.rows() if _filled(r)]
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
                if cell.value and _cell_matches(column, text, rows[number]):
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
        report(f"  {STATEMENTS[field]}, line {number + 1}: {'typed and read back' if typed else 'already there'}")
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


def verify(screen, entries: dict, statements: dict, report=print) -> list:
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
    for _ in range(MAX_TABS):
        field = focus.field
        if field in pending:
            entry = pending.pop(field)
            if not matches(entry, focus.value):
                raise Stop(f"{entry.label}: expected {entry.text!r}, the field shows {focus.value!r}")
        elif field and field not in STATEMENTS and focus.value.strip() and field not in entries:
            extra.append(field)
        if field in open_statements:
            screen.open_statement(field)
            check_statement(field, open_statements.pop(field), screen.rows())
            screen.close_statement(field)
        last, focus = field, screen.forward()
        if focus.field and focus.field == last:
            break
    def compare(entry, focus):
        if not matches(entry, focus.value):
            raise Stop(f"{entry.label}: expected {entry.text!r}, the field shows {focus.value!r}")

    _passed_by(screen, pending, compare)
    _passed_by_statements(screen, open_statements, report)
    if pending or open_statements:
        raise Stop("not read back: " + ", ".join([e.label for e in pending.values()]
                                                 + [STATEMENTS[f] for f in open_statements]))
    report(f"  {len(entries)} fields and {sum(map(len, statements.values()))} statement lines read back")
    return extra
