"""Enter a 1099-INT, 1099-DIV or 1099-G as one row of its statement.

No UltraTax in here, as in w2.py. A row of the same payer and person without amounts, carried over from last
year, is filled in; otherwise a new row is typed. Nothing is overwritten. A box without an agreed column
refuses the whole form.
"""
import re
from dataclasses import dataclass, replace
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
    state: str = "State"
    year: str = ""        # the column that says which year a row is about, if there is one
    code: str = ""        # the column of the Type Code, where a payer can have a line of its own for bond premium
    premium: bool = False  # whether this is that line
    foreign: bool = False  # whether the columns for foreign income have to be shown first
    line: str = ""         # the code of every line of this kind, where the statement mixes kinds
    copies: tuple = ()     # (column, the column of the same row whose amount UltraTax puts there)
    fills: str = ""        # the description that UltraTax puts over any other when that code is typed
    state_tax: str = ""    # the column of the state tax, where a payer can have lines of their own for more states
    state_line: bool = False  # whether this is such a line, which holds the state tax and no other amount

    @property
    def needed(self) -> frozenset:
        return frozenset({self.payer, *self.columns.values(), *self.others, FOREIGN if self.foreign else ""}
                         | {self.person, self.state_id, self.state, self.year, self.code}) - {""}


FOREIGN = "X if Foreign"
BUSINESS = "Trade or Business"


SHEETS = {
    # After UltraTax's own table (atlas/screens/bd-boxes.md): Interest Income is box 1 plus box 3, Tax Exempt is box 8
    # less box 13 and includes box 9. Box 10 is added to Interest Income; 11 and 12 go to the sheet "premium".
    "1099-INT": Sheet(20000, {"1": "Interest Income", "2": "Early W/D Penalty", "4": "Fed W/H", "5": "Inv Exp",
                              "17": "State W/H", "3": "US Ob ($ or %)", "8": "Tax Exempt", "9": "AMT Int Income (PAB)"},
                      ("In-State Muni ($ or %)", "In-State Source %"), code="Type Code", state_tax="State W/H"),
    # A second line of the same payer with Type Code 6 and a positive amount, as the help asks. Not seen
    # yet: that Schedule B subtracts it. The total on B&D adds it.
    "premium": Sheet(20000, {"11 and 12": "Interest Income"},
                     ("Early W/D Penalty", "Fed W/H", "Inv Exp", "State W/H", "US Ob ($ or %)", "Tax Exempt",
                      "AMT Int Income (PAB)", "In-State Muni ($ or %)", "In-State Source %"), state_id="", state="",
                     code="Type Code", premium=True),
    # Box 12 includes box 13. Boxes 3, 9 and 10 go to the sheet "distributions".
    "1099-DIV": Sheet(20002, {"1a": "Ordinary Dividend", "1b": "Qualified Dividend", "2a": "Total Cap Gain",
                              "2b": "Sec. 1250", "2c": "Sec. 1202", "2d": "28% Cap Gain", "4": "Fed W/H",
                              "5": "Sec. 199A Div", "6": "Inv Exp", "16": "State W/H",
                              "12": "Tax Exempt Amount", "13": "AMT Exempt Div (PAB)"},
                      ("US Ob ($ or %)", "In-St Muni ($ or %)", "In-St Src %"), state_tax="State W/H"),
    # A record only: UltraTax carries nothing from here to the return.
    "distributions": Sheet(0, {"3": "Nondividend Distribution", "9": "Cash Liquidation Distribution",
                               "10": "Noncash Liquidation Distribution"}, (), "Info", state_id="", state="",
                           year="Year of Distribution"),
    # 1099-G. There is no column for a person here, but one amount for each. Box 3 is a year. The numbers of the state
    # boxes are those of the form before December 2026, see government().
    "unemployment T": Sheet(20003, {"1": "Taxpayer Amount", "4": "Federal W/H", "11": "State W/H"},
                            ("Spouse Amount", "Local W/H"), "Income", "Description", "", ""),
    "unemployment S": Sheet(20003, {"1": "Spouse Amount", "4": "Federal W/H", "11": "State W/H"},
                            ("Taxpayer Amount", "Local W/H"), "Income", "Description", "", ""),
    "refund": Sheet(20000, {"2": "Refund Amount"}, ("Amount Allocated to Tax Paid in Following Year", BUSINESS), "Refunds",
                    "Description", "TS", ""),
    # Boxes 5 and 6 are lines of Other income, told apart by the Federal Code that UltraTax's table names.
    "rtaa": Sheet(20010, {"5": "Amount", "4": "Federal W/H", "11": "State W/H"}, (), "Income", "Description", "TSJ", "",
                  code="Federal Code", line="18", fills="Trade adjst assist (RTAA)"),
    "grants": Sheet(20010, {"6": "Amount", "4": "Federal W/H", "11": "State W/H"}, (), "Income", "Description", "TSJ", "",
                    code="Federal Code", line="19", fills="Taxable grants"),
    # Agricultural program payments of one unit of the folder Farm (Schedule F).
    "farm": Sheet(20036, {"7": "Total Agriculture Payments", "9": "Market Gain"}, ("Taxable Amount",), "F", "Description",
                  "", "", "", copies=("Taxable Amount", "Total Agriculture Payments")),
}
# The second state of a 1099-INT or 1099-DIV: one more line of the same payer.
SHEETS |= {f"{form} state": replace(SHEETS[form], state_line=True) for form in ("1099-INT", "1099-DIV")}
STATE_BOX = {"1099-INT": "17", "1099-DIV": "16", "1099-G": "11"}
FORMS = ("1099-INT", "1099-DIV", "1099-G")
KNOWN_G = {"tax_year", "trade_or_business", "farm", "withheld_from"}  # box 3, box 8, the description of the unit in the
# folder Farm, and the box of the payment that box 4 and the state tax were withheld from
KNOWN = {"cusip", "fatca", "form", "year", "recipient", "ein", "payer", "account", "boxes", "state", "state_id", "corrected", "note",
         "person", "foreign_income", "foreign_country", "country_code", "more_states"}
