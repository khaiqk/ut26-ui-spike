"""Convert one form of the web portal for the entry scripts, or show box by box what they would do with it.

    python portal.py convert ut26_test_forms/w2_full.json [--answers answers.json]
    python portal.py boxes ut26_test_forms/w2_full.json

`convert` writes to sessions/portal/, which git ignores. Neither command touches UltraTax.
"""
import argparse
import copy
import json
from pathlib import Path

from spike import broker, ein, forms, k1, payers, portal, w2
from spike.interest import Stop
from spike.w2 import TEXT

LOADERS = {"W-2": w2.load, "1099-INT": payers.parts, "1099-DIV": payers.parts, "1099-G": payers.parts,
           "SSA-1099": forms.load, "1099-R": forms.load, "1099-CONSOLIDATED": broker.load, **dict.fromkeys(k1.KINDS, k1.load)}
# Stand-ins for what a person has to say, only to ask the rules about one box at a time. They are never written to a file.
STAND_INS = {"recipient": "T", "person_name": "X", "passive_code": "1", "niit_code": "1", "partner_type": "2"}


def items(form: dict) -> list:
    """(name, the form with nothing but this one box)."""
    found = []

    def one(name, change):
        single = copy.deepcopy(form)
        for key in ("boxes", "codes", "sections"):
            if key in single:
                single[key] = {}
        for key in ("states", "sales", "locals"):
            if key in single:
                single[key] = []
        single.pop("claim_number", None)
        single.pop("info", None)
        change(single)
        found.append((name, single))

    for box, value in form.get("boxes", {}).items():
        if isinstance(value, list):
            for row in value:
                one(f"{box} {row.get('code') or row.get('desc')}", lambda s, b=box, r=row: s["boxes"].update({b: [r]}))
        elif isinstance(value, dict):
            for key, on in value.items():
                one(f"{box} {key}", lambda s, b=box, k=key, v=on: s["boxes"].update({b: {k: v}}))
        else:
            one(box, lambda s, b=box, v=value: s["boxes"].update({b: v}))
    for box, text in form.get("codes", {}).items():
        for part in text.split(";"):
            one(f"{box}{part.split()[0]}", lambda s, b=box, p=part: s["codes"].update({b: p.strip()}))
    for number, line in enumerate(form.get("states", ()), 1):
        one(f"state {number}", lambda s, r=line: s["states"].append(r))
    for number, line in enumerate(form.get("locals", ()), 1):
        one(f"local {number}", lambda s, r=line: s["locals"].append(r))
    for kind, section in form.get("sections", {}).items():
        for box, value in section["boxes"].items():
            one(f"{kind} {box}", lambda s, k=kind, b=box, v=value: s["sections"].update({k: {"boxes": {b: v}}}))
        for number, line in enumerate(section.get("states", ()), 1):
            one(f"{kind} state {number}", lambda s, k=kind, r=line: s["sections"].update({k: {"boxes": {}, "states": [r]}}))
    for number, sale in enumerate(form.get("sales", ()), 1):
        one(f"sale {number}", lambda s, r=sale: s["sales"].append(r))
    return found


def ask(single: dict, form: dict) -> tuple:
    """(status, reason) of a form with one box: "place", "person", "refused", or "told" when nothing is typed for it."""
    kind = single["form"]
    answers = {k: v for k, v in STAND_INS.items() if k in ("recipient", "person_name") or kind in k1.KINDS
               and (k != "partner_type" or kind == "K-1 1065")}
    if kind == "1099-R" and "7" not in single["boxes"]:
        single = {**single, "boxes": {**single["boxes"], "7": "1"}}  # no 1099-R goes in without a code
    if kind in k1.KINDS and not TEXT.fullmatch(single["payer_name"]):
        single = {**single, "payer_name": "X"}  # the name is asked about on its own
    if kind in k1.KINDS:  # and so is the address
        single = {**single, "payer_address": "X", "payer_city": "X", "payer_state": "NC", "payer_zip": "27601"}
    try:
        made = portal.convert(single, answers)
    except (Stop, ValueError) as reason:
        return "refused", str(reason)
    if made.unplaced:
        return "refused", "; ".join(g.text for g in made.unplaced + made.missing)
    if made.missing:
        return "person", "; ".join(g.text for g in made.missing)
    try:
        without = _loaded(_beside(copy.deepcopy(portal.convert(_empty(single), answers).data), form, set()))
        typed, notes = _loaded(_beside(made.data, form, _names(made.data)))
    except (Stop, ValueError) as reason:
        return "refused", str(reason)
    return ("told" if typed == without[0] else "place"), "; ".join(n for n in notes if n not in without[1])


