"""Enter a Schedule K-1 of Form 1065, 1120S or 1041: one unit of the folder, spread over several input screens.

No UltraTax in here. What is on each screen is typed and compared by screens.py. Losses are typed with a minus sign.
Whether the activity is passive and whether it counts for the net investment income tax is not on a K-1: a person has
to put both into the data, and the basis and the at-risk amount if they are to be entered.
Some boxes are lines of a statement instead of fields: PARTS and LINES.
"""
from dataclasses import dataclass, field, replace

from spike import ein as ein_check
from spike import payers
from spike.entries import Form, clean_amounts
from spike.interest import Stop, amount_text
from spike.screens import Layout, compare
from spike.w2 import TEXT, Entry

UNIT = 20000


@dataclass(frozen=True)
class Part:
    """A statement on one of the screens. Tab passes by its field once it shows a total: then it is clicked from
    `anchor`, `way` pixels from its middle at 125% scaling. One without a field is a button, known by its label."""
    page: int
    sheet: payers.Sheet
    anchor: int = 0
    way: tuple = ()
    button: str = ""


@dataclass(frozen=True)
class Kind:
    """One folder. A place is (number of the page, field)."""
    folder: str
    pages: tuple     # the layouts, the head of the unit first
    head: dict       # what the head is made of -> field on the first page
    passive: tuple   # place of the passive activity code
    niit: tuple      # place of the code for the net investment income tax
    qbi_page: int
    qbi: dict        # figure of the section 199A statement -> field
    sstb: int        # field on the same page
    reit: tuple      # place of the section 199A REIT dividends
    parts: dict = field(default_factory=dict)  # name -> Part
    common: int = 0  # so many pages are read before a unit is filled in; the others only if the form needs them

    @property
    def telling(self) -> tuple:
        """The fields that tell units apart."""
        return self.head["ein"], self.head["person"]


def _page(folder, name, top, **more):
    return Layout(name=name, folder=folder, tab=name, top=top, **({"ignore": (UNIT,)} | more))


# From the unit number, on which the first screen opens, to the fields of the head. Tab passes by them once filled.
_PASS_HEAD = {20001: (-7, 40), 20002: (-885, 40), 20007: (-625, 81), 20013: (-17, 81), 20015: (-7, 242), 20016: (4, 282),
              20020: (-333, 524), 20021: (-490, 565), 20022: (-247, 565), 20023: (-72, 565)}
_TRUST_HEAD = {20001: (-7, 40), 20002: (-988, 40), 20003: (-728, 81), 20004: (-17, 81), 20006: (-332, 201),
               20007: (-489, 242), 20008: (-247, 242), 20009: (-72, 242), 20017: (-7, 484), 20021: (4, 605)}
_COUNTRY = {20019: {20020: (317, 0)}}  # UltraTax fills in the name after the code, and Tab then passes it by
_P, _T = "K1 1065, 1120S", "K1 1041"


def _sheet(number, payer, columns, *others):
    return payers.Sheet(number, columns, others, payer=payer, person="", state_id="", state="")


_INTEREST = _sheet(20026, "Payer", {"interest": "Interest Income", "exempt": "Tax Exempt Amount"},
                   "AMT Int Income (PAB)", "US Ob ($ or %)", "In-State Muni ($ or %)", "In-State Source %")
_CREDITS = _sheet(0, "Credit Form", {"amount": "Amount"})  # UltraTax fills in the description of the credit
_RECAPTURE = _sheet(20013, "Type Code", {"amount": "Amount"})  # and that of the recapture

PASS = Kind(_P, (
    _page(_P, "K1", "General Info",
          beside={UNIT: _PASS_HEAD, 20032: {20031: (444, -80)}, 20033: {20031: (89, -80)}}),
    _page(_P, "K1-2", "Activity Info", beside={UNIT: {20007: (-7, 242), 20009: (-7, 323)}}),
    _page(_P, "K1-3", "Deductions"), _page(_P, "K1-4", "SE Earnings"), _page(_P, "K1-5", "AMT"),
    _page(_P, "K1-6", "Other Info"), _page(_P, "K1QBI", "QBI Info", ignore=(UNIT, 20001, 20002)),
    _page(_P, "K1-7", "QBID"), _page(_P, "1116", "General Info", beside=_COUNTRY), _page(_P, "PBasis1", "Increases"),
    _page(_P, "SBasis1", "Stock Basis"), _page(_P, "6198", "At-Risk")),
    {"person": 20001, "ein": 20002, "name": 20007, "state": 20013, "entity": 20015, "final": 20016, "address": 20020,
     "city": 20021, "address_state": 20022, "zip": 20023, "partner_type": 20031},
    passive=(1, 20007), niit=(1, 20009), qbi_page=6,
    qbi={"ordinary": 20009, "rental": 20010, "other_rental": 20011, "royalty": 20012, "section_1231": 20013,
         "section_179": 20016, "w2_wages": 20019, "ubia": 20020}, sstb=20008, reit=(7, 20006), parts={
        "interest": Part(1, _INTEREST, 20027, (0, -40)),
        "other income": Part(1, _sheet(20064, "Description", {"amount": "Amount"}), 20066, (10, -40)),
        "other deductions": Part(2, _sheet(20074, "Description", {"amount": "Amount"}, "Type Code"), 20072, (10, 40)),
        "credits": Part(3, _CREDITS, button="Credits"),
        "recapture": Part(5, _RECAPTURE, 20012, (0, 81))}, common=8)