# Form -> (box of the foreign tax, {what `foreign_income` may name: its column}). These columns are hidden at first.
FOREIGN_PARTS = {"1099-INT": ("6", {"interest": "Foreign Amt (If different)"}),
                 "1099-DIV": ("7", {"ordinary": "Foreign Ord Div", "qualified": "Foreign Qual Div",
                                    "capital_gain": "Foreign Cap Gain"})}
PREMIUM_BOXES, PREMIUM_CODE = ("11", "12"), "6"  # of a 1099-INT
RECORD_BOXES = ("3", "9", "10")       # of a 1099-DIV
NOT_FOR_INDIVIDUALS = ("2e", "2f")    # of a 1099-DIV: UltraTax's table says they are not needed for US individuals


def with_foreign(form: str) -> Sheet:
    """The sheet of a 1099-INT or 1099-DIV with the columns for foreign income."""
    sheet, (box, parts) = SHEETS[form], FOREIGN_PARTS[form]
    return replace(sheet, foreign=True, columns={**sheet.columns, box: "Foreign Tax Paid", **parts})


def sheet_of(data: dict) -> Sheet:
    if data.get("form") != "1099-G":
        if data.get("form") not in FORMS:
            raise Stop(f"not a form this program knows: {data.get('form')}")
        if data.get("foreign_income") or FOREIGN_PARTS[data["form"]][0] in clean_amounts(data["boxes"]):
            return with_foreign(data["form"])
        return SHEETS[data["form"]]
    return government(data)[0][0]


def government(data: dict) -> list:
    """[(Sheet, its boxes)] of a 1099-G. Every kind of payment has a statement or a line of its own."""
    boxes = state_boxes(data["boxes"])
    if data["recipient"] not in ("T", "S"):
        raise Stop("a 1099-G belongs to T or S here")
    income = [(name, taken) for name, own in (("unemployment " + data["recipient"], "1"), ("refund", "2"), ("rtaa", "5"),
                                              ("grants", "6"), ("farm", "79"))
              if (taken := {b: boxes[b] for b in own if boxes.get(b)})]
    kinds = [name for name, _ in income]
    if not kinds:
        raise Stop("a 1099-G without an income in box 1, 2, 5, 6, 7 or 9")
    if "refund" in kinds and data.get("tax_year") != data["year"] - 1:
        raise Stop("box 3: the screen Refunds is for refunds of last year's tax only")
    if data.get("trade_or_business") and "refund" not in kinds:
        raise Stop("box 8 is about box 2, which is blank")
    if ("farm" in kinds) != bool(data.get("farm")):
        raise Stop("boxes 7 and 9 belong to one farm: a person has to say which, as `farm`, and only for these boxes")
    rest = {b: c for b, c in boxes.items() if not any(b in taken for _, taken in income)}
    if set(rest) & {"4", "11"}:
        said = str(data.get("withheld_from") or "")
        holders = [taken for name, taken in income if "4" in SHEETS[name].columns and (not said or said in taken)]
        if len(holders) != 1 or "farm" in kinds and not said:
            raise Stop("box 4 or the state tax: a person has to say which of the payments it was withheld from")
        holders[0].update(rest)
    elif data.get("withheld_from"):
        raise Stop("withheld_from is about box 4 and the state tax, which are blank")
    elif rest:
        raise Stop(f"box {', '.join(sorted(rest))} has no agreed column yet, so the form is not entered at all")
    return [(SHEETS[name], taken) for name, taken in income]


