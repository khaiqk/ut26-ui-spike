"""Turn a form as the web portal sends it into the data the entry scripts read. No UltraTax in here.

Nothing is guessed. What the scripts need and the portal does not say goes to `missing`, what the scripts have no place
for to `unplaced`, and what is not typed but changes no figure to `left_out`. While something is missing or unplaced the
result has the key "unresolved", which every script refuses. A key of the portal that is not known here stops everything.
"""
import re
from dataclasses import dataclass, field

from spike import k1
from spike.entries import CONSOLIDATED, clean_amounts
from spike.interest import Stop


@dataclass(frozen=True)
class Gap:
    box: str
    text: str


@dataclass
class Converted:
    data: dict
    missing: list = field(default_factory=list)
    unplaced: list = field(default_factory=list)
    left_out: list = field(default_factory=list)


HEAD = {"form", "tsj", "corrected", "boxes", "states", "payer_name", "payer_tin", "account_number", "recipient_ssn",
        "recipient_name", "tax_year"}
KNOWN = {
    "W-2": {"form", "tsj", "corrected", "employer", "employee", "boxes", "states", "control_number", "tax_year"},
    "1099-INT": HEAD, "1099-DIV": HEAD, "1099-G": HEAD, "SSA-1099": HEAD | {"claim_number"},
    "1099-R": HEAD | {"locals", "payer_address", "payer_city", "payer_state", "payer_zip"},
    "1099 Consolidated": HEAD - {"boxes", "states"} | {"sections", "sales"},
    **dict.fromkeys(k1.KINDS, HEAD - {"states", "account_number"} | {"codes", "info", "final_k1", "payer_address", "payer_city",
                                                                      "payer_state", "payer_zip"})}
# What a person may add to a form, under the names the scripts use, and two that are only for this conversion.
ANSWERS = {"recipient", "foreign_income", "foreign", "passive_code", "niit_code", "partner_type", "farm", "details",
           "person_handles", "withheld_from", "basis", "at_risk", "qualified_tips", "person_name", "box_kinds", "country_code", "sales", "sales_state"}
K1_ANSWERS = ANSWERS | {"state"}
# Boxes with no field on the screen that are not needed on a Form 1040.
NOT_NEEDED = {"K-1 1065": {"4c": "the total of boxes 4a and 4b, which are typed", "6c": "dividend equivalents, which a Form 1040 does not report"}}
ADDRESS = {"address": "address", "city": "city", "state": "address_state", "zip": "zip"}
TICKS = {"statutory": "statutory", "retirement": "retirement", "third_party_sick": "sick_pay"}
STATE_LINE = {"state": "state", "state_id": "id", "wages": "wages", "withholding": "tax", "local_wages": "local_wages",
              "local_withholding": "local_tax", "locality": "locality"}
STATE_TAX = {"1099-INT": "17", "1099-DIV": "16", "1099-G": "11"}
FOREIGN_TAX = {"1099-INT": "6", "1099-DIV": "7"}
SALE = {"description": "desc", "proceeds": "proceeds", "cost": "cost", "wash_sale": "adjustment", "fed_wh": "withheld"}
DATES = {"date_acquired": "acquired", "date_sold": "sold"}  # MM/DD/YYYY; the first may be VARIOUS
SALE_KNOWN = {*SALE, *DATES, "market_discount", "state_wh", "category", "box_8949", "term"}
COVERED = {"A": True, "B": False, "D": True, "E": False}
SECTIONS = {"1099-INT": "int", "1099-DIV": "div"}


