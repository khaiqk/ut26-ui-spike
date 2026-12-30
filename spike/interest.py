"""Fill a 1099-INT into the statement "Interest Income": what to type, where, and whether it arrived.

No UltraTax in here: the screen is an object with a few methods, so every rule is tested on a fake one.
First version on purpose: it only fills a row that already names the payer and has no amounts. It never
adds a row, never overwrites a value, never corrects a mistake and never presses Done. On anything
unexpected it stops where it is, for a person to look.
"""
from dataclasses import dataclass

from spike import ein as ein_check
from spike.entries import Form, clean_amounts

GRID_ID = "ultraGrid1"
# Box of the paper form -> column. Boxes that are not here need a decision first: 3 (US Ob takes an
# amount or a percentage), 6 and 7 (no column), 8 and 9 (how they add up), 10 to 17.
BOX_COLUMNS = {"1": "Interest Income", "2": "Early W/D Penalty", "4": "Fed W/H", "5": "Inv Exp"}
OTHER_AMOUNTS = ("Tax Exempt", "AMT Int Income (PAB)", "State W/H", "US Ob ($ or %)",
                 "In-State Muni ($ or %)", "In-State Source %")
NEEDED = {"TSJ", "Payer", *BOX_COLUMNS.values(), *OTHER_AMOUNTS}


class Stop(Exception):
    """Nothing more may be typed. The message says why."""


@dataclass(frozen=True)
class Cell:
    column: str
    automation_id: str
    value: str
    rect: tuple
    read_only: bool


@dataclass(frozen=True)
class Plan:
    row: int       # position in the grid, from 0
    entries: list  # (column, text to type), in typing order


def parse_grid(records: list, needed=frozenset(NEEDED), title="Interest Income", add_line=False,
               partial=False) -> list:
    """The rows of a statement, each a dict column -> Cell. `records` come from records.walk with
    values. Leaves out the "add new item" line and the totals; with `add_line` returns only that line.
    Raises Stop when the statement does not have the `needed` columns. With `partial` a row may lack cells: UltraTax
    shows the second line of cells only for the row that is active."""
    grids = [r["id"] for r in records if r["automation_id"] == GRID_ID]
    if len(grids) != 1:
        raise Stop(f"found {len(grids)} statement grids instead of one")
    by_id = {r["id"]: r for r in records}

    def above(record):
        while record["parent"] is not None:
            record = by_id[record["parent"]]
            yield record

    rows, columns = {}, set()
    for record in records:
        chain = list(above(record))
        if not any(a["id"] == grids[0] for a in chain):
            continue
        if record["control_type"] == "HeaderItem" and record["name"]:
            columns.add(record["name"])
        is_row = record["control_type"] == "DataItem" and chain[0]["control_type"] == "Tree"
        if is_row and (record["automation_id"] == "-1" if add_line else record["automation_id"].isdigit()):
            rows[record["id"]] = {}
        if record["control_type"] == "Edit" and record["name"] and record["automation_id"].isdigit():
            row = next((rows[a["id"]] for a in chain if a["id"] in rows), None)
            if row is None:
                continue
            if record["name"] in row:
                raise Stop(f"a row has two cells called {record['name']}")
            if not record["has_value_pattern"] or not record["rect"]:
                raise Stop(f"the cell {record['name']} cannot be read")
            row[record["name"]] = Cell(record["name"], record["automation_id"], (record["value"] or "").strip(),
                                       tuple(record["rect"]), bool(record["read_only"]))
    if add_line:  # the totals are a -1 line too, but without cells to type into
        rows = {key: row for key, row in rows.items() if row}
    missing = needed - columns
    if missing:
        raise Stop(f"this is not the {title} statement: no column {', '.join(sorted(missing))}")
    if not (add_line or partial) and any(needed - set(row) for row in rows.values()):  # the add line has no second line of cells
        raise Stop("a row does not show all its cells")
    return list(rows.values())


def _amounts(row: dict) -> dict:
    """The amounts of a row by box. A value in a column without a box counts as "something else"."""
    found = {box: row[column].value for box, column in BOX_COLUMNS.items() if row[column].value}
    if any(row[column].value for column in OTHER_AMOUNTS):
        found["something else"] = "1"
    return found