def state_boxes(boxes: dict) -> dict:
    """The boxes with an amount, with the state tax as box 11. The form of December 2026 has it in box 12, after a
    new box 10 for family leave benefits; on earlier ones 10 is the state, which is not an amount."""
    boxes = {b: v for b, v in ((str(b).strip().lower(), v) for b, v in boxes.items()) if clean_amounts({b: v})}
    if "10" in boxes:
        raise Stop("box 10, family leave benefits, has no agreed column yet, so the form is not entered at all")
    if "12" in boxes:
        if "11" in boxes:
            raise Stop("boxes 11 and 12 both hold an amount: no edition of the 1099-G has that")
        boxes["11"] = boxes.pop("12")
    return boxes


def load(data: dict, client: str, sheet=None) -> tuple:
    """(Form, its Sheet, column -> text in typing order). Refuses anything it cannot place."""
    sheet = sheet or sheet_of(data)
    unknown = set(data) - KNOWN - (KNOWN_G if data["form"] == "1099-G" else set())
    if unknown:
        raise Stop(f"nothing is agreed for: {', '.join(sorted(unknown))}")
    if data.get("corrected"):
        raise Stop("a corrected form replaces an earlier one: a person has to enter it")
    if data.get("country_code") and (data["form"] not in FOREIGN_PARTS or not re.fullmatch("[A-Z]{2}", str(data["country_code"]))):
        raise Stop("country_code: the two letters of the country, on a 1099-INT or 1099-DIV")
    amounts = clean_amounts(state_boxes(data["boxes"]) if data["form"] == "1099-G" else data["boxes"])
    if data["form"] == "1099-DIV":
        amounts = {b: c for b, c in amounts.items() if b not in NOT_FOR_INDIVIDUALS}
    amounts.update(_foreign(data, sheet))
    if data["form"] == "1099-INT" and "13" in amounts:
        amounts["8"] = amounts.get("8", 0) - amounts.pop("13")
    lost = sorted(set(amounts) - set(sheet.columns) - ({"10"} if data["form"] == "1099-INT" else set()))
    if lost:
        raise Stop(f"box {', '.join(lost)} has no agreed column yet, so the form is not entered at all")
    if amounts and min(amounts.values()) < 0:
        raise Stop("a negative amount: a person has to look at this form")
    state_tax = STATE_BOX[data["form"]]
    if sheet.state_tax and set(amounts) == {state_tax}:
        raise Stop("state tax without any income: a person has to look at this form")
    if (state_tax in amounts or sheet.screen == "Refunds") and not data.get("state"):
        raise Stop("state tax without a state")
    if data.get("state_id") and not sheet.state_id:
        raise Stop("this statement has no column for a state ID number")
    form = Form(client=client, year=data["year"], form=data["form"], ein=data["ein"], recipient=data["recipient"],
                amounts=data["boxes"], account=data.get("account", ""), name=data["payer"])
    if data["form"] == "1099-INT" and {"3", "10"} & set(amounts):
        amounts["1"] = amounts.get("1", 0) + amounts.get("3", 0) + amounts.pop("10", 0)
    # The code before the payer, who is typed over UltraTax's own description: without a name nobody could tell
    # later whose line it is.
    texts = ({sheet.code: sheet.line} if sheet.line else {}) | {sheet.payer: data["payer"].strip()} | ({sheet.person: data["recipient"]} if sheet.person else {})
    texts.update({column: amount_text(amounts[box]) for box, column in sheet.columns.items()
                  if amounts.get(box, 0) >= 50})
    if sheet.foreign:
        texts[FOREIGN] = "X"
    texts.update({c: data[k].strip() for k, c in (("state", sheet.state), ("state_id", sheet.state_id)) if c and data.get(k)})
    if sheet.screen == "Refunds" and data.get("trade_or_business"):
        texts[BUSINESS] = "X"
    for column, text in texts.items():
        if not TEXT.fullmatch(text):
            raise Stop(f"{column}: empty, or a character that is not typed")
    return form, sheet, texts


