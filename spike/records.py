"""Turn UI Automation elements into plain dicts, summarise a reading and compare two readings.

Nothing here imports pywinauto: every function takes duck-typed elements, so the tests run against
hand-built fakes on any machine.
"""
from collections import Counter

# The control types a person types into or ticks on an input screen.
FIELD_TYPES = ("Edit", "CheckBox", "ComboBox")


def _safe(call, default=None):
    """The call's result, or `default` when the control does not answer (no pattern, gone, COM error)."""
    try:
        return call()
    except Exception:  # noqa: BLE001 - any failure only means "this control does not offer it"
        return default


def _rect(info):
    rectangle = _safe(lambda: info.rectangle)
    if rectangle is None:
        return None
    return [rectangle.left, rectangle.top, rectangle.right, rectangle.bottom]


def info_record(info) -> dict:
    """What identifies one element: type, AutomationId, accessible name, class and position."""
    return {
        "control_type": _safe(lambda: info.control_type, "") or "",
        "automation_id": _safe(lambda: info.automation_id, "") or "",
        "name": " ".join((_safe(lambda: info.name, "") or "").split()),
        "class_name": _safe(lambda: info.class_name, "") or "",
        "rect": _rect(info),
    }


def element_record(element, include_values: bool = False) -> dict:
    """One element as a dict. The value itself is left out unless `include_values` is set: only
    whether it can be read, and its length, are recorded, so a reading holds no client data."""
    record = info_record(element.element_info)
    record["enabled"] = _safe(element.is_enabled)
    value = _safe(lambda: element.iface_value.CurrentValue)
    record["has_value_pattern"] = value is not None
    record["read_only"] = _safe(lambda: bool(element.iface_value.CurrentIsReadOnly))
    record["value_length"] = len(value) if value is not None else None
    if include_values:
        record["value"] = value
    if record["control_type"] == "CheckBox":
        record["toggle_state"] = _safe(element.get_toggle_state)
    return record


def walk(root, depth: int, limit: int, include_values: bool = False):
    """Read `root` and its descendants in tree order, at most `depth` levels down and `limit`
    elements. Returns (records, truncated); each record carries its `id`, `parent` id, `level` and
    `index` (its position among its parent's children)."""
    records = []
    stack = [(root, None, 0, 0)]
    while stack:
        if len(records) >= limit:
            return records, True
        element, parent, level, index = stack.pop()
        record = element_record(element, include_values)
        record.update(id=len(records), parent=parent, level=level, index=index)
        records.append(record)
        if level < depth:
            children = _safe(element.children, []) or []
            stack.extend((child, record["id"], level + 1, position)
                         for position, child in reversed(list(enumerate(children))))
    return records, False


def ancestors(records: list, record: dict) -> list:
    """The parents of `record`, from the root down."""
    chain = []
    while record["parent"] is not None:
        record = records[record["parent"]]
        chain.append(record)
    return chain[::-1]


def resolve(root, records: list, record: dict):
    """The live element that `record` described, found again by walking the same child positions
    from `root`. None when the tree no longer has that position."""
    element = root
    for step in ancestors(records, record)[1:] + [record]:
        if step["parent"] is None:
            continue
        children = _safe(element.children, []) or []
        if step["index"] >= len(children):
            return None
        element = children[step["index"]]
    return element


def summarize(records: list) -> dict:
    """The numbers that answer "can this screen be automated by AutomationId?"."""
    fields = [r for r in records if r["control_type"] in FIELD_TYPES]
    with_id = [r for r in fields if r["automation_id"]]
    id_counts = Counter(r["automation_id"] for r in with_id)
    return {
        "elements": len(records),
        "elements_with_automation_id": sum(1 for r in records if r["automation_id"]),
        "fields": len(fields),
        "fields_with_automation_id": len(with_id),
        "fields_value_readable": sum(1 for r in fields if r["has_value_pattern"]),
        "duplicate_field_ids": sorted(aid for aid, count in id_counts.items() if count > 1),
    }


def field_keys(records: list) -> set:
    """(control type, AutomationId) of every field that has an AutomationId."""
    return {(r["control_type"], r["automation_id"]) for r in records
            if r["control_type"] in FIELD_TYPES and r["automation_id"]}


def compare(first: list, second: list) -> dict:
    """Whether two readings of the same screen show the same fields - are the ids stable?"""
    a, b = field_keys(first), field_keys(second)
    return {
        "common": len(a & b),
        "only_in_first": sorted(a - b),
        "only_in_second": sorted(b - a),
        "stable": bool(a) and a == b,
    }


def same_element(a: dict, b: dict) -> bool:
    """Whether two focus readings are the same control (same id and position)."""
    return (a["automation_id"], a["rect"]) == (b["automation_id"], b["rect"])


def walk_fast(root, depth: int, limit: int, include_values: bool = False):
    """Like walk(), without class names and toggle states, but fetched from UltraTax in one call instead of one
    per property. Reading a statement takes a fraction of a second instead of several."""
    from pywinauto.uia_defines import IUIA

    uia, api = IUIA(), IUIA().UIA_dll
    request = uia.iuia.CreateCacheRequest()
    wanted = [api.UIA_ControlTypePropertyId, api.UIA_NamePropertyId, api.UIA_AutomationIdPropertyId,
              api.UIA_BoundingRectanglePropertyId, api.UIA_IsEnabledPropertyId,
              api.UIA_IsValuePatternAvailablePropertyId, api.UIA_ValueValuePropertyId, api.UIA_ValueIsReadOnlyPropertyId]
    for number in wanted:
        request.AddProperty(number)
    request.TreeScope = api.TreeScope_Subtree
    request.TreeFilter = uia.iuia.ControlViewCondition
    top = root.element_info.element.BuildUpdatedCache(request)

    records, stack = [], [(top, None, 0, 0)]
    while stack:
        if len(records) >= limit:
            return records, True
        element, parent, level, index = stack.pop()
        rect = element.CachedBoundingRectangle
        has_value = bool(element.GetCachedPropertyValue(api.UIA_IsValuePatternAvailablePropertyId))
        value = element.GetCachedPropertyValue(api.UIA_ValueValuePropertyId) if has_value else None
        record = {"control_type": uia.known_control_type_ids.get(element.CachedControlType, ""),
                  "name": " ".join((element.CachedName or "").split()), "automation_id": element.CachedAutomationId or "",
                  "rect": [rect.left, rect.top, rect.right, rect.bottom], "enabled": bool(element.CachedIsEnabled),
                  "has_value_pattern": has_value, "value_length": len(value or "") if has_value else None,
                  "read_only": bool(element.GetCachedPropertyValue(api.UIA_ValueIsReadOnlyPropertyId)) if has_value else None,
                  "id": len(records), "parent": parent, "level": level, "index": index}
        if include_values:
            record["value"] = value
        records.append(record)
        children = element.GetCachedChildren() if level < depth else None
        if children:
            stack.extend((children.GetElement(i), record["id"], level + 1, i)
                         for i in reversed(range(children.Length)))
    return records, False
