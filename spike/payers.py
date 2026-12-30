"""Enter a 1099-INT, 1099-DIV or 1099-G as one row of its statement.

No UltraTax in here, as in w2.py. A row of the same payer and person without amounts, carried over from last
year, is filled in; otherwise a new row is typed. Nothing is overwritten. A box without an agreed column
refuses the whole form.
"""
import re
from dataclasses import dataclass
from datetime import datetime

from spike import ein as ein_check
from spike.entries import Form, clean_amounts
from spike.interest import Stop, amount_text
from spike.w2 import TEXT


@dataclass(frozen=True)
class Sheet:
    field: int       # the field beside the S button
    columns: dict    # box -> column of an amount
    others: tuple    # columns that hold amounts no box is agreed for
    screen: str = "B&D"
    payer: str = "Payer"
    person: str = "TSJ"   # "" when the statement has no such column
    state_id: str = "State ID No."

    @property
    def needed(self) -> frozenset:
        return frozenset({self.payer, "State", *self.columns.values(), *self.others} | ({self.person, self.state_id} - {""}))


SHEETS = {
    # Not agreed: 3 (US Ob takes an amount or a percentage), 6 and 7 (no column), 8 and 9 (how they add up), 10-14.
    "1099-INT": Sheet(20000, {"1": "Interest Income", "2": "Early W/D Penalty", "4": "Fed W/H", "5": "Inv Exp",
                              "17": "State W/H"},
                      ("Tax Exempt", "AMT Int Income (PAB)", "US Ob ($ or %)", "In-State Muni ($ or %)",
                       "In-State Source %")),
    # Not agreed: 2e and 2f (no column), 3, 9, 10 (screen Info), 7 and 8 (no column), 12 and 13 (how they add up).
    "1099-DIV": Sheet(20002, {"1a": "Ordinary Dividend", "1b": "Qualified Dividend", "2a": "Total Cap Gain",
                              "2b": "Sec. 1250", "2c": "Sec. 1202", "2d": "28% Cap Gain", "4": "Fed W/H",
                              "5": "Sec. 199A Div", "6": "Inv Exp", "16": "State W/H"},
                      ("Tax Exempt Amount", "AMT Exempt Div (PAB)", "US Ob ($ or %)", "In-St Muni ($ or %)",
                       "In-St Src %")),
    # 1099-G. There is no column for a person here, but one amount for each. Box 3 is a year; 5 to 9 are not agreed.
    "unemployment T": Sheet(20003, {"1": "Taxpayer Amount", "4": "Federal W/H", "11": "State W/H"},
                            ("Spouse Amount", "Local W/H"), "Income", "Description", "", ""),
    "unemployment S": Sheet(20003, {"1": "Spouse Amount", "4": "Federal W/H", "11": "State W/H"},
                            ("Taxpayer Amount", "Local W/H"), "Income", "Description", "", ""),
    "refund": Sheet(20000, {"2": "Refund Amount"}, ("Amount Allocated to Tax Paid in Following Year",), "Refunds",
                    "Description", "TS", ""),
}
FORMS = ("1099-INT", "1099-DIV", "1099-G")
KNOWN = {"form", "year", "recipient", "ein", "payer", "account", "boxes", "state", "state_id", "corrected", "note",
         "person"}


def sheet_of(data: dict) -> Sheet:
    if data.get("form") != "1099-G":
        if data.get("form") not in FORMS:
            raise Stop(f"not a form this program knows: {data.get('form')}")
        return SHEETS[data["form"]]
    amounts = clean_amounts(data["boxes"])
    if data["recipient"] not in ("T", "S"):
        raise Stop("a 1099-G belongs to T or S here")
    if bool(amounts.get("1")) == bool(amounts.get("2")):
        raise Stop("a 1099-G is entered with either box 1 or box 2: they go to different screens")
    if amounts.get("1"):
        return SHEETS[f"unemployment {data['recipient']}"]
    if data.get("tax_year") != data["year"] - 1:
        raise Stop("box 3: the screen Refunds is for refunds of last year's tax only")
    return SHEETS["refund"]