def convert(portal: dict, answers: dict = None) -> Converted:
    kind, answers = portal.get("form"), dict(answers or {})
    if kind not in KNOWN:
        raise Stop(f"no script for this form yet: {kind}")
    _only(portal, KNOWN[kind], kind)
    _only(answers, K1_ANSWERS if kind in k1.KINDS else ANSWERS, "answers")
    if "state" in answers and not re.fullmatch("[A-Z]{2}", str(answers["state"])):
        raise Stop("state: the two letters of the state, such as NC")
    if portal.get("corrected"):
        raise Stop("a corrected form replaces an earlier one: a person has to enter it")
    made = Converted({"form": CONSOLIDATED if kind == "1099 Consolidated" else kind, "year": portal["tax_year"]})
    recipient = portal.get("tsj") or answers.pop("recipient", None)
    if recipient:
        made.data["recipient"] = recipient
    else:
        made.missing.append(Gap("tsj", "whose form it is: T, S or J"))
    _person(portal, answers, made)
    if kind == "W-2":
        _w2(portal, made)
    elif kind in k1.KINDS:
        _k1(kind, portal, answers, made)
    else:
        if kind != "SSA-1099":
            made.data |= {"ein": portal["payer_tin"], "payer": portal["payer_name"]}
        if portal.get("account_number"):
            made.data["account"] = portal["account_number"]
        if kind == "1099-R":
            _r(portal, made)
        elif kind == "1099 Consolidated":
            _consolidated(portal, made, answers)
        else:
            _simple(kind, portal, made)
    made.data |= {k: v for k, v in answers.items() if k not in ("person_name", "box_kinds", "sales", "sales_state")}
    made.missing = [g for g in made.missing if g.box not in answers]
    if made.missing or made.unplaced:
        made.data["unresolved"] = [f"{g.box}: {g.text}" for g in made.missing + made.unplaced]
    return made


def _only(given: dict, known: set, where: str) -> None:
    if set(given) - known:
        raise Stop(f"{where}: nothing is agreed for {', '.join(sorted(set(given) - known))}")


def _number(value) -> str:
    """The amount as text. A box that holds anything else stops the form."""
    if isinstance(value, bool):
        raise Stop(f"a tick where an amount is expected: {value}")
    clean_amounts({"x": value})
    return str(value)


def _person(portal: dict, answers: dict, made: Converted) -> None:
    employee = portal.get("employee") or {}
    _only(employee, {"ssn", "first", "last", "address", "city", "state", "zip"}, "employee")
    digits = re.sub(r"\D", "", employee.get("ssn") or portal.get("recipient_ssn") or "")
    name = (" ".join(filter(None, (employee.get("first"), employee.get("last")))) or portal.get("recipient_name")
            or answers.get("person_name"))
    if len(digits) == 9:
        made.data["person"] = {"ssn_last4": digits[-4:]}  # the whole number stays in the portal's file
    else:
        made.missing.append(Gap("recipient_ssn", "a whole SSN to compare with the client"))
    if name:
        made.data.setdefault("person", {})["name"] = name
    else:
        made.missing.append(Gap("recipient_name", "the name of the recipient, to compare with the client"))
    if employee.get("address"):
        made.left_out.append(Gap("employee address", "UltraTax has the address of the client already"))


def _w2(portal: dict, made: Converted) -> None:
    employer, boxes = dict(portal["employer"]), dict(portal["boxes"])
    _only(employer, {"ein", "name", "address", "city", "state", "zip"}, "employer")
    made.data |= {"ein": employer.pop("ein"), "employer": employer}
    if portal.get("control_number"):
        made.data["control_number"] = portal["control_number"]
    twelve, ticks, fourteen = boxes.pop("12", None) or [], boxes.pop("13", None) or {}, boxes.pop("14", None) or []
    _only(ticks, set(TICKS), "box 13")
    made.data["boxes"] = {b: _number(v) for b, v in boxes.items() if v is not None}
    made.data["box12"] = [_renamed(r, {"code": "code", "amount": "amount"}, "box 12") for r in twelve]
    made.data["box13"] = [TICKS[k] for k, on in ticks.items() if on]
    made.data["box14"] = [_renamed(r, {"desc": "description", "amount": "amount"}, "box 14") for r in fourteen]
    made.data["states"] = [_renamed(r, STATE_LINE, "states") for r in portal.get("states") or []]


