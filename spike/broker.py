"""Enter a consolidated 1099 as one unit of the screen Broker: its head, and the statements of interest, dividends
and sales. No UltraTax in here. The rows are typed and compared by payers.py, the fields of the head by screens.py.

Every sale is typed as its own row. Totals per term (code X of the column 8949 Box, Schedule D line 1a or 8a) are typed
only where the data says so under "totals": for sales with their basis reported and without adjustments.
"""
import re
from dataclasses import replace
from datetime import datetime

from spike import ein as ein_check
from spike import payers
from spike.entries import CONSOLIDATED, Form, clean_amounts
from spike.interest import Stop, amount_text
from spike.screens import Layout, compare
from spike.w2 import TEXT, Entry

TSJ, EIN, NAME, ACCOUNT, MARGIN, COUNTRY = 20004, 20000, 20001, 20002, 20029, 20018
LAYOUT = Layout(name="Broker", folder="Income", tab="Broker", top="General Info",
                # Tab passes by what is filled, and UltraTax fills in the name of a payer whose EIN it knows. The
                # first field below the head, 20008, is reached in any case.
                beside={ACCOUNT: {TSJ: (758, -39), NAME: (0, -40)}, NAME: {TSJ: (758, 0)}, EIN: {NAME: (261, 41)},
                        20008: {EIN: (-1029, -242), NAME: (-768, -201), ACCOUNT: (-768, -161), TSJ: (-10, -200)}},
                ignore=(20003, 20010, 20011, 20012, 20013, 20014, 20015, 20021, 20022,
                        20019))  # unit number, totals, and the name of the country, which UltraTax fills in
TOTALS = LAYOUT.ignore[1:-1]
SHEETS = {
    "int": replace(payers.SHEETS["1099-INT"], field=20010, screen="Broker", person=""),
    "div": replace(payers.SHEETS["1099-DIV"], field=20011, screen="Broker", person=""),
    "sales": payers.Sheet(20021, {"1d": "Sales Price", "1e": "Cost/ Basis", "1g": "Adj to G/L", "4": "Fed W/H",
                                  "16": "State W/H"}, ("AMT Cost If Diff", "AMT Adj G/L If Diff"), "Broker", "Desc", "", ""),
    "int state": replace(payers.SHEETS["1099-INT state"], field=20010, screen="Broker", person=""),
    "div state": replace(payers.SHEETS["1099-DIV state"], field=20011, screen="Broker", person=""),
}
# With the columns for foreign income, which are hidden at first.
SHEETS |= {f"{part} foreign": replace(sheet, field=SHEETS[part].field, screen="Broker", person="") for part, sheet in
           (("int", payers.with_foreign("1099-INT")), ("div", payers.with_foreign("1099-DIV")))}
SHEETS["int premium"] = replace(payers.SHEETS["premium"], field=SHEETS["int"].field, screen="Broker", person="")
# Boxes 3, 9 and 10 of the 1099-DIV: a statement that has a button and no field, so 0.
SHEETS["distributions"] = replace(payers.SHEETS["distributions"], screen="Broker", person="")
# Tab passes by the field of a statement once it shows a total: (anchor, way from its middle), at 125% scaling.
BESIDE = {"int": (20009, (-100, 201)), "div": (20009, (-1081, 322)), "sales": (20024, (-112, -201))}
BESIDE |= {f"{part} foreign": BESIDE[part] for part in ("int", "div")} | {"int premium": BESIDE["int"]}
BESIDE |= {f"{part} state": BESIDE[part] for part in ("int", "div")}
TERM, GAIN, FORCE = "1=S,2=L 3=28%", "Gain -Loss", "Force"
LENGTH = {"S": "1", "L": "2"}
VARIOUS = "Various"
# (digital asset, basis reported to the IRS)
BASIS = {(False, True): "A/D", (False, False): "B/E", (True, True): "G/J", (True, False): "H/K"}
SALE = {"desc", "symbol", "quantity", "acquired", "sold", "proceeds", "cost", "adjustment", "code", "covered", "term",
        "withheld", "digital", "state", "state_tax"}