def _foreign(data: dict, sheet: Sheet) -> dict:
    """How much of the income is foreign, as part -> cents. A 1099 shows the foreign tax but not that amount."""
    said = data.get("foreign_income")
    if not sheet.foreign:
        if said:
            raise Stop("foreign income has no agreed column here")
        return {}
    if said == "all":
        return {}
    parts = FOREIGN_PARTS[data["form"]][1]
    if not isinstance(said, dict) or not said or set(said) - set(parts):
        raise Stop(f'a person has to say how much of the income is foreign: foreign_income is "all" or holds {", ".join(parts)}')
    return clean_amounts(said)


def without_premium(data: dict) -> tuple:
    """(the data without boxes 11 and 12, column -> text of the line for bond premium or None)."""
    premium = {b: c for b, c in clean_amounts(data["boxes"]).items() if b in PREMIUM_BOXES}
    if data.get("form") != "1099-INT" or not premium:
        return data, None
    if min(premium.values()) < 0:
        raise Stop("a negative amount: a person has to look at this form")
    rest = {**data, "boxes": {b: v for b, v in data["boxes"].items() if str(b).strip().lower() not in premium}}
    if sum(premium.values()) < 50:
        return rest, None
    sheet = SHEETS["premium"]
    # The code first: a line that a stop left with the payer alone could not be told from the one for the interest.
    return rest, {sheet.code: PREMIUM_CODE, sheet.payer: data["payer"].strip(), sheet.person: data["recipient"],
                  sheet.columns["11 and 12"]: amount_text(sum(premium.values()))}


def without_distributions(data: dict) -> tuple:
    """(the data without boxes 3, 9 and 10 of a 1099-DIV, column -> text of the record about them or None)."""
    apart = {b: c for b, c in clean_amounts(data["boxes"]).items() if b in RECORD_BOXES} if data.get("form") == "1099-DIV" else {}
    if not apart:
        return data, None
    if min(apart.values()) < 0:
        raise Stop("a negative amount: a person has to look at this form")
    rest = {**data, "boxes": {b: v for b, v in data["boxes"].items() if str(b).strip().lower() not in apart}}
    if max(apart.values()) < 50:
        return rest, None
    sheet = SHEETS["distributions"]
    return rest, {sheet.payer: data["payer"].strip(), sheet.person: data["recipient"], sheet.year: str(data["year"])} | {
        sheet.columns[b]: amount_text(c) for b, c in apart.items() if c >= 50}


def state_lines(data: dict) -> list:
    """column -> text of one more line of the payer for every state after the first."""
    sheet, found = SHEETS[f"{data['form']} state"], []
    for line in data.get("more_states") or ():
        if set(line) - {"state", "state_id", "tax"} or not re.fullmatch("[A-Z]{2}", str(line.get("state"))):
            raise Stop("another state needs its two letters, its state ID and its tax, and nothing else")
        cents = clean_amounts({"x": line.get("tax") or 0}).get("x", 0)
        if cents < 0:
            raise Stop("a negative amount: a person has to look at this form")
        if cents < 50:
            continue  # check_boxes tells of it
        # The amount first: a line that a stop left with the payer alone could not be told from one for the income.
        texts = {sheet.state_tax: amount_text(cents), sheet.payer: data["payer"].strip(), sheet.person: data["recipient"],
                 sheet.state: line["state"], sheet.state_id: (line.get("state_id") or "").strip()}
        texts = {c: t for c, t in texts.items() if t}
        if any(not TEXT.fullmatch(t) for t in texts.values()):
            raise Stop("a state line holds a character that is not typed")
        if texts in found:
            raise Stop("two state lines that are the same: a person has to look at this form")
        found.append(texts)
    return found