def _renamed(row: dict, names: dict, where: str) -> dict:
    _only(row, set(names), where)
    return {names[k]: v if isinstance(v, str) else _number(v) for k, v in row.items() if v is not None}


def _taken_apart(kind: str, given: dict, made: Converted, where="") -> tuple:
    """(boxes with an amount, what the other boxes of a 1099-INT, 1099-DIV or 1099-G say)."""
    boxes, said = {k: v for k, v in given.items() if v not in (None, "", False)}, {}
    words = {"1099-INT": {"7": "foreign_country", "14": "cusip", "fatca": "fatca"},
             "1099-DIV": {"8": "foreign_country", "11": "fatca"},
             "1099-G": {"3": "tax_year", "8": "trade_or_business"}}.get(kind, {})
    for box, key in words.items():
        if box in boxes:
            said[key] = boxes.pop(box)
    if "tax_year" in said:
        if not re.fullmatch(r"\d{4}", str(said["tax_year"])):
            raise Stop("box 3 of a 1099-G is not a year")
        said["tax_year"] = int(said["tax_year"])
    boxes = {b: _number(v) for b, v in boxes.items()}
    if clean_amounts({"x": boxes.get(FOREIGN_TAX.get(kind))}):
        made.missing.append(Gap("foreign_income", f"{where}box {FOREIGN_TAX[kind]}: how much of the income is foreign"))
    return boxes, said


def _simple(kind: str, portal: dict, made: Converted) -> None:
    boxes, said = _taken_apart(kind, portal["boxes"], made)
    made.data |= said
    if "7" in boxes and kind == "1099-G" or "9" in boxes and kind == "1099-G":
        made.missing.append(Gap("farm", "boxes 7 and 9: which farm of the client"))
    states = [dict(line) for line in portal.get("states") or []]
    for line in states:
        _only(line, {"state", "state_id", "withholding"}, "states")
        if kind == "1099-G" and line.pop("state_id", None):
            made.left_out.append(Gap("state_id", "the statements of a 1099-G have no column for the state ID number"))
    if len(states) == 1:
        line = states[0]
        made.data |= {k: line[k] for k in ("state", "state_id") if line.get(k)}
        if line.get("withholding") is not None:
            if kind not in STATE_TAX:
                raise Stop(f"a {kind} with state tax in this shape is not known")
            boxes[STATE_TAX[kind]] = _number(line["withholding"])
    elif states and kind in ("1099-INT", "1099-DIV"):
        first, *more = _state_lines(states)
        made.data |= {k: first[k] for k in ("state", "state_id") if first.get(k)} | {"more_states": more}
        if first.get("tax"):
            boxes[STATE_TAX[kind]] = first["tax"]
    elif states:
        made.unplaced.append(Gap("states", f"{len(states)} state lines: a row of the statement takes one"))
    if portal.get("claim_number"):
        made.left_out.append(Gap("claim_number", "the claim number has no field in the script"))
    made.data["boxes"] = boxes


def _state_lines(lines: list) -> list:
    for line in lines:
        _only(line, {"state", "state_id", "withholding"}, "states")
    return [{"tax" if k == "withholding" else k: _number(v) if k == "withholding" else v for k, v in line.items()
             if v not in (None, "")} for line in lines]


def _r(portal: dict, made: Converted) -> None:
    boxes, ticks = {b: v for b, v in portal["boxes"].items() if v not in (None, "")}, []
    for name, tick in (("2b_not_determined", "not_determined"), ("2b_total_distribution", "total_distribution"),
                       ("ira_sep_simple", "ira_sep_simple"), ("12_fatca", "fatca")):
        ticks += [tick] if boxes.pop(name, False) else []
    made.data |= {"ticks": ticks} | {k: str(boxes.pop(b)) for b, k in (("7", "code"), ("11", "roth_year"), ("13", "payment_date")) if b in boxes}
    if "code" not in made.data:
        made.missing.append(Gap("7", "the distribution code"))
    made.data["boxes"] = {b: _number(v) for b, v in boxes.items()}
    made.data["states"] = [_renamed(r, {"state": "state", "state_id": "id", "withholding": "tax", "distribution": "distribution"},
                                    "states") for r in portal.get("states") or []]
    made.data["locals"] = [_renamed(r, {"withholding": "tax", "locality": "locality", "distribution": "distribution"}, "locals")
                           for r in portal.get("locals") or []]
    made.data |= {new: portal[old] for old, new in (("payer_address", "address"), ("payer_city", "city"),
                                                     ("payer_state", "address_state"), ("payer_zip", "zip")) if portal.get(old)}