_, ACTIVITY, DEDUCT, SELF, BASIS, OTHER, QBI, REIT, FOREIGN, PARTNER, SHAREHOLDER, AT_RISK = range(12)

TRUST = Kind(_T, (
    _page(_T, "K1T", "General Info", beside={UNIT: _TRUST_HEAD, 20002: {  # it opens on the EIN while that is blank
        f: (x + 988, y - 40) for f, (x, y) in _TRUST_HEAD.items() if f != 20002}}),
    *(_page(_T, name, top, ignore=(UNIT, 20001, 20002))  # shown there again, grey: person and name
      for name, top in (("K1T-2", "Deducts/Pref"), ("K1T-3", "Credits"), ("K1TQBI", "QBI"))),
    _page(_T, "1116", "General Info", beside=_COUNTRY)),
    {"person": 20001, "ein": 20002, "name": 20003, "state": 20004, "final": 20021, "address": 20006, "city": 20007,
     "address_state": 20008, "zip": 20009},
    passive=(2, 20033), niit=(0, 20017), qbi_page=3,
    qbi={"ordinary": 20009, "rental": 20010, "other_rental": 20011, "section_1231": 20012, "section_179": 20013,
         "w2_wages": 20016, "ubia": 20017}, sstb=20008, reit=(2, 20031), parts={
        "interest": Part(0, replace(_INTEREST, field=20028), 20029, (0, -40)),
        "credits": Part(2, _CREDITS, button="Credits"),
        "recapture": Part(2, replace(_RECAPTURE, field=20027), 20026, (0, 81))}, common=4)
KINDS = {"K-1 1065": PASS, "K-1 1120S": PASS, "K-1 1041": TRUST}

