"""Forms of the web portal turned into the data of the entry scripts. No real form in here."""
import json
from pathlib import Path

import pytest

import portal as command
from spike import k1, payers, portal, w2
from spike.interest import Stop

BASE = {"tsj": None, "corrected": False, "payer_name": "TEST PAYER", "payer_tin": "07-1112223", "account_number": "A-1",
        "recipient_ssn": "000-00-0001", "tax_year": 2026}
INT = {**BASE, "form": "1099-INT", "boxes": {"1": 100.5, "7": "FRANCE", "14": "TEST 30", "fatca": True},
       "states": [{"state": "CO", "state_id": "CO-1234", "withholding": 7.0}]}
ENTITY = {"payer_address": "1 SAMPLE ST", "payer_city": "RALEIGH", "payer_state": "NC", "payer_zip": "27601"}
K1 = {**{k: v for k, v in BASE.items() if k != "account_number"}, **ENTITY, "form": "K-1 1065", "recipient_name": "PAT EXAMPLE",
      "boxes": {"1": 10.0}, "codes": {"13": "A 6800.00; B 680.00"}}
SALE = {"proceeds": 10.0, "cost": 12.0, "wash_sale": 2.0, "fed_wh": 1.0, "category": "A", "box_8949": "A", "term": "1",
        "description": "ST"}
WHO = {"recipient": "T", "person_name": "PAT EXAMPLE"}
K1_WHO = {"recipient": "T", "passive_code": "1", "niit_code": "1", "partner_type": "2", "state": "NC"}


def boxes_of(gaps):
    return [g.box for g in gaps]


def test_what_the_portal_does_not_say_is_listed_and_not_filled_in():
    made = portal.convert(INT)
    assert boxes_of(made.missing) == ["tsj", "recipient_name"] and "recipient" not in made.data
    with pytest.raises(Stop):
        payers.parts(made.data, "TEST01")


def test_with_the_answers_the_script_takes_it():
    made = portal.convert(INT, WHO)
    assert not made.missing and made.data["boxes"] == {"1": "100.5", "17": "7.0"}
    assert made.data["foreign_country"] == "FRANCE" and made.data["cusip"] == "TEST 30" and made.data["fatca"] is True
    payers.parts(made.data, "TEST01")


def test_the_whole_ssn_goes_no_further():
    made = portal.convert(INT, WHO)
    assert made.data["person"] == {"ssn_last4": "0001", "name": "PAT EXAMPLE"}
    assert "000-00" not in json.dumps(made.data)


def test_two_states_are_two_lines():
    second = {"state": "CO", "state_id": "CO-1234", "withholding": 9.0}
    made = portal.convert({**INT, "states": [*INT["states"], second]}, WHO)
    assert not made.unplaced and made.data["boxes"]["17"] == "7.0" and made.data["state"] == "CO"
    assert made.data["more_states"] == [{"state": "CO", "state_id": "CO-1234", "tax": "9.0"}]
    assert len(payers.parts(made.data, "TEST01")[1]) == 2
    grants = {**INT, "form": "1099-G", "boxes": {"6": 5}, "states": [*INT["states"], second]}
    assert boxes_of(portal.convert(grants, WHO).unplaced) == ["states"]


def test_foreign_tax_needs_a_person():
    form = {**INT, "boxes": {"1": 100.0, "6": 5.0}}
    assert boxes_of(portal.convert(form, WHO).missing) == ["foreign_income"]
    assert not portal.convert(form, {**WHO, "foreign_income": "all"}).missing


@pytest.mark.parametrize("change", [{"surprise": 1}, {"corrected": True}, {"form": "1098"}, {"boxes": {"1": True}},
                                    {"states": [{"state": "CO", "city": "X"}]}])
def test_anything_unknown_stops(change):
    with pytest.raises(Stop):
        portal.convert({**INT, **change}, WHO)