TOTAL = {"term", "proceeds", "cost", "count"}
KNOWN = {"form", "year", "recipient", "ein", "payer", "account", "int", "div", "sales", "totals", "margin_interest", "note",
         "corrected", "person", "foreign_income", "foreign_country", "country_code", "fatca", "int_states", "div_states"}


def load(data: dict, client: str) -> tuple:
    """(Form, entries of the head, {part: list of rows, each column -> text}, findings). Refuses what it cannot place."""
    unknown = set(data) - KNOWN
    if data.get("form") != CONSOLIDATED or unknown:
        raise Stop(f"nothing is agreed for: {', '.join(sorted(unknown)) or data.get('form')}")
    if data.get("corrected"):
        raise Stop("a corrected form replaces an earlier one: a person has to enter it")
    if data["recipient"] not in ("T", "S", "J"):
        raise Stop("the recipient has to be T, S or J")
    parts, findings, amounts = {}, [], {}
    for part, kind in (("int", "1099-INT"), ("div", "1099-DIV")):
        if data.get(part):
            one = {k: data[k] for k in ("year", "recipient", "ein", "payer")} | {"form": kind, "boxes": data[part]}
            said = data.get("foreign_income") or {}
            if not isinstance(said, dict) or set(said) - {p for p in ("int", "div") if data.get(p)}:
                raise Stop("foreign_income has to say for int and div apart how much is foreign")
            one |= {k: v for k, v in (("foreign_income", said.get(part)), ("foreign_country", data.get("foreign_country"))) if v}
            states = [dict(line) for line in data.get(f"{part}_states") or ()]
            if states:  # the first one stands on the line of the income, every other on a line of its own
                first = states.pop(0)
                tax = {payers.STATE_BOX[kind]: first["tax"]} if first.get("tax") else {}
                one |= {k: first[k] for k in ("state", "state_id") if first.get(k)} | {"boxes": {**data[part], **tax}}
            more = payers.state_lines({**one, "more_states": states})
            foreign = " foreign" if payers.sheet_of(one).foreign else ""
            rest, premium = payers.without_premium(one)
            rest, record = payers.without_distributions(rest)
            if clean_amounts(rest["boxes"]) or not record:
                parts[part + foreign] = [payers.load(rest, client, SHEETS[part + foreign])[2]]
            if premium:
                parts["int premium"] = [{c: t for c, t in premium.items() if c != payers.SHEETS["premium"].person}]
            if record:
                parts["distributions"] = [{c: t for c, t in record.items() if c != payers.SHEETS["distributions"].person}]
            if more:
                person = payers.SHEETS[f"{kind} state"].person
                parts[f"{part} state"] = [{c: t for c, t in texts.items() if c != person} for texts in more]
            findings += payers.check_boxes({**one, "more_states": states, "country_code": data.get("country_code")})
            amounts.update({f"{part} {box}": value for box, value in one["boxes"].items()})
            amounts.update({f"{part} state {n}": line.get("tax") or 0 for n, line in enumerate(states, 2)})
        elif data.get(f"{part}_states"):
            raise Stop(f"state tax without the boxes of the {kind}")
    sales, totals = data.get("sales") or [], data.get("totals") or []
    if sales or totals:
        parts["sales"] = [_sale(sale, data["year"]) for sale in sales] + _totals(totals)
        for column in ("proceeds", "cost", "adjustment", "withheld", "state_tax"):
            amounts[f"sales {column}"] = str(sum(clean_amounts({"x": s.get(column) or 0}).get("x", 0)
                                                 for s in sales + totals) / 100)
        findings.append(ein_check.Finding(ein_check.REVIEW, "sales", f"{len(sales)} sales, each as a row of its own"))
        if any(FORCE in row for row in parts["sales"]):
            findings.append(ein_check.Finding(ein_check.REVIEW, "force", "sales without a purchase date have their term in the "
                                              "column Force: look whether they stand on the right side of Schedule D"))
        if totals:
            findings.append(ein_check.Finding(ein_check.REVIEW, "totals", f"{sum(t['count'] for t in totals)} sales are typed "
                                              "as totals: only right if the broker reported their basis and no adjustment"))
    if not parts:
        raise Stop("a consolidated 1099 without interest, dividends and sales")
    if data.get("fatca"):
        findings.append(ein_check.Finding(ein_check.REVIEW, "fatca", "the FATCA mark is not typed"))
    margin = clean_amounts({"x": data.get("margin_interest") or 0}).get("x", 0)
    if margin < 0:
        raise Stop("a negative amount: a person has to look at this form")
    if margin:
        amounts["margin interest"] = data["margin_interest"]
    form = Form(client=client, year=data["year"], form=CONSOLIDATED, ein=data["ein"], recipient=data["recipient"],
                amounts=amounts, account=data.get("account", ""), name=data["payer"])
    head = [Entry(TSJ, "T, S, J", "text", data["recipient"]), Entry(EIN, "EIN", "ein", ein_check.normalize(data["ein"]) or ""),
            Entry(NAME, "Payer's Name", "text", data["payer"].strip()),
            Entry(ACCOUNT, "Account number", "text", data.get("account", "").strip()),
            Entry(COUNTRY, "Country", "text", data.get("country_code") or ""),
            Entry(MARGIN, "Margin interest", "amount", amount_text(margin) if margin >= 50 else "")]
    head = {e.field: e for e in head if e.text}
    if COUNTRY in head and not re.fullmatch("[A-Z]{2}", head[COUNTRY].text):
        raise Stop("country_code: the two letters of the country")
    if EIN not in head or NAME not in head or any(not TEXT.fullmatch(e.text) for e in head.values()):
        raise Stop("the EIN or name is missing, or holds a character that is not typed")
    return form, head, parts, findings