# box -> (page, field). A box that is not here refuses the whole form.
BOXES = {
    "K-1 1065": {
        "1": (ACTIVITY, 20015), "2": (ACTIVITY, 20017), "3": (ACTIVITY, 20019), "4a": (ACTIVITY, 20022),
        "4b": (ACTIVITY, 20024), "5": (ACTIVITY, 20026), "6a": (ACTIVITY, 20027), "6b": (ACTIVITY, 20028),
        "7": (ACTIVITY, 20029), "8": (ACTIVITY, 20031), "9a": (ACTIVITY, 20033), "9b": (ACTIVITY, 20035),
        "9c": (ACTIVITY, 20037), "10": (ACTIVITY, 20039), "11a": (ACTIVITY, 20041),
        "12": (DEDUCT, 20011), "13a": (DEDUCT, 20013), "13h": (DEDUCT, 20025),
        "14a": (SELF, 20007), "14b": (SELF, 20009), "14c": (SELF, 20011),
        "18b": (BASIS, 20042), "18c": (BASIS, 20044), "19a": (BASIS, 20046), "19c": (BASIS, 20050),
        "20b": (OTHER, 20009)},
    "K-1 1120S": {
        "1": (ACTIVITY, 20015), "2": (ACTIVITY, 20017), "3": (ACTIVITY, 20019), "4": (ACTIVITY, 20026),
        "5a": (ACTIVITY, 20027), "5b": (ACTIVITY, 20028), "6": (ACTIVITY, 20029), "7": (ACTIVITY, 20031),
        "8a": (ACTIVITY, 20033), "8b": (ACTIVITY, 20035), "8c": (ACTIVITY, 20037), "9": (ACTIVITY, 20039),
        "10a": (ACTIVITY, 20041), "11": (DEDUCT, 20011), "12a": (DEDUCT, 20013), "12h": (DEDUCT, 20025),
        "16b": (BASIS, 20042), "16c": (BASIS, 20044), "16d": (BASIS, 20050), "17b": (OTHER, 20009)},
    "K-1 1041": {
        "1": (0, 20028), "2a": (0, 20029), "2b": (0, 20030), "3": (0, 20031), "4a": (0, 20033), "4b": (0, 20037),
        "4c": (0, 20039), "5": (0, 20043), "6": (0, 20045), "7": (0, 20047), "8": (0, 20049), "9a": (0, 20051),
        "9b": (0, 20053), "9c": (0, 20055),
        "10": (1, 20006), "11a": (1, 20008), "11b": (1, 20010), "11c": (1, 20012), "11d": (1, 20014),
        "11e": (1, 20016), "11f": (1, 20018), "12a": (1, 20020), "13a": (1, 20042), "13b": (1, 20045),
        "14f": (1, 20054), "14h": (1, 20057)},
}
# The same on both forms of the folder, as UltraTax prints it beside the fields (atlas/screens/k1-more.md).
# (box of the 1065 or "", box of the 1120S or "", page, field). A box that UltraTax splits needs the kind after it.
_ALSO = (
    ("13b", "12b", DEDUCT, 20015), ("13c", "12c", DEDUCT, 20017), ("13d", "12d", DEDUCT, 20019),
    ("13e", "12e", DEDUCT, 20021), ("13f", "12f", DEDUCT, 20023), ("13i", "12i", DEDUCT, 20033),
    ("13j drilling", "12j drilling", DEDUCT, 20036), ("13j dry wells", "12j dry wells", DEDUCT, 20039),
    ("13j circulation", "12j circulation", DEDUCT, 20041), ("13j mining", "12j mining", DEDUCT, 20043),
    ("13l", "12l", DEDUCT, 20049), ("13m", "", DEDUCT, 20052), ("13o", "", DEDUCT, 20060),
    ("13s", "12o", DEDUCT, 20066), ("13ab", "12ab", DEDUCT, 20070),
    ("", "17an", SELF, 20009), ("20aq", "", SELF, 20013),
    *((f"15{c}", f"13{c}", SELF, f) for c, f in zip(("ap", "aq", "ar", "as", "at", "au"), range(20023, 20029))),
    ("15h", "13h", SELF, 20031), ("15o", "13o", SELF, 20032),
    *((f"17{c}", f"15{c}", BASIS, f) for c, f in (
        ("a", 20007), ("b section 1231", 20009), ("b section 1250", 20011), ("b ordinary", 20013), ("b short-term", 20015),
        ("b long-term", 20017), ("b 28%", 20019), ("c", 20021), ("d", 20023), ("e", 20025), ("f depreciation", 20029),
        ("f contracts", 20031), ("f farm", 20033))),
    ("", "16e", BASIS, 20052), ("19b", "", BASIS, 20048), ("20f", "17e", OTHER, 20011), ("20g", "17f", OTHER, 20011),
    ("13k", "", OTHER, 20046), ("20ae", "17aa", OTHER, 20048), ("20af", "17ab", OTHER, 20050),
    ("20n ordinary", "", OTHER, 20044), ("20n rental", "", OTHER, 20052),
    ("11b i", "10b i", ACTIVITY, 20043), ("11b ii", "10b ii", ACTIVITY, 20045), ("11b iii", "10b iii", ACTIVITY, 20047),
    ("11c", "10c", ACTIVITY, 20049), ("11e", "", ACTIVITY, 20051), ("11r", "", ACTIVITY, 20056),
    ("11s short-term", "10s short-term", ACTIVITY, 20058), ("11s long-term", "10s long-term", ACTIVITY, 20060),
    ("11s 28%", "10s 28%", ACTIVITY, 20062), ("11zz schedule 1", "10zz schedule 1", ACTIVITY, 20066),
    ("13p", "12m", DEDUCT, 20062), ("13z real estate taxes", "12z real estate taxes", DEDUCT, 20068),
    ("13zz form 4684", "12zz form 4684", DEDUCT, 20072),
    ("15c", "13c", SELF, 20021), ("15d", "13d", SELF, 20021),
    ("20m prior years", "17l prior years", OTHER, 20022), ("20m recomputed", "17l recomputed", OTHER, 20024))
for _partner, _holder, *_place in _ALSO:
    for _kind, _box in (("K-1 1065", _partner), ("K-1 1120S", _holder)):
        if _box:
            BOXES[_kind][_box] = tuple(_place)
BOXES["K-1 1041"].update({
    f"12{c}": (1, f) for c, f in (("b", 20022), ("c", 20024), ("d", 20026), ("e", 20028), ("f", 20030), ("g before 1987", 20032),
                                  ("g after 1986", 20034), ("h", 20036), ("i", 20038), ("j", 20040))})
BOXES["K-1 1041"].update({
    "13c": (2, 20012), "13p clean renewable": (2, 20019), "13p new clean renewable": (2, 20020),
    "13p energy conservation": (2, 20021), "13p zone academy": (2, 20022), "13p school construction": (2, 20023),
    "13p build america": (2, 20024), "13r housing": (2, 20025)})

