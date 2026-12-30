"""Enter a Schedule K-1 of Form 1065 or 1120S: one unit of the folder, spread over several input screens.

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

FOLDER = "K1 1065, 1120S"
UNIT = 20000


@dataclass(frozen=True)
class Kind:
    folder: str
    pages: tuple     # the layouts, the head of the unit first
    telling: tuple   # fields of the first page that tell units apart


# From the unit number, on which K1 opens, to the fields of the head. Tab passes by them once they are filled.
_HEAD = {20001: (-7, 40), 20002: (-885, 40), 20007: (-625, 81), 20013: (-17, 81), 20015: (-7, 242), 20016: (4, 282),
         20020: (-333, 524), 20021: (-490, 565), 20022: (-247, 565), 20023: (-72, 565)}


def _page(name, top, **more):
    return Layout(name=name, folder=FOLDER, tab=name, top=top, **({"ignore": (UNIT,)} | more))


TSJ, EIN, NAME = 20001, 20002, 20007
PASS = Kind(FOLDER, (
    _page("K1", "General Info", beside={UNIT: _HEAD, 20032: {20031: (444, -80)}, 20033: {20031: (89, -80)}}), 
    _page("K1-2", "Activity Info", beside={UNIT: {20007: (-7, 242), 20009: (-7, 323)}}), _page("K1-3", "Deductions"),
    _page("K1-4", "SE Earnings"), _page("K1-5", "AMT"), _page("K1-6", "Other Info"),
    _page("K1QBI", "QBI Info", ignore=(UNIT, 20001, 20002))), (EIN, TSJ))
_, ACTIVITY, DEDUCT, SELF, BASIS, OTHER, QBI = range(7)
AMOUNT_PAGES = (ACTIVITY, DEDUCT, SELF, BASIS, OTHER, QBI)
PASSIVE_CODE, NIIT_CODE = 20007, 20009   # on K1-2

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
}
# Investment income: UltraTax adds it up itself, so it is only told to the person.
WORKED_OUT = {"K-1 1065": "20a", "K-1 1120S": "17a"}
LOSSES = {"K-1 1065": {"1", "2", "3", "7", "8", "9a", "9b", "10", "11a", "14a"},
          "K-1 1120S": {"1", "2", "3", "6", "7", "8a", "8b", "9", "10a"}}
# The figures of the section 199A statement (code 20Z or 17V), on K1QBI.
QBI_FIELDS = {"ordinary": 20009, "rental": 20010, "other_rental": 20011, "royalty": 20012, "section_1231": 20013,
              "section_179": 20016, "w2_wages": 20019, "ubia": 20020}
QBI_LOSSES = {"ordinary", "rental", "other_rental", "royalty", "section_1231"}
ENTITY = {"K-1 1065": "1", "K-1 1120S": "2"}
KNOWN = {"form", "year", "recipient", "ein", "name", "address", "city", "address_state", "zip", "state", "partner_type",
         "passive_code", "niit_code", "final", "amended", "boxes", "qbi", "sstb", "note", "corrected"}


def load(data: dict, client: str) -> tuple:
    """(Form, Kind, {page: {field: Entry}}, findings). Refuses anything it cannot place."""
    kind, unknown = data.get("form"), set(data) - KNOWN
    if kind not in BOXES or unknown:
        raise Stop(f"nothing is agreed for: {', '.join(sorted(unknown)) or kind}")
    if data.get("corrected") or data.get("amended"):
        raise Stop("an amended K-1 replaces an earlier one: a person has to enter it")
    if data["recipient"] not in ("T", "S", "J"):
        raise Stop("the recipient has to be T, S or J")
    if str(data.get("passive_code", "")) not in ("1", "2", "3", "4") or str(data.get("niit_code", "")) not in ("1", "2"):
        raise Stop("a person has to say passive_code (1 to 4) and niit_code (1 or 2): a K-1 does not")
    partner = str(data.get("partner_type", ""))
    if (partner in ("1", "2")) != (kind == "K-1 1065"):
        raise Stop("partner_type is 1 (general) or 2 (limited) on a 1065, and absent on an 1120S")
    boxes, qbi, findings = clean_amounts(data["boxes"]), clean_amounts(data.get("qbi") or {}), []
    told = boxes.pop(WORKED_OUT[kind], None)
    if told is not None:
        findings.append(ein_check.Finding(ein_check.REVIEW, "worked-out", f"box {WORKED_OUT[kind].upper()} is not typed: "
                                          f"compare {amount_text(told)} with what UltraTax works out on K1-6"))
    missing = set(boxes) - set(BOXES[kind]) | set(qbi) - set(QBI_FIELDS)
    if missing:
        raise Stop(f"no agreed field for {', '.join(sorted(missing))}, so the form is not entered at all")
    below = {b for b, c in boxes.items() if c < 0} - LOSSES[kind] | {b for b, c in qbi.items() if c < 0} - QBI_LOSSES
    if below:
        raise Stop(f"a negative amount in {', '.join(sorted(below))}: a person has to look at this form")

    pages = {0: {}}

    def add(page, field, label, text, sort="text"):
        text = str(text or "").strip()
        if text and not TEXT.fullmatch(text):
            raise Stop(f"{label}: a character that is not typed")
        if text:
            pages.setdefault(page, {})[field] = Entry(field, label, sort, text)

    add(0, TSJ, "T, S, J", data["recipient"])
    add(0, EIN, "EIN", ein_check.normalize(data["ein"]), "ein")
    add(0, NAME, "Name of entity", data["name"])
    add(0, 20013, "State", data.get("state"))
    add(0, 20015, "Type of entity", ENTITY[kind])
    add(0, 20016, "Final K-1", "X" if data.get("final") else "", "tick")
    add(0, 20020, "Address", data.get("address"))
    add(0, 20021, "City", data.get("city"))
    add(0, 20022, "State of the address", data.get("address_state"))
    add(0, 20023, "Zip", data.get("zip"), "digits")
    add(0, 20031, "Type of partner", partner)
    if EIN not in pages[0] or NAME not in pages[0]:
        raise Stop("the EIN or the name of the entity is missing")
    if 20021 in pages[0] and not {20022, 20023} <= set(pages[0]):
        raise Stop("a city without its state and zip: UltraTax fills both in from the city, so they have to be compared")
    add(ACTIVITY, PASSIVE_CODE, "Passive activity code", data["passive_code"])
    add(ACTIVITY, NIIT_CODE, "Net investment income tax code", data["niit_code"])
    for box, cents in boxes.items():
        if abs(cents) >= 50:
            page, field = BOXES[kind][box]
            add(page, field, f"Box {box.upper()}", amount_text(cents), "amount")
    for name, cents in qbi.items():
        if abs(cents) >= 50:
            add(QBI, QBI_FIELDS[name], f"QBI {name}", amount_text(cents), "amount")
    if data.get("sstb"):
        add(QBI, 20008, "Specified service business", "X", "tick")
    if "13h" in boxes or "12h" in boxes:
        findings.append(ein_check.Finding(ein_check.REVIEW, "interest", "investment interest goes to Schedule A, not Schedule E"))
    form = Form(client=client, year=data["year"], form=kind, ein=data["ein"], recipient=data["recipient"],
                amounts={**data["boxes"], **{f"qbi {k}": v for k, v in (data.get("qbi") or {}).items()}}, name=data["name"])
    return form, PASS, dict(sorted(pages.items())), findings


def is_ours(head: dict, entries: dict, begun=False) -> bool:
    """Whether a unit, by its telling fields, is of the same entity and person. `begun`: T, S, J may still be blank."""
    person = head.get(TSJ, "").strip()
    return ein_check.normalize(head.get(EIN, "")) == entries[EIN].text and \
        (person == entries[TSJ].text or begun and not person)


def find_unit(units: list, entries: dict) -> tuple:
    """(place of the unit of this entity and person, or None, findings). `units`: the telling fields of each."""
    findings, ours = [], []
    for place, head in enumerate(units):
        if ein_check.normalize(head.get(EIN, "")) is None:
            findings.append(ein_check.Finding(ein_check.STOP, "no-ein", f"unit {place + 1} has no EIN: a person has to look"))
        elif is_ours(head, entries):
            ours.append(place)
        elif is_ours(head | {TSJ: ""}, entries, begun=True):
            how = ein_check.REVIEW if head.get(TSJ, "").strip() else ein_check.STOP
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
