"""guard.py: the rules that keep the explorer from changing anything."""
from spike import guard, records
from tests.test_records import FakeElement

POLICY = guard.Policy(allowed_clients=("TEST01",))


def _control(kind, name="", enabled=True):
    return {"control_type": kind, "name": name, "automation_id": "", "enabled": enabled}


def test_mask_keeps_only_the_last_four_digits():
    assert guard.mask("SSN 123-45-6789") == "SSN ***-**-6789"
    assert guard.mask("EIN 12-3456789") == "EIN **-***6789"
    assert guard.mask("tin 123456789.") == "tin *****6789."
    assert guard.mask("box 1: 1234.56, zip 12345, phone 5551234567") == "box 1: 1234.56, zip 12345, phone 5551234567"
    assert guard.mask(None) is None


def test_mask_record_covers_name_and_value():
    masked = guard.mask_record({"name": "Smith 123-45-6789", "value": "123456789"})
    assert masked == {"name": "Smith ***-**-6789", "value": "*****6789"}


def test_blocked_word_matches_whole_words_only():
    assert guard.blocked_word("&Delete Client...") == "delete"
    assert guard.blocked_word("OK") == "ok"
    assert guard.blocked_word("E-file\tCtrl+E") == "e-file"
    assert guard.blocked_word("Roll Forward") == "roll forward"
    assert guard.blocked_word("Book") is None
    assert guard.blocked_word("Address") is None
    assert guard.blocked_word("Open Client...") is None


def test_main_window_needs_an_allowed_client_in_the_title():
    titles = ["Open", "UltraTax CS - [test01 Sample]"]
    assert guard.main_window(titles, ("TEST01",)) == 1
    assert guard.main_window(titles, ("REAL99",)) is None
    assert guard.main_window(titles, ()) is None
    assert guard.main_window(titles, ("",)) is None


def test_navigation_controls_may_be_clicked():
    for kind, name in (("MenuItem", "&File"), ("TreeItem", "1099-INT"), ("TabItem", "Screen 2"),
                       ("Edit", "Box 1"), ("Button", "Next unit")):
        assert guard.click_refusal(_control(kind, name), [], False, POLICY) is None


def test_controls_that_set_a_value_are_refused():
    assert "sets a value" in guard.click_refusal(_control("CheckBox", "FATCA"), [], False, POLICY)
    assert "sets a value" in guard.click_refusal(_control("ListItem", "TX"), [_control("ComboBox")], False, POLICY)
    assert "not a navigation" in guard.click_refusal(_control("Pane"), [], False, POLICY)


def test_dangerous_names_are_refused():
    assert "'delete'" in guard.click_refusal(_control("MenuItem", "Delete Unit"), [], False, POLICY)
    assert "'print'" in guard.click_refusal(_control("Button", "Print"), [], False, POLICY)
    assert "no name" in guard.click_refusal(_control("Button", ""), [], False, POLICY)
    assert "disabled" in guard.click_refusal(_control("MenuItem", "Open", enabled=False), [], False, POLICY)
    assert "title bar" in guard.click_refusal(_control("Button", "Close"), [_control("TitleBar")], False, POLICY)


def test_menu_items_that_change_data_are_refused():
    for name in ("Undo all Changes", "Paste\tCtrl+V", "Cut\tCtrl+X", "Reassign Clients...", "Repair...",
                 "Sync Clients to ultratax.com...", "Close Client", "Email re: Missing Data"):
        assert "blocked word" in guard.click_refusal(_control("MenuItem", name), [], False, POLICY)
    undo = [_control("Window"), _control("Menu", "Undo Ctrl+Z")]
    assert "'undo'" in guard.click_refusal(_control("MenuItem", "TS marker T"), undo, False, POLICY)
    # The W2 unit menu: its items, Add Unit among them, have no name in UI Automation.
    for name in ("", " ", "&"):
        assert "no name" in guard.click_refusal(_control("MenuItem", name), [_control("Menu", "Context")], True, POLICY)
    edit = [_control("Window"), _control("Menu", "Edit")]
    assert guard.click_refusal(_control("MenuItem", "Client Note..."), edit, False, POLICY) is None