def load(data: dict, client: str, sheet=None) -> tuple:
    """(Form, its Sheet, column -> text in typing order). Refuses anything it cannot place."""
    sheet = sheet or sheet_of(data)
    unknown = set(data) - KNOWN - ({"tax_year"} if data["form"] == "1099-G" else set())
    if unknown:
        raise Stop(f"nothing is agreed for: {', '.join(sorted(unknown))}")
    if data.get("corrected"):
        raise Stop("a corrected form replaces an earlier one: a person has to enter it")
    amounts = clean_amounts(data["boxes"])
    lost = sorted(set(amounts) - set(sheet.columns))
    if lost:
        raise Stop(f"box {', '.join(lost)} has no agreed column yet, so the form is not entered at all")
    if amounts and min(amounts.values()) < 0:
        raise Stop("a negative amount: a person has to look at this form")
    state_tax = {"1099-INT": "17", "1099-DIV": "16", "1099-G": "11"}[data["form"]]
    if (state_tax in amounts or sheet.screen == "Refunds") and not data.get("state"):
        raise Stop("state tax without a state")
    if data.get("state_id") and not sheet.state_id:
        raise Stop("this statement has no column for a state ID number")
    form = Form(client=client, year=data["year"], form=data["form"], ein=data["ein"], recipient=data["recipient"],
                amounts=data["boxes"], account=data.get("account", ""), name=data["payer"])
    texts = {sheet.payer: data["payer"].strip()} | ({sheet.person: data["recipient"]} if sheet.person else {})
    texts.update({column: amount_text(amounts[box]) for box, column in sheet.columns.items()
                  if amounts.get(box, 0) >= 50})
    texts.update({c: data[k].strip() for k, c in (("state", "State"), ("state_id", sheet.state_id)) if data.get(k)})
    for column, text in texts.items():
        if not TEXT.fullmatch(text):
            raise Stop(f"{column}: empty, or a character that is not typed")
    return form, sheet, texts


def check_boxes(data: dict) -> list:
    """Parts that are larger than their total: a misread number. Questions, not errors."""
    cents, found = clean_amounts(data["boxes"]), []
    if data["form"] == "1099-DIV":
        for part, whole in (("1b", "1a"), ("5", "1a"), ("2b", "2a"), ("2c", "2a"), ("2d", "2a")):
            if cents.get(part, 0) > cents.get(whole, 0):
                found.append(ein_check.Finding(ein_check.REVIEW, "sum", f"box {part} is more than box {whole}"))
    if sheet_of(data).screen == "Refunds":
        found.append(ein_check.Finding(ein_check.REVIEW, "type-code", "the Type Code of the refund is left blank: "
                                       "a person has to decide whether it needs one"))
    return found


def amounts_of(row: dict, sheet: Sheet) -> dict:
    found = {box: row[column].value for box, column in sheet.columns.items() if row[column].value}
    if any(row[column].value for column in sheet.others):
        found["something else"] = "1"
    return found


def is_blank(row: dict, sheet: Sheet) -> bool:
    return not row[sheet.payer].value and not amounts_of(row, sheet)


def as_units(rows: list, sheet: Sheet, skip=None) -> list:
    """The rows as entries.check_units wants them. `skip`: the row that is to be filled in."""
    return [{"name": r[sheet.payer].value, "amounts": amounts_of(r, sheet)}
            | ({"recipient": r[sheet.person].value} if sheet.person else {})
            if i != skip and not is_blank(r, sheet) else {"ein": "99-9999999"} for i, r in enumerate(rows)]


def find_place(form: Form, sheet: Sheet, rows: list, texts: dict) -> int:
    """The row to type into: last year's row of this payer and person, a blank one, or len(rows) for a new one."""
    company = ein_check.company_key(form.name)
    same = [i for i, r in enumerate(rows) if ein_check.company_key(r[sheet.payer].value) == company
            and not amounts_of(r, sheet) and (not sheet.person or r[sheet.person].value in ("", form.recipient))]
    if len(same) > 1:
        raise Stop(f"{len(same)} rows of this payer have no amounts: a person has to choose")
    if same:
        for column in filter(None, ("State", sheet.state_id)):
            held = rows[same[0]][column].value
            if held and held.casefold() != texts.get(column, "").casefold():
                raise Stop(f"last year's row holds {column} {held!r}, the form says {texts.get(column, '')!r}")
        return same[0]
    blank = [i for i, r in enumerate(rows) if is_blank(r, sheet)]
    return blank[0] if blank else len(rows)