def parts(data: dict, client: str) -> tuple:
    """As _parts(), and a line for every state after the first."""
    form, rows = _parts(data, client)
    if data.get("more_states"):
        if data["form"] not in ("1099-INT", "1099-DIV"):
            raise Stop("several states: only a 1099-INT or 1099-DIV has lines for them")
        rows += [(SHEETS[f"{data['form']} state"], texts) for texts in state_lines(data)]
        form = replace(form, amounts={**form.amounts, **{f"{STATE_BOX[data['form']]} state {n}": line.get("tax") or 0
                                                         for n, line in enumerate(data["more_states"], 2)}})
    return form, rows


def _parts(data: dict, client: str) -> tuple:
    """(Form of the whole document, [(Sheet, column -> text)]): one row to type, or two for a 1099-INT with bond
    premium, and for a 1099-DIV with nondividend or liquidating distributions, which have a record of their own."""
    if data.get("form") == "1099-G":
        loaded = [load({**data, "boxes": taken}, client, sheet) for sheet, taken in government(data)]
        return replace(loaded[0][0], amounts=state_boxes(data["boxes"])), [(sheet, texts) for _, sheet, texts in loaded]
    whole, (data, premium) = data["boxes"], without_premium(data)
    if premium:
        form, sheet, texts = load(data, client)
        return replace(form, amounts=whole), [(sheet, texts), (SHEETS["premium"], premium)]
    rest, record = without_distributions(data)
    if record is None:
        form, sheet, texts = load(rest, client)
        return replace(form, amounts=whole), [(sheet, texts)]
    rows = []
    if clean_amounts(rest["boxes"]):
        form, sheet, texts = load(rest, client)
        rows.append((sheet, texts))
    else:  # nothing but distributions: load() would find no amount, but its other checks count
        form, _, _ = load({**data, "boxes": {"1a": 1}}, client)
    return replace(form, amounts=whole), rows + [(SHEETS["distributions"], record)]


def as_typed(form: Form, sheet: Sheet, texts: dict) -> Form:
    """The form with the amounts as this sheet shows them, for comparing it with the rows that are there."""
    return replace(form, amounts={box: texts[c] for box, c in sheet.columns.items() if c in texts} or form.amounts)


def check_boxes(data: dict) -> list:
    """Parts that are larger than their total: a misread number. Questions, not errors."""
    cents, found = clean_amounts(data["boxes"]), []
    def ask(code, message):
        found.append(ein_check.Finding(ein_check.REVIEW, code, message))

    pairs = {"1099-DIV": (("1b", "1a"), ("5", "1a"), ("2b", "2a"), ("2c", "2a"), ("2d", "2a"), ("13", "12")),
             "1099-INT": (("9", "8"), ("11", "1"), ("12", "3"))}.get(data["form"], ())
    for part, whole in pairs:
        if cents.get(part, 0) > cents.get(whole, 0):
            ask("sum", f"box {part} is more than box {whole}")
    if pairs and cents.get({"1099-DIV": "12", "1099-INT": "8"}[data["form"]]):
        ask("in-state", "tax-exempt income: how much of it is from the client's own state is left blank for a person")
    if data["form"] == "1099-DIV":
        if set(cents) & set(RECORD_BOXES):
            ask("distributions", "boxes 3, 9 and 10 go to a record that does not reach the return: a person has to compare "
                "them with the basis, and what is above it is a capital gain")
        if set(cents) & set(NOT_FOR_INDIVIDUALS):
            ask("897", "boxes 2e and 2f are not typed: they are not needed for US individuals")
    if data["form"] == "1099-INT":
        if cents.get("11") or cents.get("12"):
            ask("premium", "boxes 11 and 12 are a second line with Type Code 6: look on Schedule B whether it is subtracted")
        if cents.get("10"):
            ask("discount", "box 10, market discount, is added to the interest: is it all from taxable bonds?")
        if cents.get("12"):
            ask("us-premium", "box 12 is subtracted on the federal return only: a person has to say whether the state "
                "subtracts box 3 before or after it")
    if any(clean_amounts({"x": line.get("tax") or 0}).get("x", 0) < 50 for line in data.get("more_states") or ()):
        ask("state-without-tax", "a second state without state tax is not typed")
    # They change no figure on the return, and the statement has no agreed column for them.
    for key, name in (("cusip", "the CUSIP number of a bond (1099-INT box 14)"), ("fatca", "the FATCA mark (1099-DIV box 11)")):
        if data.get(key):
            ask(key, f"{name} is not typed")
    if data.get("foreign_country") and not data.get("country_code"):
        ask("country", f"the country {data['foreign_country']!r} is not typed without its country_code of two letters: Form 1116 needs it")
    kinds = [sheet for sheet, _ in government(data)] if data["form"] == "1099-G" else []
    if SHEETS["refund"] in kinds:
        ask("type-code", "the Type Code of the refund is left blank: a person has to decide whether it needs one")
    if data.get("trade_or_business"):
        ask("business-refund", "box 8: this refund belongs on the Schedule C or F of the business, if it is taxable. Only the "
            "mark is typed; a person has to see that the income is on that schedule")
    if SHEETS["grants"] in kinds:
        ask("grant", "box 6 is entered as other income: a grant to a business or farm belongs on its schedule instead")
    if SHEETS["farm"] in kinds:
        ask("farm", "boxes 7 and 9: UltraTax takes all of box 7 as taxable, and nothing is typed about CCC loans or crop insurance")
        if "9" in state_boxes(data["boxes"]):
            ask("market-gain", "box 9: the total on the farm screen leaves the market gain out: look on Schedule F whether it is income there")
    return found