# box -> statement of which it is a line. What a line needs besides its amount stands under "details" in the data.
LINES = {
    "K-1 1065": {"11f": "other income", "11zz schedule e": "other income", "13n": "other deductions",
                 "13v": "other deductions", "13zz other": "other deductions", "20i": "recapture"},
    "K-1 1120S": {"10zz schedule e": "other income", "12zz other": "other deductions", "17h": "recapture"},
    "K-1 1041": {"13r other": "recapture"}}
# Letter of a business credit -> form that UltraTax knows it by, after the IRS instructions for 2025 (1041: 2026).
# The letters are the same in box 15 of a 1065 and box 13 of an 1120S.
_LETTERS = {"i": "6478", "j": "5884", "k": "8826", "l": "8844", "m": "6765", "n": "8846", "v": "7207", "x": "7218",
            "z": "8820", "aa": "8830", "ab": "8835", "ac": "8864", "ad": "8874", "ae": "8881", "af": "881A",
            "ag": "881B", "ah": "8882", "ai": "8896", "aj": "8900", "ak": "8904", "al": "8906", "am": "8908",
            "ao": "8911", "av": "8932", "aw": "8933", "ay": "8936", "az": "893A", "ba": "8941", "bb": "8994"}
CREDITS = {"K-1 1065": {f"15{c}": f for c, f in _LETTERS.items()}, "K-1 1120S": {f"13{c}": f for c, f in _LETTERS.items()},
           "K-1 1041": {"13d": "7207", "13h": "6478", "13j": "8835", "13l": "7218", "13o": "8864"}}
for _kind, _credits in CREDITS.items():
    LINES[_kind] |= dict.fromkeys(_credits, "credits")
# Tax-exempt interest is a column of the interest statement, on the line that then also holds the taxable interest.
EXEMPT = {"K-1 1065": ("18a", "5"), "K-1 1120S": ("16a", "4"), "K-1 1041": ("14a", "1")}
SE_CODES = ("", "1", "2", "3")     # Type Code of Other Deductions: whether it reduces self-employment income and QBI
RECAPTURE_CODES = ("2", "3", "6")  # child care, new markets, alternative fuel refueling
# Foreign taxes: the box is one total, the screen 1116 wants what stands on the Schedule K-3 or the statement. Taxes in US
# dollars. One country and one category of income; a person enters a form with more.
FOREIGN_BOX = {"K-1 1065": ("21", 8), "K-1 1120S": ("16f", 8), "K-1 1041": ("14b", 4)}
FOREIGN_TEXT = {"category": 20009, "country_code": 20019, "country": 20020, "date": 20049}
FOREIGN_AMOUNT = {"gross_income": 20033, "short_term": 20035, "long_term": 20037, "qualified_dividends": 20041}
FOREIGN_TAX = {"tax_dividends": 20057, "tax_rents": 20058, "tax_interest": 20059, "tax_other": 20062}
# Basis is not on a K-1, except the shares of liabilities on a 1065: a person gives it.
CALCULATE = 20007
BASIS_AMOUNT = {
    "K-1 1065": (9, {"beginning": 20009, "beginning_amt": 20012, "cash": 20015, "property": 20018,
                     "nonrecourse_end": 20020, "qualified_end": 20022, "recourse_end": 20024,
                     "nonrecourse_begin": 20026, "qualified_begin": 20028, "recourse_begin": 20030}),
    "K-1 1120S": (10, {"beginning": 20020, "beginning_amt": 20023, "contributions": 20026})}
ACQUIRED = {"original": 20009, "purchased": 20010, "inherited": 20011, "gift": 20012}
# Screen 6198, from a person. AMT does not follow from the regular amounts there: blank counts as nothing at risk.
RISK_CODE = 20007  # 1 adjusted basis (simplified), 2 investment in the activity, 3 line 19b of last year's form (both detailed)
RISK_AMOUNT = {"beginning": 20009, "beginning_amt": 20010, "increase": 20021, "increase_amt": 20022,
               "decrease": 20025, "decrease_amt": 20026}  # the changes are those since the end of last year
# Investment income: UltraTax adds it up itself, so it is only told to the person.
WORKED_OUT = {"K-1 1065": "20a", "K-1 1120S": "17a", "K-1 1041": "14e"}
CASUALTY_LOSSES = {"11b i", "11b ii", "10b i", "10b ii"}
LOSSES = {"K-1 1065": {"1", "2", "3", "7", "8", "9a", "9b", "10", "11a", "14a"},
          "K-1 1120S": {"1", "2", "3", "6", "7", "8a", "8b", "9", "10a"}, "K-1 1041": {"12a", "14h"}}
