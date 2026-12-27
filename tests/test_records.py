"""records.py against hand-built fake elements - no UltraTax, no pywinauto."""
from types import SimpleNamespace

from spike import records


class FakeElement:
    """An element shaped like a pywinauto UIA wrapper. `value=None` means no Value pattern."""

    def __init__(self, control_type, automation_id="", name="", value=None, read_only=False, children=()):
        self.element_info = SimpleNamespace(
            control_type=control_type, automation_id=automation_id, name=name, class_name="Fake",
            rectangle=SimpleNamespace(left=1, top=2, right=3, bottom=4))
        self._value, self._read_only, self._children = value, read_only, list(children)

    @property
    def iface_value(self):
        if self._value is None:
            raise AttributeError("no Value pattern")
        return SimpleNamespace(CurrentValue=self._value, CurrentIsReadOnly=self._read_only)

    def is_enabled(self):
        return True

    def children(self):
        return self._children

    def get_toggle_state(self):
        return 1


def _screen():
    return FakeElement("Window", name="Input  Screen", children=[
        FakeElement("Edit", "f1", "Payer TIN", value="123456789"),
        FakeElement("Edit", "", "No id", value=""),
        FakeElement("Pane", children=[FakeElement("CheckBox", "c1", "FATCA")]),
    ])


def test_element_record_hides_the_value_unless_asked():
    element = FakeElement("Edit", "f1", "Payer  TIN", value="123456789")
    record = records.element_record(element)
    assert "value" not in record
    assert record["has_value_pattern"] and record["value_length"] == 9
    assert record["name"] == "Payer TIN" and record["rect"] == [1, 2, 3, 4]
    assert records.element_record(element, include_values=True)["value"] == "123456789"


def test_element_without_value_pattern_is_recorded_as_unreadable():
    record = records.element_record(FakeElement("CheckBox", "c1"))
    assert record["has_value_pattern"] is False and record["value_length"] is None
    assert record["toggle_state"] == 1


def test_walk_keeps_tree_order_and_parents():
    found, truncated = records.walk(_screen(), depth=5, limit=100)
    assert not truncated
    assert [r["control_type"] for r in found] == ["Window", "Edit", "Edit", "Pane", "CheckBox"]
    assert found[4]["parent"] == found[3]["id"] and found[4]["level"] == 2


def test_walk_stops_at_depth_and_at_limit():
    shallow, _ = records.walk(_screen(), depth=1, limit=100)
    assert "CheckBox" not in [r["control_type"] for r in shallow]
    cut, truncated = records.walk(_screen(), depth=5, limit=2)
    assert len(cut) == 2 and truncated


def test_summarize_counts_fields_and_duplicate_ids():
    found, _ = records.walk(_screen(), depth=5, limit=100)
    found.append(dict(found[1]))  # a second field with the same id
    summary = records.summarize(found)
    assert summary["fields"] == 4 and summary["fields_with_automation_id"] == 3
    assert summary["fields_value_readable"] == 3
    assert summary["duplicate_field_ids"] == ["f1"]


def test_compare_reports_ids_that_changed():
    first, _ = records.walk(_screen(), depth=5, limit=100)
    assert records.compare(first, first)["stable"]
    second = [dict(r, automation_id="f2") if r["automation_id"] == "f1" else r for r in first]
    result = records.compare(first, second)
    assert not result["stable"]
    assert result["only_in_first"] == [("Edit", "f1")] and result["only_in_second"] == [("Edit", "f2")]


def test_compare_is_not_stable_when_no_field_has_an_id():
    assert not records.compare([], [])["stable"]