def besides(row: dict, sheet: Sheet) -> list:
    """The filled columns that no box is agreed for, without the one that UltraTax fills with a copy."""
    def copied(column):
        return column == (sheet.copies or [""])[0] and row[column].value == row[sheet.copies[1]].value
    return [c for c in sheet.others if c in row and row[c].value and not copied(c)]


def amounts_of(row: dict, sheet: Sheet) -> dict:
    found = {box: row[column].value for box, column in sheet.columns.items() if row[column].value}
    if besides(row, sheet):
        found["something else"] = "1"
    return found


def of_other_kind(row: dict, sheet: Sheet) -> bool:
    """Whether the row is a line for bond premium while the sheet is about the interest itself, or the reverse."""
    if not row[sheet.payer].value:
        return False
    if sheet.state_tax:
        filled = [c for c in (*sheet.columns.values(), *sheet.others) if c in row and row[c].value]
        if (filled == [sheet.state_tax]) != sheet.state_line:
            return True
    if not sheet.code:
        return False
    if sheet.line:  # a line without a code may be of any kind, so it counts
        return row[sheet.code].value.split()[:1] not in ([], [sheet.line])
    return (row[sheet.code].value.split()[:1] == [PREMIUM_CODE]) != sheet.premium


def unnamed(row: dict, sheet: Sheet) -> bool:
    """Whether the row shows UltraTax's own description instead of a payer."""
    return bool(sheet.fills) and row[sheet.payer].value == sheet.fills


def overrule_allowed(message: str, sheet: Sheet, payer: str) -> bool:
    """Whether UltraTax's Overrule notice tells of the payer typed over the description it had put there itself."""
    return bool(sheet.fills) and message.startswith(
        f"You have overruled a Calculated field from '{sheet.fills}' to '{payer}'")


def is_blank(row: dict, sheet: Sheet) -> bool:
    return not row[sheet.payer].value and not amounts_of(row, sheet)


def as_units(rows: list, sheet: Sheet, skip=None, year=None) -> list:
    """The rows as entries.check_units wants them. `skip`: the row that is to be filled in. Rows about another
    `year` do not count."""
    def other_year(row):
        return bool(sheet.year and year) and row[sheet.year].value not in ("", str(year))
    return [{"name": "" if unnamed(r, sheet) else r[sheet.payer].value, "amounts": amounts_of(r, sheet)}
            | ({"recipient": r[sheet.person].value} if sheet.person else {})
            if i != skip and not is_blank(r, sheet) and not other_year(r)
            and not of_other_kind(r, sheet) else {"ein": "99-9999999"} for i, r in enumerate(rows)]