def find_begun(form: Form, sheet: Sheet, rows: list, texts: dict) -> int:
    """The one row that a stopped entry left half-typed: this payer, and nothing that the form does not say."""
    found = []
    for index, row in enumerate(rows):
        columns = [c for c in (*texts, *sheet.columns.values(), *sheet.others) if row[c].value]
        if row[sheet.payer].value and all(c in texts and matches(c, texts[c], row[c].value) for c in columns):
            found.append(index)
    if len(found) != 1:
        raise Stop(f"{len(found)} rows look like the one that was begun, expected one")
    return found[0]


def matches(column: str, text: str, shown: str) -> bool:
    if column in ("Payer", "Description"):
        return ein_check.company_key(text) == ein_check.company_key(shown)
    if re.fullmatch(r"\d\d/\d\d/\d\d(\d\d)?", text):
        return day(shown) == day(text)
    if re.fullmatch(r"\d+(\.\d+)?", text) and column != "State ID No.":
        try:
            return clean_amounts({"x": shown}) == clean_amounts({"x": text})
        except ValueError:
            return False
    return " ".join(shown.split()).casefold() == text.casefold()


def day(text: str):
    for form in ("%m/%d/%Y", "%m/%d/%y"):
        try:
            return datetime.strptime(text.strip(), form)
        except ValueError:
            continue
    return text


def _unchanged(before: list, after: list, but) -> None:
    """Raises Stop when a row other than `but` shows another value. Rows that are not active show fewer cells."""
    for number, (old, new) in enumerate(zip(before, after)):
        if number != but and any(old[c].value != new[c].value for c in set(old) & set(new)):
            raise Stop(f"row {number + 1} changed")


def enter(screen, sheet: Sheet, rows: list, place: int, texts: dict, report=print, begun=False) -> None:
    """Type the row, reading the whole statement back after each cell. `rows` is the reading `place` came from."""
    now = screen.rows()
    _unchanged(rows, now, None)
    if place == len(rows):
        screen.add_row()
    else:
        screen.activate(place)
    now, typed = screen.rows(), {}
    if len(now) != max(len(rows), place + 1):
        raise Stop("the new row did not come up")
    _unchanged(rows, now, place)
    check_row(now[place], sheet, {}, texts if begun else {})
    for column, text in texts.items():
        if column not in now[place]:
            raise Stop(f"the cell {column} is not shown")
        cell = now[place][column]
        if cell.value and matches(column, text, cell.value):
            report(f"  {column}: already there")
        elif cell.value or cell.read_only:
            raise Stop(f"{column} cannot be filled: it holds {cell.value!r}")
        else:
            screen.type_into(cell, text)
            report(f"  {column}: typed")
        typed[column] = text
        before, now = now, screen.rows()
        if len(now) != len(before):
            raise Stop("the number of rows changed")
        _unchanged(rows, now, place)
        check_row(now[place], sheet, typed, texts if begun else {})


def check_row(row: dict, sheet: Sheet, texts: dict, also=()) -> None:
    """Raises Stop unless `row` shows `texts` and no amount besides, except in the columns `also`."""
    for column, text in texts.items():
        if column not in row or not matches(column, text, row[column].value):
            raise Stop(f"{column}: expected {text!r}, the cell shows {row[column].value if column in row else None!r}")
    more = [c for c in (*sheet.columns.values(), *sheet.others) if c in row and row[c].value and c not in texts and c not in also]
    if more:
        raise Stop(f"{', '.join(more)} filled although the form has no such amount")


def find_entered(form: Form, sheet: Sheet, rows: list, texts: dict) -> int:
    """The one row that holds exactly this form."""
    found = []
    for index, row in enumerate(rows):
        try:
            check_row(row, sheet, texts)
        except Stop:
            continue
        found.append(index)
    if len(found) != 1:
        raise Stop(f"{len(found)} rows hold this form, expected one")
    return found[0]