def test_a_w2():
    form = {"form": "W-2", "tsj": "T", "corrected": False, "control_number": "C1", "tax_year": 2026,
            "employer": {"ein": "07-1112223", "name": "TEST", "address": "1 A ST", "city": "DENVER", "state": "CO", "zip": "80202"},
            "employee": {"ssn": "000-00-0001", "first": "PAT", "last": "EXAMPLE"},
            "boxes": {"1": 1555.54, "12": [{"code": "D", "amount": 5.5}], "13": {"statutory": False, "third_party_sick": True},
                      "14": [{"desc": "DUES", "amount": 9.0}]},
            "states": [{"state": "CO", "state_id": "CO-1", "wages": 1.0, "withholding": 2.0, "local_wages": 3.0,
                        "local_withholding": 4.0, "locality": "DENVER"}] * 2}
    made = portal.convert(form)
    assert not made.missing and made.data["box13"] == ["sick_pay"]
    assert made.data["states"][0] == {"state": "CO", "id": "CO-1", "wages": "1.0", "tax": "2.0", "local_wages": "3.0",
                                      "local_tax": "4.0", "locality": "DENVER"}
    _, entries, statements = w2.load(made.data, "TEST01")
    assert entries[w2.BOXES["1"]].text == "1556" and statements[20044] == [{"Code": "D", "Amount": "6"}]
    form["boxes"]["12"][0]["code"] = "TEST 24"
    with pytest.raises(Stop, match="not a code"):
        w2.load(portal.convert(form).data, "TEST01")


def test_the_codes_of_a_k1_become_boxes():
    made = portal.convert(K1, K1_WHO)
    assert made.data["boxes"] == {"1": "10.0", "13a": "6800.00", "13b": "680.00"} and not made.missing
    k1.load(made.data, "TEST01")
    assert boxes_of(portal.convert(K1).missing) == ["tsj", "passive_code", "niit_code", "state", "partner_type"]


def test_a_code_with_several_fields_needs_its_kind():
    form = {**K1, "codes": {"17": "B 720.00"}}
    assert boxes_of(portal.convert(form, K1_WHO).missing) == ["box 17b"]
    left = portal.convert(form, {**K1_WHO, "person_handles": ["17B"]})
    assert not left.missing and "17b" not in left.data["boxes"] and left.data["person_handles"] == ["17B"]
    made = portal.convert(form, {**K1_WHO, "box_kinds": {"17b": "17b ordinary"}})
    assert not made.missing and made.data["boxes"]["17b ordinary"] == "720.00"


@pytest.mark.parametrize("text", ["A", "6800.00", "A 1; A 2", "A STMT"])
def test_a_code_that_cannot_be_read_stops(text):
    with pytest.raises(Stop):
        portal.convert({**K1, "codes": {"13": text}}, K1_WHO)


def test_sales_without_dates_or_with_more_than_the_script_knows():
    form = {**BASE, "form": "1099 Consolidated", "sections": {}, "sales": [SALE, {**SALE, "market_discount": 3.0, "state_wh": 4.0}]}
    made = portal.convert(form, WHO)
    assert made.data["sales"][0] == {"desc": "ST", "proceeds": "10.0", "cost": "12.0", "adjustment": "2.0", "withheld": "1.0",
                                     "code": "W", "covered": True, "term": "S"}
    assert boxes_of(made.missing) == ["sale 1 dates", "sale 2 dates", "sales_state"]
    assert boxes_of(made.unplaced) == ["sale 2 market_discount"]
    dates = {"date_acquired": "VARIOUS", "date_sold": "03/02/2026"}
    made = portal.convert(form, {**WHO, "sales": {"1": dates, "2": dates}, "sales_state": "CO", "person_handles": ["market_discount"]})
    assert not made.missing and not made.unplaced and boxes_of(made.left_out) == ["sale 2 market_discount"]
    assert made.data["sales"][1]["state"] == "CO" and made.data["sales"][1]["state_tax"] == "4.0"
    command.LOADERS[made.data["form"]](made.data, "TEST01")
    with pytest.raises(Stop, match="differs from the form"):
        portal.convert(form, {**WHO, "sales": {"1": {"term": "2"}}})
    other = {k: v for k, v in SALE.items() if k not in ("box_8949", "term")}
    assert boxes_of(portal.convert({**form, "sales": [other]}, WHO).missing) == ["sale 1 box_8949", "sale 1 term", "sale 1 dates"]