def _consolidated(portal: dict, made: Converted, answers: dict) -> None:
    sections, countries, foreign = portal.get("sections") or {}, set(), []
    _only(sections, set(SECTIONS), "sections")
    for kind, section in sections.items():
        _only(section, {"boxes", "states"}, kind)
        made.data[SECTIONS[kind]], said = _taken_apart(kind, section["boxes"], made, kind + " ")
        countries |= {said["foreign_country"]} if said.get("foreign_country") else set()
        if said.get("cusip"):
            made.left_out.append(Gap(f"{kind} 14", "the CUSIP number is not typed"))
        if said.get("fatca"):
            made.data["fatca"] = True
        if section.get("states"):
            made.data[SECTIONS[kind] + "_states"] = _state_lines(section["states"])
    if len(countries) == 1:
        made.data["foreign_country"] = countries.pop()
    elif countries:
        made.unplaced.append(Gap("foreign_country", "two countries"))
    said, sales = answers.get("sales") or {}, portal.get("sales") or []
    if set(said) - {str(n) for n in range(1, len(sales) + 1)}:
        raise Stop("answers about a sale that is not on the form")
    by_hand = {str(b).strip().lower() for b in answers.pop("person_handles", None) or ()}
    if by_hand - {"market_discount"}:
        raise Stop("person_handles: only market_discount can be left to a person here")
    made.data["sales"] = [_sale(n, _with_answers(n, sale, said.get(str(n)) or {}), made, answers.get("sales_state"), by_hand)
                          for n, sale in enumerate(sales, 1)]


def _with_answers(number: int, sale: dict, said: dict) -> dict:
    """The sale with what a person says about it. That can add to the form, but not change it."""
    _only(said, {*DATES, "box_8949", "term"}, f"answers for sale {number}")
    if any(sale.get(k) not in (None, "", v) for k, v in said.items()):
        raise Stop(f"sale {number}: an answer differs from the form")
    return {**sale, **said}


def _sale(number: int, sale: dict, made: Converted, state=None, by_hand=()) -> dict:
    _only(sale, SALE_KNOWN, f"sale {number}")
    where = f"sale {number}"
    row = {new: sale[old] if old == "description" else _number(sale[old]) for old, new in SALE.items() if sale.get(old) is not None}
    if clean_amounts({"x": sale.get("wash_sale")}):
        row["code"] = "W"  # the code of Form 8949 for a disallowed loss of a wash sale
    if sale.get("box_8949") in COVERED:
        row["covered"] = COVERED[sale["box_8949"]]
    else:
        made.missing.append(Gap(f"{where} box_8949", "the box of Form 8949 (whether the basis was reported)"))
    if str(sale.get("term")) in ("1", "2"):
        row["term"] = {"1": "S", "2": "L"}[str(sale["term"])]
    else:
        made.missing.append(Gap(f"{where} term", "short-term or long-term"))
    row |= {new: str(sale[old]) for old, new in DATES.items() if sale.get(old)}
    if not {*DATES.values()} <= set(row):
        made.missing.append(Gap(f"{where} dates", "the dates of purchase and sale, or that it is a total of several sales"))
    if clean_amounts({"x": sale.get("market_discount")}):
        text = "accrued market discount (box 1f): a person has to work out how much of it is interest"
        if "market_discount" in by_hand:
            made.left_out.append(Gap(f"{where} market_discount", f"not typed, {text}"))
        else:
            made.unplaced.append(Gap(f"{where} market_discount", text))
    if clean_amounts({"x": sale.get("state_wh")}):
        row["state_tax"] = _number(sale["state_wh"])
        if state:
            row["state"] = state
        else:
            made.missing.append(Gap("sales_state", "to which state the tax of the sales went"))
    return row


