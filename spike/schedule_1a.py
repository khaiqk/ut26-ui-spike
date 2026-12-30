"""Enter the qualified tips and overtime of a W-2: rows of two statements on the screen OtherAdj (Schedule 1-A).

No UltraTax in here, as in w2.py. A row is linked to its W-2 by the number of the unit. UltraTax then fills in the
person, the employer, the occupation code and, as qualified tips, all of box 7. Only those last two may be typed over,
and only in a row that this program has just linked itself.
"""
from dataclasses import dataclass

from spike import ein as ein_check
from spike import w2
from spike.entries import Form
from spike.interest import Stop
from spike.payers import matches

LINK = "W"  # what the column Form takes for a W-2


@dataclass(frozen=True)
class Sheet:
    kind: str
    button: str      # part of the name of the button that opens the statement
    employer: str    # column
    amount: str      # column
    code: str = ""   # column of the occupation code
    other: str = ""  # an amount that is not on a W-2

    @property
    def needed(self) -> frozenset:
        return frozenset({"Form", "Unit", "TS", self.employer, self.amount, self.code, self.other}) - {""}


SHEETS = {
    "tips": Sheet("tips", "Qualified tips (TTOC) from wages", "Employer", "Qualified Tips from W2", "TTOC",
                  "Form 4137 Column 1(c) Tips"),
    "overtime": Sheet("overtime", "Qualified overtime compensation", "Employer or Payer", "Qualified OT Compensation"),
}


def load(data: dict, client: str) -> tuple:
    """(Form for the ledger, [(Sheet, wanted: column -> text)])."""
    whole, _, _ = w2.load(data, client)
    rows = []
    for row in w2.schedule_1a(data):
        sheet = SHEETS[row["kind"]]
        rows.append((sheet, {"TS": whole.recipient, sheet.employer: whole.name, sheet.amount: row["amount"]}
                     | ({sheet.code: row["ttoc"]} if sheet.code else {})))
    if not rows:
        raise Stop("this W-2 has neither qualified tips nor qualified overtime")
    form = Form(client=client, year=whole.year, form="W-2 Schedule 1-A", ein=whole.ein, recipient=whole.recipient,
                amounts={" ".join((s.kind, t.get(s.code, ""))).strip(): t[s.amount] for s, t in rows},
                account=whole.account, name=whole.name)
    return form, rows


def _same(a: str, b: str) -> bool:
    return ein_check.company_key(a) == ein_check.company_key(b)


def unit_of(choices: dict, employer: str) -> str:
    """The number of the W-2 of this employer. `choices`: number -> employer, as the column Unit offers them."""
    found = [number for number, name in choices.items() if _same(name, employer)]
    if len(found) != 1:
        raise Stop(f"{len(found)} W-2s of this employer are in UltraTax, expected one: a person has to link the row")
    return found[0]


def holds(row: dict, sheet: Sheet, wanted: dict) -> bool:
    return row["Form"].value == LINK and bool(row["Unit"].value) and not (sheet.other and row[sheet.other].value) \
        and all(_same(t, row[c].value) if c == sheet.employer else matches(c, t, row[c].value) for c, t in wanted.items())


def is_blank(row: dict, sheet: Sheet) -> bool:
    return not any(row[c].value for c in sheet.needed)


def find_place(rows: list, sheet: Sheet, wanted: dict, begun: bool) -> int:
    """The row to type into: a blank one or len(rows) for a new one. With `begun`, the half-typed row if there is one,
    or -1 when the row is complete."""
    for number, row in enumerate(rows):
        if not _same(row[sheet.employer].value, wanted[sheet.employer]) or row["TS"].value not in ("", wanted["TS"]):
            continue
        if sheet.code and row[sheet.code].value not in ("", wanted[sheet.code]):
            continue  # the same W-2 with another occupation
        if not begun:
            raise Stop(f"row {number + 1} of the {sheet.kind} is already about this employer: a person has to look")
        return -1 if holds(row, sheet, wanted) else number
    if begun:
        half = [i for i, r in enumerate(rows) if r["Form"].value and not r[sheet.employer].value]
        if len(half) == 1:
            return half[0]
    blank = [i for i, r in enumerate(rows) if is_blank(r, sheet)]
    return blank[0] if blank else len(rows)


def _others(rows: list, sheet: Sheet, but: int) -> list:
    return [{c: r[c].value for c in sheet.needed} for i, r in enumerate(rows) if i != but and not is_blank(r, sheet)]


def enter(screen, sheet: Sheet, wanted: dict, report=print, begun=False) -> None:
    """Type one row into the open statement and check that no other row changed."""
    rows = screen.rows()
    place = find_place(rows, sheet, wanted, begun)
    if place < 0:
        report(f"  {sheet.kind}: already there")
        return
    before = _others(rows, sheet, place)
    if place == len(rows):
        screen.add_row()
    row = screen.rows()[place]
    if sheet.other and row[sheet.other].value:
        raise Stop(f"{sheet.other} is filled although a W-2 has no such amount")
    if row["Form"].value not in ("", LINK):
        raise Stop("the row is linked to another kind of form")
    if not row["Form"].value:
        screen.type_into(row["Form"], LINK)
    if not screen.rows()[place]["Unit"].value:
        number = unit_of(screen.unit_choices(place), wanted[sheet.employer])
        screen.type_into(screen.rows()[place]["Unit"], number)
        report(f"  {sheet.kind}: linked to W-2 unit {number}")
    row = screen.rows()[place]
    for column in ("TS", sheet.employer):
        shown = row[column].value
        if not (_same(shown, wanted[column]) if column == sheet.employer else shown == wanted[column]):
            raise Stop(f"{column}: the linked W-2 shows {row[column].value!r}, the form says {wanted[column]!r}")
    for column in filter(None, (sheet.code, sheet.amount)):
        cell = screen.rows()[place][column]
        if matches(column, wanted[column], cell.value):
            report(f"  {column}: filled in by UltraTax, as on the form")
            continue
        screen.type_into(cell, wanted[column], over=cell.value)
        report(f"  {column}: typed" + (f" over the {cell.value} that UltraTax took from the W-2" if cell.value else ""))
    rows = screen.rows()
    if not holds(rows[place], sheet, wanted):
        raise Stop(f"the row of the {sheet.kind} does not show what was typed")
    if _others(rows, sheet, place) != before:
        raise Stop("another row changed")


def find_entered(rows: list, sheet: Sheet, wanted: dict) -> int:
    found = [i for i, r in enumerate(rows) if holds(r, sheet, wanted)]
    if len(found) != 1:
        raise Stop(f"{len(found)} rows of the {sheet.kind} hold this W-2, expected one")
    return found[0]