def test_box_by_box():
    form = {**INT, "boxes": {"1": 100.0, "6": 5.0, "7": "FRANCE", "13": 2.0}}
    assert {n: command.ask(s, form)[0] for n, s in command.items(form)} == {
        "1": "place", "6": "person", "7": "told", "13": "place", "state 1": "place"}
    form = {**K1, "payer_name": "CUT (PART I", "boxes": {"1": 10.0, "4c": 2.0}, "codes": {"20": "A 5.00"}}
    assert {n: command.ask(s, form)[0] for n, s in command.items(form)} == {"1": "place", "4c": "told", "20A": "told"}


EXAMPLES = sorted(p for p in Path("portal_examples").glob("*.json") if ".answers" not in p.name)


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.stem)
def test_the_examples_for_the_portal_are_complete(path):
    """PORTAL-DATA.md tells the portal's developers to send forms like these: the scripts have to take them."""
    form, extra = json.loads(path.read_text(encoding="utf-8")), path.with_name(path.stem + ".answers.json")
    made = portal.convert(form, json.loads(extra.read_text(encoding="utf-8")) if extra.exists() else None)
    assert not made.missing and not made.unplaced
    command.LOADERS[made.data["form"]](made.data, "TEST01")


def test_there_is_an_example_of_every_form():
    assert {json.loads(p.read_text(encoding="utf-8"))["form"] for p in EXAMPLES} == set(portal.KNOWN)


def test_a_sale_with_its_dates_is_complete():
    form = {**BASE, "form": "1099 Consolidated", "sections": {}, "sales": [{**SALE, "date_acquired": "VARIOUS", "date_sold": "03/02/2026"}]}
    made = portal.convert(form, WHO)
    assert not made.missing and made.data["sales"][0]["acquired"] == "VARIOUS"


def test_a_k1_box_left_to_a_person_is_named_but_not_typed():
    form = {"form": "K-1 1065", "tsj": "T", "tax_year": 2026, "payer_tin": "07-1112223", "payer_name": "SAMPLE LP", **ENTITY,
            "recipient_name": "PAT EXAMPLE", "recipient_ssn": "000-00-0001", "boxes": {"1": 500, "4c": 70}}
    said = {"passive_code": "3", "niit_code": "2", "partner_type": "2", "state": "NC", "person_handles": ["4c"]}
    made = portal.convert(form, said)
    assert made.data["boxes"] == {"1": "500"} and not made.missing and not made.unplaced
    assert any("4C is NOT typed" in f.message for part in k1.load(made.data, "x") if isinstance(part, list)
               for f in part if hasattr(f, "message"))


def test_the_state_id_of_a_1099_g_is_only_told():
    form = {"form": "1099-G", "tsj": "T", "tax_year": 2026, "payer_tin": "07-1112223", "payer_name": "SAMPLE STATE",
            "recipient_name": "PAT EXAMPLE", "recipient_ssn": "000-00-0001", "boxes": {"1": 500, "4": 50},
            "states": [{"state": "NC", "state_id": "1", "withholding": 20}]}
    made = portal.convert(form)
    assert "state_id" not in made.data and "state_id" in [g.box for g in made.left_out] and form["states"][0]["state_id"] == "1"


BARE_K1 = {k: v for k, v in K1.items() if k not in ENTITY}
FIDUCIARY = {"fiduciary_name": "SAMPLE TRUST CO", "fiduciary_address": "2 SAMPLE ST", "fiduciary_city": "DURHAM",
             "fiduciary_state": "NC", "fiduciary_zip": "27701", "beneficiary_address": "3 SAMPLE ST"}