LOSSES["K-1 1065"] |= {b for b in BOXES["K-1 1065"] if b.startswith("17")}
LOSSES["K-1 1120S"] |= {b for b in BOXES["K-1 1120S"] if b.startswith("15")}
LOSSES["K-1 1041"] |= {b for b in BOXES["K-1 1041"] if b.startswith("12")}
LOSSES["K-1 1065"] |= {b for b in (*BOXES["K-1 1065"], *LINES["K-1 1065"]) if b.startswith("11") and b != "11e"}
LOSSES["K-1 1120S"] |= {b for b in (*BOXES["K-1 1120S"], *LINES["K-1 1120S"]) if b.startswith("10")}
GIFTS = {f"{n}{c}" for n in ("13", "12") for c in "cdef"}  # property, of a 1065 or 1120S: may need a Form 8283
DEDUCTED = {"13p", "12m"}
QBI_LOSSES = {"ordinary", "rental", "other_rental", "royalty", "section_1231"}
ENTITY = {"K-1 1065": "1", "K-1 1120S": "2"}  # an estate or trust has a folder of its own
KNOWN = {"form", "year", "recipient", "ein", "name", "address", "city", "address_state", "zip", "state", "partner_type",
         "passive_code", "niit_code", "final", "amended", "boxes", "qbi", "sstb", "note", "corrected", "person",
         "details", "person_handles", "foreign", "basis", "at_risk"}