def _day(text: str) -> datetime:
    try:
        return datetime.strptime(text, "%m/%d/%Y")
    except (TypeError, ValueError):
        raise Stop(f"a date of a sale is not like 01/31/2026: {text!r}") from None


def _sale(sale: dict, year: int) -> dict:
    if set(sale) - SALE or not isinstance(sale.get("covered"), bool):
        raise Stop(f"a sale with {', '.join(sorted(set(sale) - SALE)) or 'no word on whether its basis was reported'}")
    if sale.get("term") not in LENGTH or not isinstance(sale.get("digital", False), bool):
        raise Stop("a sale needs its term, S or L, and digital can only be true or false")
    sold, various = _day(sale.get("sold")), str(sale.get("acquired")).strip().casefold() == "various"
    acquired = None if various else _day(sale.get("acquired"))
    if acquired and acquired.year < 1970:
        raise Stop("a purchase before 1970: two digits for the year would not be certain")
    if sold.year != year or acquired and acquired > sold:
        raise Stop("a sale outside the year of the form, or before the purchase")
    if acquired and sale["term"] != term(acquired, sold):
        raise Stop("the dates of a sale do not agree with the term the broker reported")
    cents = clean_amounts({"1d": sale["proceeds"], "1e": sale["cost"], "1g": sale.get("adjustment") or 0,
                           "4": sale.get("withheld") or 0, "16": sale.get("state_tax") or 0})
    if cents.get("16") and not re.fullmatch("[A-Z]{2}", str(sale.get("state"))):
        raise Stop("the state tax of a sale needs its state, as two letters")
    if any(v < 0 for v in cents.values()):
        raise Stop("a negative amount in a sale: a person has to look at it")
    if bool(cents.get("1g")) != bool(sale.get("code")):
        raise Stop("an adjustment to a gain needs its code, and a code its adjustment")
    columns = SHEETS["sales"].columns
    texts = {"8949 Box": BASIS[sale.get("digital", False), sale["covered"]], "Type": "N", "Quantity Sold": str(sale.get("quantity") or ""),
             "Stock/Other Symbol": sale.get("symbol") or "", "Desc": (sale.get("desc") or "").strip(),
             # the cells take two digits for the year
             "Date Acq'd": VARIOUS if various else acquired.strftime("%m/%d/%y"), "Date Sold": sold.strftime("%m/%d/%y")}
    texts |= {FORCE: LENGTH[sale["term"]]} if various else {}  # without a date nothing else gives the term
    texts |= {columns[b]: amount_text(cents[b]) for b in ("1d", "1e", "1g") if cents.get(b, 0) >= 50}
    texts |= {"Adj Code": sale["code"]} if columns["1g"] in texts else {}
    texts |= {columns["4"]: amount_text(cents["4"])} if cents.get("4", 0) >= 50 else {}
    texts |= {columns["16"]: amount_text(cents["16"]), "State": sale["state"]} if cents.get("16", 0) >= 50 else {}
    if not texts["Desc"]:
        raise Stop("a sale without a description")
    texts = {c: t for c, t in texts.items() if t}
    if any(not TEXT.fullmatch(t) for t in texts.values()):
        raise Stop("a sale holds a character that is not typed")
    return texts


