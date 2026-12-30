"""Enter a Schedule K-1 of Form 1065, 1120S or 1041: one unit of the folder, spread over several input screens.

No UltraTax in here. What is on each screen is typed and compared by screens.py. Losses are typed with a minus sign.
Whether the activity is passive and whether it counts for the net investment income tax is not on a K-1: a person has
to put both into the data. Basis and at-risk limits are not entered at all.
"""
from dataclasses import dataclass

from spike import ein as ein_check
from spike.entries import Form, clean_amounts
from spike.interest import Stop, amount_text
from spike.screens import Layout, compare
from spike.w2 import TEXT, Entry

UNIT = 20000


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
_P, _T = "K1 1065, 1120S", "K1 1041"

PASS = Kind(_P, (
    _page(_P, "K1", "General Info",
          beside={UNIT: _PASS_HEAD, 20032: {20031: (444, -80)}, 20033: {20031: (89, -80)}}),
    _page(_P, "K1-2", "Activity Info", beside={UNIT: {20007: (-7, 242), 20009: (-7, 323)}}),
    _page(_P, "K1-3", "Deductions"), _page(_P, "K1-4", "SE Earnings"), _page(_P, "K1-5", "AMT"),
    _page(_P, "K1-6", "Other Info"), _page(_P, "K1QBI", "QBI Info", ignore=(UNIT, 20001, 20002)),
    _page(_P, "K1-7", "QBID")),
    {"person": 20001, "ein": 20002, "name": 20007, "state": 20013, "entity": 20015, "final": 20016, "address": 20020,
     "city": 20021, "address_state": 20022, "zip": 20023, "partner_type": 20031},
    passive=(1, 20007), niit=(1, 20009), qbi_page=6,
    qbi={"ordinary": 20009, "rental": 20010, "other_rental": 20011, "royalty": 20012, "section_1231": 20013,
         "section_179": 20016, "w2_wages": 20019, "ubia": 20020}, sstb=20008, reit=(7, 20006))
_, ACTIVITY, DEDUCT, SELF, BASIS, OTHER, QBI, REIT = range(8)

TRUST = Kind(_T, (
    _page(_T, "K1T", "General Info", beside={UNIT: _TRUST_HEAD, 20002: {  # it opens on the EIN while that is blank
        f: (x + 988, y - 40) for f, (x, y) in _TRUST_HEAD.items() if f != 20002}}),
    *(_page(_T, name, top, ignore=(UNIT, 20001, 20002))  # shown there again, grey: person and name
      for name, top in (("K1T-2", "Deducts/Pref"), ("K1T-3", "Credits"), ("K1TQBI", "QBI")))),
    {"person": 20001, "ein": 20002, "name": 20003, "state": 20004, "final": 20021, "address": 20006, "city": 20007,
     "address_state": 20008, "zip": 20009},
    passive=(2, 20033), niit=(0, 20017), qbi_page=3,
    qbi={"ordinary": 20009, "rental": 20010, "other_rental": 20011, "section_1231": 20012, "section_179": 20013,
         "w2_wages": 20016, "ubia": 20017}, sstb=20008, reit=(2, 20031))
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
    ("19b", "", BASIS, 20048), ("20f", "17e", OTHER, 20011), ("20g", "17f", OTHER, 20011),
    ("13k", "", OTHER, 20046), ("20ae", "17aa", OTHER, 20048), ("20af", "17ab", OTHER, 20050),
    ("20n ordinary", "", OTHER, 20044), ("20n rental", "", OTHER, 20052))
for _partner, _holder, *_place in _ALSO:
    for _kind, _box in (("K-1 1065", _partner), ("K-1 1120S", _holder)):
        if _box:
            BOXES[_kind][_box] = tuple(_place)
BOXES["K-1 1041"].update({
    f"12{c}": (1, f) for c, f in (("b", 20022), ("c", 20024), ("d", 20026), ("e", 20028), ("f", 20030), ("g before 1987", 20032),
                                  ("g after 1986", 20034), ("h", 20036), ("i", 20038), ("j", 20040))})
# Investment income: UltraTax adds it up itself, so it is only told to the person.
WORKED_OUT = {"K-1 1065": "20a", "K-1 1120S": "17a", "K-1 1041": "14e"}
LOSSES = {"K-1 1065": {"1", "2", "3", "7", "8", "9a", "9b", "10", "11a", "14a"},
          "K-1 1120S": {"1", "2", "3", "6", "7", "8a", "8b", "9", "10a"}, "K-1 1041": {"12a", "14h"}}
LOSSES["K-1 1065"] |= {b for b in BOXES["K-1 1065"] if b.startswith("17")}
LOSSES["K-1 1120S"] |= {b for b in BOXES["K-1 1120S"] if b.startswith("15")}
LOSSES["K-1 1041"] |= {b for b in BOXES["K-1 1041"] if b.startswith("12")}
GIFTS = {f"{n}{c}" for n in ("13", "12") for c in "cdef"}  # property, of a 1065 or 1120S: may need a Form 8283
QBI_LOSSES = {"ordinary", "rental", "other_rental", "royalty", "section_1231"}
ENTITY = {"K-1 1065": "1", "K-1 1120S": "2"}  # an estate or trust has a folder of its own
KNOWN = {"form", "year", "recipient", "ein", "name", "address", "city", "address_state", "zip", "state", "partner_type",
         "passive_code", "niit_code", "final", "amended", "boxes", "qbi", "sstb", "note", "corrected", "person"}


def load(data: dict, client: str) -> tuple:
    """(Form, Kind, {page: {field: Entry}}, findings). Refuses anything it cannot place."""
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
    missing = set(boxes) - set(BOXES[kind]) | set(qbi) - set(place.qbi)
    if missing:
        kinds = sorted(k for k in BOXES[kind] if k.split(" ")[0] in missing)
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
    if kind in ENTITY and GIFTS & set(boxes):
        findings.append(ein_check.Finding(ein_check.REVIEW, "gift", "gifts of property: a person has to look whether a Form 8283 is needed"))
    if data.get("sstb"):
        add(place.qbi_page, place.sstb, "Specified service business", "X", "tick")
    if kind in ENTITY and ("13h" in boxes or "12h" in boxes):
        findings.append(ein_check.Finding(ein_check.REVIEW, "interest", "investment interest goes to Schedule A, not Schedule E"))
    form = Form(client=client, year=data["year"], form=kind, ein=data["ein"], recipient=data["recipient"],
                amounts={**data["boxes"], **{f"qbi {k}": v for k, v in (data.get("qbi") or {}).items()}}, name=data["name"])
    return form, place, dict(sorted(pages.items())), findings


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