def load(data: dict, client: str) -> tuple:
    """(Form, Kind, {page: {field: Entry}}, {part: rows, each column -> text}, findings). Refuses anything it cannot
    place, except the boxes that the data leave to a person by name: those are only told."""
    kind, unknown = data.get("form"), set(data) - KNOWN
    if kind not in KINDS or unknown:
        raise Stop(f"nothing is agreed for: {', '.join(sorted(unknown)) or kind}")
    if data.get("corrected") or data.get("amended"):
        raise Stop("an amended K-1 replaces an earlier one: a person has to enter it")
    if data["recipient"] not in ("T", "S", "J"):
        raise Stop("the recipient has to be T, S or J")
    if str(data.get("passive_code", "")) not in ("1", "2", "3", "4") or str(data.get("niit_code", "")) not in ("1", "2"):
        raise Stop("a person has to say passive_code (1 to 4) and niit_code (1 or 2): a K-1 does not")
    place = KINDS[kind]
    partner = str(data.get("partner_type", ""))
    if (partner in ("1", "2")) != (kind == "K-1 1065"):
        raise Stop("partner_type is 1 (general) or 2 (limited) on a 1065, and absent otherwise")
    boxes, qbi, findings = clean_amounts(data["boxes"]), clean_amounts(data.get("qbi") or {}), []
    told = boxes.pop(WORKED_OUT[kind], None)
    if told is not None:
        findings.append(ein_check.Finding(ein_check.REVIEW, "worked-out", f"box {WORKED_OUT[kind].upper()} is not typed: "
                                          f"compare {amount_text(told)} with what UltraTax works out"))
    reit = qbi.pop("reit_dividends", 0)
    findings += _left_to_person(kind, data.get("person_handles") or [], set(boxes))
    if DEDUCTED & set(boxes):
        findings.append(ein_check.Finding(ein_check.REVIEW, "expensing", "reforestation costs: a person has to look at the election"))
    if boxes.get("16e"):
        findings.append(ein_check.Finding(ein_check.REVIEW, "loan", "box 16E, a loan repaid: a person has to work out whether "
                                          "it is a gain, from the basis of the loan"))
    # Line 34 of Form 4684, columns (b)(i) and (b)(ii): UltraTax takes these two fields as losses, so a K-1's loss, a
    # negative amount, is typed without its sign. Seen on the form: 120 typed there came out as a loss of 120.
    for box in CASUALTY_LOSSES & set(boxes):
        if boxes[box] > 0:
            raise Stop(f"box {box.upper()} is a gain, and this field takes losses only: a person has to look at the statement "
                       "of the K-1, a gain belongs in column (c) of Form 4684")
        boxes[box] = -boxes[box]
    foreign_tax = boxes.pop(FOREIGN_BOX[kind][0], 0)
    lines, boxes, told = _lines(kind, boxes, data)
    findings += told
    missing = set(boxes) - set(BOXES[kind]) | set(qbi) - set(place.qbi)
    if missing:
        kinds = sorted(k for k in (*BOXES[kind], *LINES[kind]) if " " in k and k.split(" ")[0] in missing)
        raise Stop(f"no agreed field for {', '.join(sorted(missing))}, so the form is not entered at all"
                   + (f"; say which kind: {', '.join(kinds)}" if kinds else ""))
    places = [BOXES[kind][b] for b, c in boxes.items() if abs(c) >= 50]
    if len(set(places)) != len(places):
        raise Stop("two boxes go into the same field: a person has to add them up")
    below = {b for b, c in boxes.items() if c < 0} - LOSSES[kind] | {b for b, c in qbi.items() if c < 0} - QBI_LOSSES | ({"reit_dividends"} if reit < 0 else set())
    if below:
        raise Stop(f"a negative amount in {', '.join(sorted(below))}: a person has to look at this form")

    pages = {0: {}}

    def add(page, field, label, text, sort="text"):
        text = str(text or "").strip()
        if text and not TEXT.fullmatch(text):
            raise Stop(f"{label}: a character that is not typed")
        if text:
            pages.setdefault(page, {})[field] = Entry(field, label, sort, text)

    head = place.head
    add(0, head["person"], "T, S, J", data["recipient"])
    add(0, head["ein"], "EIN", ein_check.normalize(data["ein"]), "ein")
    add(0, head["name"], "Name of entity", data["name"])
    add(0, head["state"], "State", data.get("state"))
    if kind in ENTITY:
        add(0, head["entity"], "Type of entity", ENTITY[kind])
        add(0, head["partner_type"], "Type of partner", partner)
    add(0, head["final"], "Final K-1", "X" if data.get("final") else "", "tick")
    add(0, head["address"], "Address", data.get("address"))
    add(0, head["city"], "City", data.get("city"))
    add(0, head["address_state"], "State of the address", data.get("address_state"))
    add(0, head["zip"], "Zip", data.get("zip"), "digits")
    if not {head["ein"], head["name"]} <= set(pages[0]):
        raise Stop("the EIN or the name of the entity is missing")
    if head["city"] in pages[0] and not {head["address_state"], head["zip"]} <= set(pages[0]):
        raise Stop("a city without its state and zip: UltraTax fills both in from the city, so they have to be compared")
    add(*place.passive, "Passive activity code", data["passive_code"])
    add(*place.niit, "Net investment income tax code", data["niit_code"])
    for box, cents in boxes.items():
        if abs(cents) >= 50:
            page, field = BOXES[kind][box]
            add(page, field, f"Box {box.upper()}", amount_text(cents), "amount")
    for name, cents in qbi.items():
        if abs(cents) >= 50:
            add(place.qbi_page, place.qbi[name], f"QBI {name}", amount_text(cents), "amount")
    if reit >= 50:
        add(*place.reit, "Section 199A REIT dividends", amount_text(reit), "amount")
    for page, field_, label, text, sort in _foreign(kind, foreign_tax, data) + _basis(kind, data) + _at_risk(kind, data):
        add(page, field_, label, text, sort)
    if foreign_tax:
        findings.append(ein_check.Finding(ein_check.REVIEW, "foreign", "UltraTax writes the description of the foreign income after "
                                          "its category: a person has to look at it, and whether a Form 1116 is needed"))
    if data.get("basis"):
        findings.append(ein_check.Finding(ein_check.REVIEW, "basis", "UltraTax will limit losses by this basis: a person has to "
                                          "check it against last year's worksheet" + ("" if data.get("at_risk") else "; at-risk is not entered")))
    if data.get("at_risk"):
        findings.append(ein_check.Finding(ein_check.REVIEW, "at-risk", "UltraTax will limit losses by this amount at risk: a person "
                                          "has to check it. Losses carried over from last year are not typed"))
    if kind in ENTITY and GIFTS & set(boxes):
        findings.append(ein_check.Finding(ein_check.REVIEW, "gift", "gifts of property: a person has to look whether a Form 8283 is needed"))
    if data.get("sstb"):
        add(place.qbi_page, place.sstb, "Specified service business", "X", "tick")
    if kind in ENTITY and ("13h" in boxes or "12h" in boxes):
        findings.append(ein_check.Finding(ein_check.REVIEW, "interest", "investment interest goes to Schedule A, not Schedule E"))
    form = Form(client=client, year=data["year"], form=kind, ein=data["ein"], recipient=data["recipient"],
                amounts={**data["boxes"], **{f"qbi {k}": v for k, v in (data.get("qbi") or {}).items()},
                         **{f"basis {k}": v for k, v in (data.get("basis") or {}).items() if k != "acquired"},
                         **{f"at-risk {k}": v for k, v in (data.get("at_risk") or {}).items() if k != "code"}}, name=data["name"])
    return form, place, dict(sorted(pages.items())), lines, findings


