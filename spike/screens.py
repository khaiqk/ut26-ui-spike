"""Enter a form that is one input screen of plain fields, such as SSA-1099: read it all, compare, type, read back.

No UltraTax in here, as in w2.py, whose Entry and matches() it shares. A Layout says where the screen is and which
fields Tab does not come to. Fields are known by id only.
"""
from dataclasses import dataclass, field

from spike.interest import Stop
from spike.w2 import Entry, Focus, matches  # noqa: F401  (Focus and Entry are part of what callers use)

MAX_TABS = 130
STILL = 320  # a click this far below the top of the screen, or less, does not make UltraTax scroll


@dataclass(frozen=True)
class Layout:
    name: str          # as in "Input screen NAME: ..."
    folder: str        # in the tree
    tab: str           # above the input area
    top: str           # section tab that leads to the first section
    # anchor -> {field: way from the middle of the anchor to the field, in pixels at 125% scaling}, for fields
    # that Tab does not come to. The id is checked after every click.
    beside: dict = field(default_factory=dict)
    # Fields that UltraTax works out and that may be typed over with the amount on the form.
    type_over: tuple = ()
    # Fields that may hold something the form does not mention, such as a unit number.
    ignore: tuple = ()


def _to_top(screen) -> Focus:
    """Go to the top. Now and then that click is lost and the keyboard stays where it was: then click once more."""
    try:
        before = screen.focus().field
    except Stop:  # not in a field yet, for instance still in the tree: the click leads there
        before = None
    screen.go_to_top()
    if screen.focus().field == before:
        screen.go_to_top()
    return screen.focus()


def visit(screen, layout: Layout, wanted, handle) -> set:
    """Walk through the screen from its top with Tab and call handle(focus) on every field, then click the ones
    of `wanted` that Tab passed by. handle returns True when it moved on by itself. Returns what was not reached."""
    left = set(wanted)
    clicked = {f for beside in layout.beside.values() for f in beside}
    for _ in range(2):  # UltraTax can answer a Tab so late that the walk seems to be at its end: then once more
        focus, buttons = _to_top(screen), 0
        for _ in range(MAX_TABS):
            moved = False
            if focus.field:
                left.discard(focus.field)
                moved = handle(focus)
            last, focus = focus.field, screen.focus() if moved else screen.forward()
            buttons = 0 if focus.field else buttons + 1
            if focus.field and focus.field == last or buttons > 8:  # the last stop can be a button
                break
        if not left - clicked:
            break
    for anchor, beside in layout.beside.items():
        points = None  # where the fields are, while the screen stays where it was
        for target in sorted((f for f in beside if f in left), key=lambda f: beside[f][1]):
            if points:
                focus = screen.click_field(points[target], target)
                if focus.field != target:
                    raise Stop(f"a click for field {target} reached {focus.field}")
                left.discard(target)
                if handle(focus) or beside[target][1] > STILL or screen.focus() != focus:
                    points = None
                continue
            focus = _to_top(screen)
            at_top = focus.field == anchor
            for _ in range(MAX_TABS):
                if focus.field == anchor:
                    break
                last, focus = focus.field, screen.forward()
                if focus.field and focus.field == last:
                    break
            if focus.field != anchor:
                break  # another anchor may do
            found = screen.places(beside)
            focus = screen.click_field(found[target], target)
            if focus.field != target:
                raise Stop(f"a click for field {target} reached {focus.field}")
            left.discard(target)
            # After typing, a list may hang open, and the next click would only close it: start from the top again.
            if not handle(focus) and at_top and beside[target][1] <= STILL and screen.focus() == focus:
                points = found
    return left


def read(screen, layout: Layout, entries: dict) -> dict:
    """Field -> value of the whole screen. Raises Stop when a field of the form cannot be reached."""
    values = {}
    places = {f for beside in layout.beside.values() for f in beside}
    left = visit(screen, layout, set(entries) | places, lambda focus: values.update({focus.field: focus.value.strip()}))
    if left & set(entries):
        raise Stop("cannot be reached: " + ", ".join(entries[f].label for f in sorted(left & set(entries))))
    return values


def compare(layout: Layout, entries: dict, values: dict) -> tuple:
    """(fields that already hold what the form says, texts about fields that hold something else)."""
    settled, wrong = set(), []
    for number, value in sorted(values.items()):
        entry = entries.get(number)
        if not value or number in layout.ignore and entry is None:
            continue
        if entry and matches(entry, value):
            settled.add(number)
        else:
            wrong.append(f"{entry.label if entry else f'field {number}'} holds {value!r}, "
                         f"the form says {entry.text if entry else 'nothing'!r}")
    return settled, wrong


def enter(screen, layout: Layout, entries: dict, values: dict, report=print) -> None:
    """Type what `values`, the reading before, does not hold yet. Raises Stop before the first key on a conflict."""
    settled, wrong = compare(layout, entries, values)
    if wrong:
        raise Stop("the screen does not agree with the form: " + "; ".join(wrong))
    pending = {f: e for f, e in entries.items() if f not in settled}

    def handle(focus):
        entry = pending.get(focus.field)
        if entry is None:
            return False
        value, moved = focus.value.strip(), False
        if focus.read_only:
            raise Stop(f"{entry.label} is read-only")
        if value and matches(entry, value):
            report(f"  {entry.label}: worked out by UltraTax, as on the form")
        elif value and focus.field not in layout.type_over:
            raise Stop(f"{entry.label} holds {value!r} by now: not overwritten")
        else:
            shown = screen.type_text(focus.field, entry.text, over=focus.value)
            if not matches(entry, shown):
                raise Stop(f"{entry.label}: typed {entry.text!r}, the field shows {shown!r}")
            if value:
                screen.accept_overrule({focus.field: entry}, leave=True)
                moved = True
            report(f"  {entry.label}: typed" + (f" over the {value} that UltraTax had worked out" if value else ""))
        del pending[focus.field]
        return moved

    left = visit(screen, layout, set(pending), handle)
    if left or pending:
        raise Stop("not reached: " + ", ".join(entries[f].label for f in sorted(left | set(pending))))


def verify(screen, layout: Layout, entries: dict, report=print) -> list:
    """Read the screen again. Raises Stop on a difference; returns fields filled although nothing was typed there."""
    values = read(screen, layout, entries)
    for number, entry in entries.items():
        if not matches(entry, values.get(number, "")):
            raise Stop(f"{entry.label}: expected {entry.text!r}, the field shows {values.get(number, '')!r}")
    report(f"  {len(entries)} fields read back")
    return sorted(f for f, v in values.items() if v and f not in entries and f not in layout.ignore)