def _k1(kind: str, portal: dict, answers: dict, made: Converted) -> None:
    by_hand = {str(b).strip().lower() for b in answers.get("person_handles") or ()}  # the script says that they are not typed
    boxes = {b: _number(v) for b, v in portal["boxes"].items() if v is not None}
    for box, text in (portal.get("codes") or {}).items():
        for letter, amount in _codes(box, text):
            name = f"{box}{letter}"
            name = (answers.get("box_kinds") or {}).get(name, name)
            if name in boxes:
                raise Stop(f"box {name} twice")
            boxes[name] = amount
            kinds = [k for k in (*k1.BOXES[kind], *k1.LINES[kind]) if k.startswith(name + " ")]
            if kinds and name not in k1.BOXES[kind] and name not in by_hand:
                made.missing.append(Gap(f"box {name}", f"which kind: {', '.join(k[len(name) + 1:] for k in kinds)}"))
    for box in [b for b in boxes if b in NOT_NEEDED.get(kind, {})]:
        made.left_out.append(Gap(f"box {box}", f"not typed: {NOT_NEEDED[kind][box]}"))
        del boxes[box]
    boxes = {b: v for b, v in boxes.items() if b not in by_hand}
    made.data |= {"ein": portal["payer_tin"], "name": portal["payer_name"], "boxes": boxes}
    if portal.get("final_k1"):
        made.data["final"] = True
    for key, text in (("passive_code", "whether the activity is passive (1 to 4)"),
                      ("niit_code", "whether it counts for the net investment income tax (1 or 2)"),
                      ("state", "to which state this K-1 belongs, which can differ from the state of the address")):
        made.missing.append(Gap(key, text))
    if kind == "K-1 1065":
        made.missing.append(Gap("partner_type", "general (1) or limited (2) partner"))
    if clean_amounts({"x": boxes.get(k1.FOREIGN_BOX[kind][0])}):
        made.missing.append(Gap("foreign", f"box {k1.FOREIGN_BOX[kind][0]}: country, category, date and gross foreign income"))
    _entity_address(kind, portal, made)


def _entity_address(kind: str, portal: dict, made: Converted) -> None:
    """The address of the entity is typed when it is complete, and else only reported: UltraTax does not ask for it.
    On a K-1 1041 that is the address of the fiduciary."""
    info = portal.get("info") or {}
    sources = [(portal, "payer_")] + ([(info, "fiduciary_")] if kind == "K-1 1041" else [])
    given, start = next(((g, s) for g, s in sources if any(g.get(s + part) for part in ADDRESS)), sources[0])
    lacks = [part for part in ADDRESS if not given.get(start + part)]  # never pieced together from two addresses
    if lacks:
        made.left_out.append(Gap("entity address", f"not typed: the form does not have its {', '.join(lacks)}"))
    else:
        made.data |= {name: str(given[start + part]) for part, name in ADDRESS.items()}
    for key in info:
        if key.startswith("beneficiary"):
            made.left_out.append(Gap(key, "not typed: UltraTax has the client's own address"))
        elif not (start == "fiduciary_" and key.removeprefix(start) in ADDRESS):
            made.left_out.append(Gap(key, "not typed"))


def _codes(box: str, text: str) -> list:
    found = []
    for part in filter(None, (p.strip() for p in str(text).split(";"))):
        fits = re.fullmatch(r"([A-Za-z]{1,2})\s+(\(?-?[\d,]+(?:\.\d+)?\)?)", part)
        if not fits:
            raise Stop(f"box {box}: {part!r} is not a code and an amount")
        found.append((fits[1].lower(), fits[2]))
    return found