def test_inside_a_dialog_only_the_way_out_may_be_pressed():
    assert guard.click_refusal(_control("Button", "Cancel"), [], True, POLICY) is None
    assert guard.click_refusal(_control("TabItem", "Options"), [], True, POLICY) is None
    assert "inside a dialog" in guard.click_refusal(_control("Button", "Continue"), [], True, POLICY)
    assert "'yes'" in guard.click_refusal(_control("Button", "&Yes"), [], True, POLICY)


def test_keys_are_limited_and_arrows_never_change_a_value():
    window = [_control("Window")]
    assert guard.key_refusal("tab", _control("ComboBox"), window) is None
    assert guard.key_refusal("down", _control("TreeItem"), [_control("Tree")] + window) is None
    assert "sets a value" in guard.key_refusal("down", _control("ComboBox"), window)
    assert "not an allowed key" in guard.key_refusal("enter", _control("Edit"), window)
    assert "not an allowed key" in guard.key_refusal("^s", _control("Edit"), window)


def test_arrows_are_refused_in_the_text_box_or_list_of_a_combo_box():
    inside = [_control("ComboBox", "T, S"), _control("Pane"), _control("Window")]
    for key in ("up", "down", "left", "right", "pgup", "pgdn", "home", "end"):
        assert "inside a ComboBox" in guard.key_refusal(key, _control("Edit"), inside)
    for key in ("tab", "shift+tab", "esc"):
        assert guard.key_refusal(key, _control("Edit"), inside) is None
    dropped = [dict(_control("List"), class_name="ComboLBox")]
    assert "inside a List" in guard.key_refusal("down", _control("ListItem", "S"), dropped)
    assert guard.key_refusal("right", _control("Edit"), [_control("Pane"), _control("Window")]) is None
    assert "cannot be read" in guard.key_refusal("down", _control("Edit"), [])
    assert "cannot be read" in guard.key_refusal("down", _control("Pane"), [])


def test_a_click_must_land_on_the_control_that_was_judged():
    target, tree = _control("TreeItem", "Income"), _control("Tree")
    assert guard.hit_refusal(target, [target, tree]) is None
    assert guard.hit_refusal(target, [_control("Text", "Income"), target, tree]) is None
    assert 'MenuItem "Window"' in guard.hit_refusal(_control("MenuItem", "Help"), [_control("MenuItem", "Window")])
    assert "CheckBox" in guard.hit_refusal(target, [_control("CheckBox"), target, tree])
    assert "instead" in guard.hit_refusal(target, [tree])
    assert "nothing readable" in guard.hit_refusal(target, [])


def test_policy_file_can_add_blocked_words_but_not_remove_any():
    policy = guard.Policy.from_dict({"process": "x.exe", "allowed_clients": ["A", " "],
                                     "extra_blocked_words": ["Archive"]})
    assert policy.process == "x.exe" and policy.allowed_clients == ("A",)
    assert "archive" in policy.blocked_words and "delete" in policy.blocked_words
    assert guard.Policy.from_dict({}).allowed_clients == ()


def test_resolve_finds_the_same_element_again_and_notices_a_changed_tree():
    box = FakeElement("CheckBox", "c1", "FATCA")
    screen = FakeElement("Window", children=[FakeElement("Edit", "f1"), FakeElement("Pane", children=[box])])
    found, _ = records.walk(screen, depth=5, limit=100)
    assert [a["control_type"] for a in records.ancestors(found, found[3])] == ["Window", "Pane"]
    assert records.resolve(screen, found, found[3]) is box
    assert records.resolve(screen, found, found[0]) is screen
    assert records.resolve(FakeElement("Window"), found, found[3]) is None