def find_place(form: Form, sheet: Sheet, rows: list, texts: dict) -> int:
    """The row to type into: last year's row of this payer and person, a blank one, or len(rows) for a new one."""
    company = ein_check.company_key(form.name)
    same = [i for i, r in enumerate(rows) if ein_check.company_key(r[sheet.payer].value) == company
            and not amounts_of(r, sheet) and not of_other_kind(r, sheet) and (not sheet.person or r[sheet.person].value in ("", form.recipient))]
    if len(same) > 1:
        raise Stop(f"{len(same)} rows of this payer have no amounts: a person has to choose")
    if same:
        for column in filter(None, (sheet.state, sheet.state_id)):
            held = rows[same[0]][column].value
            if held and held.casefold() != texts.get(column, "").casefold():
                raise Stop(f"last year's row holds {column} {held!r}, the form says {texts.get(column, '')!r}")
        return same[0]
    blank = [i for i, r in enumerate(rows) if is_blank(r, sheet)]
    return blank[0] if blank else len(rows)


def names_payer(form: Form, sheet: Sheet, rows: list) -> bool:
    """Whether a row of this payer is there, for the year of the form where the sheet has years."""
    return any((ein_check.company_key(r[sheet.payer].value) == ein_check.company_key(form.name)
                or unnamed(r, sheet) and not amounts_of(r, sheet))
               and (not sheet.year or r[sheet.year].value in ("", str(form.year)))
               and not of_other_kind(r, sheet) for r in rows)


def find_begun(form: Form, sheet: Sheet, rows: list, texts: dict) -> int:
    """The one row that a stopped entry left half-typed: this payer, and nothing that the form does not say."""
    found = []
    for index, row in enumerate(rows):
        columns = [c for c in (*texts, *sheet.columns.values()) if row[c].value] + besides(row, sheet)
        if row[sheet.payer].value and not of_other_kind(row, sheet) and all(
                c in texts and (matches(c, texts[c], row[c].value) or c == sheet.payer and unnamed(row, sheet) and not amounts_of(row, sheet))
                for c in columns):
            found.append(index)
    if len(found) != 1:
        raise Stop(f"{len(found)} rows look like the one that was begun, expected one")
    return found[0]


def resume_at(form: Form, sheet: Sheet, rows: list, texts: dict, others: list) -> int:
    """The row where a stopped entry goes on. `others`: the texts of this form's other lines of the same kind, which
    are not taken for a half-typed one when they are complete."""
    def whole(row, other):
        try:
            check_row(row, sheet, other)
        except Stop:
            return False
        return True
    left = [i for i, row in enumerate(rows) if not any(whole(row, other) for other in others)]
    some = [rows[i] for i in left]
    place = (find_begun if names_payer(form, sheet, some) else find_place)(form, sheet, some, texts)
    return left[place] if place < len(left) else len(rows)


def matches(column: str, text: str, shown: str) -> bool:
    if "($ or %)" in column and not shown.strip().endswith("$"):
        return False  # without the sign it is a percentage
    if column in ("Payer", "Description"):
        return ein_check.company_key(text) == ein_check.company_key(shown)
    if re.fullmatch(r"\d\d/\d\d/\d\d(\d\d)?", text):
        return day(shown) == day(text)
    if re.fullmatch(r"-?\d+(\.\d+)?", text) and column != "State ID No.":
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
        elif column == sheet.payer and unnamed(now[place], sheet) and not cell.read_only:
            screen.type_payer_over(cell, text)
            report(f"  {column}: typed over UltraTax's own")
        elif cell.value or cell.read_only:
            raise Stop(f"{column} cannot be filled: it holds {cell.value!r}")
        else:
            screen.type_into(cell, text)
            report(f"  {column}: typed")
        typed[column] = text
        before, now = now, screen.rows()
        # Tab out of the last column opens a blank row, which UltraTax drops again on Done.
        opened = len(now) == len(before) + 1 and is_blank(now[-1], sheet)
        if len(now) != len(before) and not opened:
            raise Stop("the number of rows changed")
        _unchanged(rows, now, place)
        check_row(now[place], sheet, typed, texts if begun else {})


def check_row(row: dict, sheet: Sheet, texts: dict, also=()) -> None:
    """Raises Stop unless `row` shows `texts` and no amount besides, except in the columns `also`."""
    for column, text in texts.items():
        if column not in row or not matches(column, text, row[column].value):
            raise Stop(f"{column}: expected {text!r}, the cell shows {row[column].value if column in row else None!r}")
    filled = [c for c in sheet.columns.values() if c in row and row[c].value] + besides(row, sheet)
    more = [c for c in filled if c not in texts and c not in also]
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
        if not of_other_kind(row, sheet):
            found.append(index)
    if len(found) != 1:
        raise Stop(f"{len(found)} rows hold this form, expected one")
    return found[0]