def _empty(single: dict) -> dict:
    code = {"boxes": {"7": "1"}} if single["form"] == "1099-R" else {}
    return {**single, **{k: [] if k in ("states", "sales", "locals") else {} for k in ("boxes", "codes", "states", "sections", "sales", "locals") if k in single}, **code}


def _names(data: dict) -> set:
    return {*data.get("boxes", ()), *(f"int {b}" for b in data.get("int", ())), *(f"div {b}" for b in data.get("div", ()))}


def _beside(data: dict, form: dict, asked: set) -> dict:
    """The data with a box that some others cannot do without: 1 dollar, or what the form itself has there."""
    kind = data["form"]
    if kind == "1099-CONSOLIDATED":
        for part, box in (("int", "1"), ("div", "1a")):
            data[part] = {box: "1"} | ({"8": "9999"} if "13" in data.get(part, {}) and part == "int" else {}) | data.get(part, {})
    elif kind == "1099-G" and (asked & {"2"} or data.get("tax_year") or data.get("trade_or_business")):
        data["boxes"].setdefault("2", "1")
        if "3" in form["boxes"]:
            data.setdefault("tax_year", int(form["boxes"]["3"]))
        data.setdefault("state", "CO")
    elif kind != "SSA-1099":
        data["boxes"].setdefault({"1099-DIV": "1a"}.get(kind, "1"), "1")
        if kind == "1099-INT" and "13" in asked:
            data["boxes"].setdefault("8", "9999")
    else:
        data["boxes"].setdefault("3", "1")
    return data


def _loaded(data: dict) -> tuple:
    """(what would be typed, the notes for the person)."""
    form, *rest = LOADERS[data["form"]](data, "TEST01")
    found = [f for part in rest if isinstance(part, list) for f in part if isinstance(f, ein.Finding)]
    if data["form"] in payers.FORMS:
        found += payers.check_boxes(data)
    typed = [part for part in rest if not (isinstance(part, list) and part and isinstance(part[0], ein.Finding))]
    return repr([p for p in typed if p != []]), [f.message for f in found]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("convert", "boxes"))
    parser.add_argument("file", type=Path)
    parser.add_argument("--answers", type=Path, help="JSON with what a person says about this form")
    args = parser.parse_args()
    form = json.loads(args.file.read_text(encoding="utf-8"))
    try:
        if args.command == "boxes":
            for name, single in items(form):
                status, reason = ask(single, form)
                print(f"{name:28} {status:8} {reason}")
            return 0
        made = portal.convert(form, json.loads(args.answers.read_text(encoding="utf-8")) if args.answers else None)
    except Stop as reason:
        print(f"STOPPED: {reason}")
        return 1
    out = Path("sessions/portal") / args.file.name
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(made.data, indent=1) + "\n", encoding="utf-8")
    print(f"{out}: " + ("not ready, the scripts will refuse it" if "unresolved" in made.data else "ready for plan"))
    for title, gaps in (("a person has to say", made.missing), ("no place", made.unplaced), ("not typed", made.left_out)):
        for gap in gaps:
            print(f"  {title}: {gap.box}: {gap.text}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