def _totals(totals: list) -> list:
    """One row per term. Anything with an adjustment or without a reported basis has to be listed sale by sale."""
    rows, columns = [], SHEETS["sales"].columns
    for total in totals:
        if set(total) != TOTAL or total["term"] not in LENGTH or type(total["count"]) is not int or total["count"] < 1:
            raise Stop("totals need term, proceeds, cost and count, and nothing else")
        cents = clean_amounts({"1d": total["proceeds"], "1e": total["cost"]})
        if any(v < 0 for v in cents.values()) or cents.get("1d", 0) < 50:
            raise Stop("totals without proceeds, or negative: a person has to look at it")
        rows.append({"8949 Box": "X", "Type": "N", "Desc": f"{total['count']} SALES {'SHORT' if total['term'] == 'S' else 'LONG'} TERM",
                     "Date Acq'd": VARIOUS, "Date Sold": VARIOUS, FORCE: LENGTH[total["term"]]}
                    | {columns[b]: amount_text(cents[b]) for b in ("1d", "1e") if cents.get(b, 0) >= 50})
    if len({row[FORCE] for row in rows}) != len(rows):
        raise Stop("two totals of the same term")
    return rows


def term(acquired: datetime, sold: datetime) -> str:
    """S up to one year, L for more: the day after the purchase counts as the first."""
    try:
        anniversary = acquired.replace(year=acquired.year + 1)
    except ValueError:  # 29 February
        anniversary = datetime(acquired.year + 1, 2, 28)
    return "L" if sold > anniversary else "S"


def check_worked_out(row: dict, texts: dict) -> None:
    """Compare what UltraTax worked out for a sale, which nobody typed, with the same figures from the form."""
    number = lambda column: int(texts.get(column) or 0)  # noqa: E731
    gain = number("Sales Price") - number("Cost/ Basis") + number("Adj to G/L")
    shown = clean_amounts({"x": row[GAIN].value or 0}).get("x", 0)
    if shown != gain * 100:
        raise Stop(f"{texts['Desc']}: UltraTax works out a gain of {row[GAIN].value!r}, the form gives {gain}")
    if FORCE in texts:  # with "Various" UltraTax goes on showing 1 here; Force was compared with the row
        return
    length = LENGTH[term(*(payers.day(texts[c]) for c in ("Date Acq'd", "Date Sold")))]
    if row[TERM].value != length:
        raise Stop(f"{texts['Desc']}: UltraTax shows term {row[TERM].value!r}, the dates give {length}")