def _foreign(kind: str, total: int, data: dict) -> list:
    """(page, field, label, text, sort) of the screen 1116."""
    box, page = FOREIGN_BOX[kind]
    given = data.get("foreign") or {}
    if not total and not given:
        return []
    texts, amounts = {k: str(v).strip() for k, v in given.items() if k in FOREIGN_TEXT}, clean_amounts(
        {k: v for k, v in given.items() if k not in FOREIGN_TEXT})
    unknown = set(amounts) - set(FOREIGN_AMOUNT) - set(FOREIGN_TAX)
    if unknown or not all(texts.get(k) for k in FOREIGN_TEXT) or not amounts.get("gross_income"):
        raise Stop(f"box {box.upper()} needs under foreign: {', '.join(FOREIGN_TEXT)}, gross_income and the taxes"
                   + (f"; not {', '.join(sorted(unknown))}" if unknown else ""))
    if texts["category"] not in tuple("ABCDEFG"):
        raise Stop("foreign: the category of income is a letter from A to G")
    if payers.day(texts["date"]) == texts["date"]:
        raise Stop("foreign: the date has to be MM/DD/YY")
    if sum(amounts.get(k, 0) for k in FOREIGN_TAX) != total:
        raise Stop(f"the foreign taxes do not add up to box {box.upper()}")
    if any(c < 0 for k, c in amounts.items() if k not in ("short_term", "long_term")):
        raise Stop("a negative amount under foreign: a person has to look at this form")
    return ([(page, 20002, "Foreign: description", data["name"], "text")]
            + [(page, FOREIGN_TEXT[k], f"Foreign: {k}", texts[k], "text") for k in FOREIGN_TEXT]
            + [(page, f, f"Foreign: {k}", amount_text(amounts[k]), "amount") for k, f in (FOREIGN_AMOUNT | FOREIGN_TAX).items()
               if abs(amounts.get(k, 0)) >= 50])


def _basis(kind: str, data: dict) -> list:
    """(page, field, label, text, sort) of the basis screen."""
    given = dict(data.get("basis") or {})
    if not given:
        return []
    if kind not in BASIS_AMOUNT:
        raise Stop("there is no basis for a K-1 of an estate or trust")
    page, fields = BASIS_AMOUNT[kind]
    acquired = str(given.pop("acquired", "")).strip()
    if "beginning" not in given or (acquired in ACQUIRED) != (kind == "K-1 1120S") or set(given) - set(fields):
        raise Stop(f"basis needs beginning (0 if there is none), may have {', '.join(fields)}, and on an 1120S needs acquired: "
                   + ", ".join(ACQUIRED))
    amounts = clean_amounts(given)
    if any(c < 0 for c in amounts.values()):
        raise Stop("basis is never negative")
    ticks = [(page, CALCULATE, "Basis: calculate the worksheet", "X", "tick")]
    if acquired:
        ticks.append((page, ACQUIRED[acquired], f"Basis: {acquired}", "X", "tick"))
    return ticks + [(page, fields[k], f"Basis: {k}", amount_text(c), "amount") for k, c in amounts.items() if abs(c) >= 50]


def _at_risk(kind: str, data: dict) -> list:
    """(page, field, label, text, sort) of the screen 6198."""
    given = dict(data.get("at_risk") or {})
    if not given:
        return []
    code, amounts = str(given.pop("code", "")), clean_amounts(given)
    if kind not in ENTITY or code not in ("1", "2", "3") or not {"beginning", "beginning_amt"} <= set(given) or set(given) - set(RISK_AMOUNT):
        raise Stop(f"at_risk is for a 1065 or 1120S and needs code (1 to 3), beginning and beginning_amt (0 if none), and may have {', '.join(RISK_AMOUNT)}")
    if any(c < 0 for c in amounts.values()):
        raise Stop("at_risk: no amount there is negative")
    if code == "1" and len(given) > 2:
        raise Stop("at_risk: increases and decreases belong to the detailed computation, code 2 or 3")
    return [(AT_RISK, RISK_CODE, "At risk: code", code, "text")] + [
        (AT_RISK, RISK_AMOUNT[k], f"At risk: {k}", amount_text(c), "amount") for k, c in amounts.items() if c >= 50]


def _left_to_person(kind: str, names: list, filled: set) -> list:
    """Findings about the boxes that a person takes care of. One that has its place here cannot be left out this way."""
    names = [str(n).strip().lower() for n in names]
    wrong = [n for n in names if not TEXT.fullmatch(n) or n in filled | set(BOXES[kind]) | set(LINES[kind]) | {EXEMPT[kind][0], FOREIGN_BOX[kind][0]}]
    if wrong:
        raise Stop(f"person_handles: {', '.join(wrong)} is entered here, so it belongs under boxes")
    return [ein_check.Finding(ein_check.REVIEW, "by-hand", f"box {n.upper()} is NOT typed: a person has to enter it") for n in names]