def test_a_k1_without_the_address_of_its_entity_is_typed_without_one():
    made = portal.convert(BARE_K1, K1_WHO)
    assert not made.missing and "entity address" in boxes_of(made.left_out) and "address" not in made.data
    k1.load(made.data, "TEST01")


def test_half_an_address_is_not_typed():
    made = portal.convert({**K1, "payer_zip": ""}, K1_WHO)
    assert not {"address", "city", "address_state", "zip"} & set(made.data)
    assert [g.text for g in made.left_out if g.box == "entity address"] == ["not typed: the form does not have its zip"]


def test_a_k1_needs_its_state_and_the_address_does_not_answer_that():
    made = portal.convert(K1, {k: v for k, v in K1_WHO.items() if k != "state"})
    assert boxes_of(made.missing) == ["state"] and "state" not in made.data
    with pytest.raises(Stop):
        k1.load(made.data, "TEST01")


def test_the_state_of_a_k1_goes_to_its_own_field():
    head = k1.load(portal.convert(K1, {**K1_WHO, "state": "VA"}).data, "TEST01")
    assert head[2][0][head[1].head["state"]].text == "VA" and head[2][0][head[1].head["address_state"]].text == "NC"


@pytest.mark.parametrize("state", ["North Carolina", "nc", ""])
def test_a_state_that_is_no_code_is_refused(state):
    with pytest.raises(Stop, match="two letters"):
        portal.convert(K1, {**K1_WHO, "state": state})


def test_only_a_k1_takes_that_answer():
    with pytest.raises(Stop):
        portal.convert(INT, {**WHO, "state": "NC"})


def test_the_address_of_the_entity_is_typed():
    made = portal.convert(K1, K1_WHO)
    head = k1.load(made.data, "TEST01")[2][0]
    assert not made.missing and {"1 SAMPLE ST", "RALEIGH", "NC", "27601"} <= {e.text for e in head.values()}


def test_a_k1_1041_takes_the_address_of_the_fiduciary():
    form = {**BARE_K1, "form": "K-1 1041", "codes": {}, "info": FIDUCIARY}
    made = portal.convert(form, {k: v for k, v in K1_WHO.items() if k != "partner_type"})
    assert not made.missing and made.data["address"] == "2 SAMPLE ST" and made.data["zip"] == "27701"
    assert boxes_of(made.left_out) == ["fiduciary_name", "beneficiary_address"]


def test_only_a_k1_1041_takes_it_and_two_addresses_are_not_mixed():
    assert "address" not in portal.convert({**BARE_K1, "info": FIDUCIARY}, K1_WHO).data
    mixed = portal.convert({**BARE_K1, "form": "K-1 1041", "info": FIDUCIARY, "payer_city": "RALEIGH"}, K1_WHO)
    assert "city" not in mixed.data and "address" not in mixed.data and "entity address" in boxes_of(mixed.left_out)


def test_the_single_command_types_only_a_complete_form(tmp_path, monkeypatch, capsys):
    import enter_portal
    monkeypatch.chdir(tmp_path)
    file, said, calls = tmp_path / "f.json", tmp_path / "a.json", []
    file.write_text(json.dumps(INT), encoding="utf-8")
    said.write_text(json.dumps(WHO), encoding="utf-8")
    start = lambda command: calls.append(command) or 0  # noqa: E731
    assert enter_portal.main(["type", "f.json", "--client", "C"], start) == 2 and not calls
    assert enter_portal.main(["check", "f.json", "--answers", "a.json"], start) == 0 and not calls
    assert enter_portal.main(["type", "f.json", "--answers", "a.json", "--client", "C", "--approved-by", "XY"], start) == 0
    assert calls[0][1:3] == ["enter_1099.py", "type"] and calls[0][-2:] == ["--approved-by", "XY"]
    assert set(enter_portal.SCRIPTS) == set(command.LOADERS)