def as_units(rows: list, skip=None) -> list:
    """The rows as entries.check_units wants them, without blank ones and without row `skip`."""
    return [{"name": row["Payer"].value, "recipient": row["TSJ"].value, "amounts": _amounts(row)}
            for index, row in enumerate(rows)
            if index != skip and (row["Payer"].value or _amounts(row))]


def make_plan(form: Form, rows: list) -> Plan:
    """Which row to fill and what to type. Raises Stop unless exactly one empty row fits."""
    amounts = clean_amounts(form.amounts)
    unknown = sorted(set(amounts) - set(BOX_COLUMNS))
    if unknown:
        raise Stop(f"box {', '.join(unknown)} has no agreed column yet, so the form is not entered at all")
    if min(amounts.values()) < 0:
        raise Stop("a negative amount: a person has to look at this form")
    company = ein_check.company_key(form.name)
    if not company:
        raise Stop("the form has no payer name")
    same = [i for i, row in enumerate(rows) if ein_check.company_key(row["Payer"].value) == company]
    empty = [i for i in same if not _amounts(rows[i])]
    if not same:
        raise Stop("no row names this payer, and adding a row is not supported yet")
    if len(empty) != 1:
        raise Stop(f"{len(same)} row(s) of this payer, {len(empty)} of them without amounts: expected exactly one to fill")
    row = rows[empty[0]]
    if row["TSJ"].value != form.recipient:
        raise Stop(f"row {empty[0] + 1} belongs to {row['TSJ'].value or 'nobody'}, the form to {form.recipient}")
    entries = [(column, amount_text(amounts[box])) for box, column in BOX_COLUMNS.items()
               if amounts.get(box, 0) >= 50]
    locked = [column for column, _ in entries if row[column].read_only]
    if locked:
        raise Stop(f"read-only: {', '.join(locked)}")
    return Plan(empty[0], entries)


def amount_text(cents: int) -> str:
    """Whole dollars, 50 cents and more rounded up: UltraTax keeps no cents (842.37 typed, 842 shown)."""
    return str((cents + 50) // 100)


def _same_amount(shown: str, text: str) -> bool:
    try:
        return clean_amounts({"x": shown}) == clean_amounts({"x": text})
    except ValueError:
        return False


def verify(before: list, after: list, row: int, typed: dict) -> None:
    """Raises Stop unless `after` is `before` plus exactly the `typed` amounts (column -> text) in `row`."""
    if len(after) != len(before):
        raise Stop(f"the statement had {len(before)} row(s) and now has {len(after)}")
    for index, (old, new) in enumerate(zip(before, after)):
        if set(old) != set(new):
            raise Stop(f"row {index + 1} shows other cells than before")
        for column in old:
            if index == row and column in typed:
                if not _same_amount(new[column].value, typed[column]):
                    raise Stop(f"row {index + 1}, {column}: typed {typed[column]}, the cell shows {new[column].value!r}")
            elif new[column].value != old[column].value:
                raise Stop(f"row {index + 1}, {column} changed although nothing was typed there")


def enter(screen, plan: Plan, rows: list, report=print) -> None:
    """Type the plan, one cell at a time, reading the whole statement back after each.

    `rows` is the reading the plan was made from: if the screen shows anything else now, nothing is typed."""
    verify(rows, screen.rows(), plan.row, {})
    typed = {}
    for column, text in plan.entries:
        cell = screen.rows()[plan.row][column]
        if cell.value:
            raise Stop(f"row {plan.row + 1}, {column} is no longer empty")
        screen.type_into(cell, text)
        typed[column] = text
        verify(rows, screen.rows(), plan.row, typed)
        report(f"  {column}: typed and read back")


def find_entered(form: Form, rows: list) -> int:
    """The row that holds exactly this form. Raises Stop when there is not exactly one."""
    wanted, company = clean_amounts(form.amounts), ein_check.company_key(form.name)
    found = []
    for index, row in enumerate(rows):
        try:
            same = clean_amounts(_amounts(row)) == wanted
        except ValueError:
            continue
        if same and row["TSJ"].value == form.recipient and ein_check.company_key(row["Payer"].value) == company:
            found.append(index)
    if len(found) != 1:
        raise Stop(f"{len(found)} rows hold this form, expected one")
    return found[0]