def _lines(kind: str, boxes: dict, data: dict) -> tuple:
    """({part: rows}, the boxes that are left for fields, findings)."""
    details = {str(b).strip().lower(): d for b, d in (data.get("details") or {}).items()}
    lines, rest, findings = {}, {}, []
    exempt, taxable = EXEMPT[kind]
    if abs(boxes.get(exempt, 0)) >= 50:
        if boxes[exempt] < 0 or boxes.get(taxable, 0) < 0:
            raise Stop("a negative amount of interest: a person has to look at this form")
        row = {"Payer": str(data["name"]).strip()}
        if boxes.get(taxable, 0) >= 50:
            row["Interest Income"] = amount_text(boxes[taxable])
        lines["interest"] = [row | {"Tax Exempt Amount": amount_text(boxes[exempt])}]
        findings.append(ein_check.Finding(ein_check.REVIEW, "exempt", f"box {exempt.upper()}: a person has to say whether some of it "
                                          "is from private activity bonds or from the own state; that is not typed"))
        boxes = {b: c for b, c in boxes.items() if b not in (exempt, taxable)}
    else:
        boxes = {b: c for b, c in boxes.items() if b != exempt}
    for box, cents in boxes.items():
        part = LINES[kind].get(box)
        if not part:
            rest[box] = cents
            continue
        if abs(cents) < 50:
            continue
        if cents < 0 and box not in LOSSES[kind]:
            raise Stop(f"a negative amount in {box}: a person has to look at this form")
        amount, detail = {"Amount": amount_text(cents)}, details.pop(box, {})
        wanted = {"other income": {"description"}, "other deductions": {"description", "type_code"},
                  "recapture": {"type_code"}, "credits": set()}[part]
        if set(detail) != wanted:
            raise Stop(f"details of box {box.upper()}: a person has to give {', '.join(sorted(wanted)) or 'none'}")
        text, code = str(detail.get("description", "")).strip(), str(detail.get("type_code", "")).strip()
        if "description" in wanted and not TEXT.fullmatch(text):
            raise Stop(f"details of box {box.upper()}: no description that can be typed")
        if "type_code" in wanted and code not in (SE_CODES if part == "other deductions" else RECAPTURE_CODES):
            raise Stop(f"details of box {box.upper()}: type_code {code!r} is not one that is known")
        row = {"other income": {"Description": text}, "credits": {"Credit Form": CREDITS[kind].get(box, "")},
               "other deductions": ({"Type Code": code} if code else {}) | {"Description": text},
               "recapture": {"Type Code": code}}[part]
        lines.setdefault(part, []).append(row | amount)
    if details:
        raise Stop(f"details of boxes that need none: {', '.join(sorted(details))}")
    return lines, rest, findings


def is_ours(kind: Kind, head: dict, entries: dict, begun=False) -> bool:
    """Whether a unit, by its telling fields, is of the same entity and person. `begun`: T, S, J may still be blank."""
    ein, person = (head.get(f, "").strip() for f in kind.telling)
    return ein_check.normalize(ein) == entries[kind.telling[0]].text and \
        (person == entries[kind.telling[1]].text or begun and not person)


def find_unit(kind: Kind, units: list, entries: dict) -> tuple:
    """(place of the unit of this entity and person, or None, findings). `units`: the telling fields of each."""
    findings, ours = [], []
    ein, person = kind.telling
    for place, head in enumerate(units):
        if ein_check.normalize(head.get(ein, "")) is None:
            findings.append(ein_check.Finding(ein_check.STOP, "no-ein", f"unit {place + 1} has no EIN: a person has to look"))
        elif is_ours(kind, head, entries):
            ours.append(place)
        elif is_ours(kind, head | {person: ""}, entries, begun=True):
            how = ein_check.REVIEW if head.get(person, "").strip() else ein_check.STOP
            findings.append(ein_check.Finding(how, "same-entity", f"unit {place + 1} is this entity for another or no person"))
    if len(ours) > 1:
        raise Stop("several units are of this entity and person: a person has to choose")
    return (ours or [None])[0], findings


def check_readings(kind: Kind, pages: dict, readings: dict) -> None:
    """Raises Stop unless the unit found can be filled in: nothing differs, and it has no amount yet."""
    wrong, amounts = [], False
    for page, values in readings.items():
        entries = pages.get(page, {})
        settled, differs = compare(kind.pages[page], entries, values)
        wrong += [f"{kind.pages[page].name}: {text}" for text in differs]
        amounts = amounts or any(entries[f].kind == "amount" for f in settled)
    if amounts:
        raise Stop("UltraTax already holds amounts of this K-1" + (", others differ: " + "; ".join(wrong) if wrong else ""))
    if wrong:
        raise Stop("the unit does not agree with the form: " + "; ".join(wrong))