def match_rows(sheet, rows: list, wanted: list) -> tuple:
    """(index of the row for each of `wanted` or None, indexes of rows that are none of them). Two equal sales are
    two rows. The record of distributions keeps those of earlier years, which do not count."""
    def ours(row):
        return (not payers.is_blank(row, sheet) and not payers.of_other_kind(row, sheet)
                and not (sheet.year and row[sheet.year].value not in ("", wanted[0][sheet.year])))
    free, found = [i for i, r in enumerate(rows) if ours(r)], []
    for texts in wanted:
        for index in free:
            try:
                payers.check_row(rows[index], sheet, texts)
            except Stop:
                continue
            found.append(index)
            free.remove(index)
            break
        else:
            found.append(None)
    return found, free


def enter_part(screen, part: str, wanted: list, form: Form, report=print, begun=False, sheet=None) -> None:
    """Type the rows of one open statement that are not there yet, one after the other."""
    sheet = sheet or SHEETS[part]
    found, other = match_rows(sheet, screen.all_rows(), wanted)
    for number, texts in enumerate(wanted):
        if found[number] is not None:
            report(f"  {part} {number + 1}: already there")
            continue
        rows, half = screen.all_rows(), False
        if other:
            if begun and len(other) == 1:
                place, half = payers.find_begun(form, sheet, rows, texts), True
                if place != other[0]:
                    raise Stop(f"{part}: the half-typed row was not found")
            elif part != "sales":
                place = payers.find_place(form, sheet, rows, texts)  # last year's row, or none
                if place != other[0] or len(other) > 1:
                    raise Stop(f"{part}: the statement holds rows that are not on this form")
            else:
                raise Stop("sales: the statement holds rows that are not on this form")
        else:
            place = next((i for i, r in enumerate(rows) if payers.is_blank(r, sheet)), len(rows))
        other = []
        payers.enter(screen, sheet, rows, place, texts, lambda _: None, begun=half)
        report(f"  {part} {number + 1}: typed")


def verify_part(screen, part: str, wanted: list, report=print, sheet=None) -> None:
    sheet, rows = sheet or SHEETS[part], screen.all_rows()
    found, other = match_rows(sheet, rows, wanted)
    if None in found or other:
        raise Stop(f"{part}: {found.count(None)} rows of the form are not in the statement, {len(other)} are not on the form")
    if part == "sales":
        for index, texts in zip(found, wanted):
            check_worked_out(rows[index], texts)
    report(f"  {part}: {len(found)} row(s) read back" + (", gains and terms as on the form" if part == "sales" else ""))


def find_unit(units: list, head: dict) -> tuple:
    """(place of the unit to fill in or None for a new one, findings). `units`: field -> value of each unit."""
    findings, blank, carried = [], [], []
    for place, values in enumerate(units):
        if not any(v for f, v in values.items() if f != 20003):
            blank.append(place)
            continue
        same = ein_check.normalize(values.get(EIN, "")) == head[EIN].text
        account = lambda text: re.sub(r"\W", "", text or "").casefold()  # noqa: E731
        ours, theirs = account(head[ACCOUNT].text if ACCOUNT in head else ""), account(values.get(ACCOUNT))
        if not same and ein_check.normalize(values.get(EIN, "")) is not None:
            continue
        if not same:
            findings.append(ein_check.Finding(ein_check.STOP, "no-ein", f"unit {place + 1} has no EIN: a person has to look"))
        elif ours and theirs and ours != theirs:
            findings.append(ein_check.Finding(ein_check.REVIEW, "same-broker", f"unit {place + 1} is another account there"))
        elif any(values.get(f) for f in TOTALS) or MARGIN not in head and values.get(MARGIN):
            findings.append(ein_check.Finding(ein_check.STOP, "in-ultratax", f"unit {place + 1} is this account, with amounts"))
        elif compare(LAYOUT, head, values)[1]:
            findings.append(ein_check.Finding(ein_check.STOP, "differs", f"unit {place + 1} is this account, but: "
                                              + "; ".join(compare(LAYOUT, head, values)[1])))
        else:
            carried.append(place)
    if len(carried) > 1:
        raise Stop("several units of this account have no amounts: a person has to choose")
    return (carried or blank or [None])[0], findings
