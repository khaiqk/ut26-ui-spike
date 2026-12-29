"""The safety rules of the explorer: what may be clicked, which keys may be sent, what is masked.

Pure functions on the dicts that records.py produces, so every rule is tested without UltraTax.
The rules live here, in code, because the agent that drives the explorer must not be able to talk
its way past them: a refusal is a finding to write down, not an obstacle to work around.
"""
import re
from dataclasses import dataclass

# Words that mean "this changes, sends or destroys something". Matched as whole words, any case.
BLOCKED_WORDS = (
    "delete", "remove", "clear", "reset", "replace", "overwrite", "rename", "add", "new", "insert",
    "save", "accept", "apply", "ok", "yes", "print", "e-file", "efile", "transmit", "send", "submit",
    "roll forward", "proforma", "import", "export", "restore", "backup", "back up", "install",
    "exit", "sign out", "log out", "finalize", "lock", "unlock", "pay",
    "undo", "redo", "cut", "paste", "reassign", "sync", "close client", "email", "repair",
)
# The only buttons that may be pressed inside a dialog: they leave it without deciding anything.
DIALOG_BUTTONS = ("cancel", "close")

# Clicking these moves around the application.
CLICK_TYPES = frozenset({"MenuItem", "TreeItem", "TabItem", "Button", "SplitButton", "Hyperlink",
                         "ListItem", "DataItem", "Edit", "Document"})
# Clicking these, or pressing an arrow key on them, sets a value.
VALUE_TYPES = frozenset({"CheckBox", "RadioButton", "ComboBox", "Slider", "Spinner"})

# What may lie inside a control at the point of a click without being a control of its own.
INERT_TYPES = frozenset({"Text", "Image", "Pane", "Group", "Custom", ""})

KEYS = {
    "tab": "{TAB}", "shift+tab": "+{TAB}", "esc": "{ESC}",
    "up": "{UP}", "down": "{DOWN}", "left": "{LEFT}", "right": "{RIGHT}",
    "pgup": "{PGUP}", "pgdn": "{PGDN}", "home": "{HOME}", "end": "{END}",
}
# Keys that are safe whatever has the focus; the others move a selection.
FOCUS_KEYS = frozenset({"tab", "shift+tab", "esc"})

_SSN = re.compile(r"(?<!\d)\d{3}-\d{2}-(\d{4})(?!\d)")
_EIN = re.compile(r"(?<!\d)\d{2}-\d{3}(\d{4})(?!\d)")
_NINE_DIGITS = re.compile(r"(?<!\d)\d{5}(\d{4})(?!\d)")


@dataclass
class Policy:
    process: str = "utw26.exe"
    # Text that the main window title must contain: the id or name of a client that may be explored.
    allowed_clients: tuple = ()
    blocked_words: tuple = BLOCKED_WORDS
    dialog_buttons: tuple = DIALOG_BUTTONS

    @classmethod
    def from_dict(cls, data: dict) -> "Policy":
        """A policy from explore.json. The file can only add blocked words, never take one away."""
        return cls(
            process=data.get("process", cls.process),
            allowed_clients=tuple(c for c in data.get("allowed_clients", ()) if c.strip()),
            blocked_words=BLOCKED_WORDS + tuple(w.lower() for w in data.get("extra_blocked_words", ())),
            dialog_buttons=tuple(b.lower() for b in data.get("dialog_buttons", DIALOG_BUTTONS)),
        )


def mask(text):
    """`text` with anything shaped like an SSN, an EIN or nine digits reduced to its last four."""
    if not isinstance(text, str):
        return text
    text = _SSN.sub(r"***-**-\1", text)
    text = _EIN.sub(r"**-***\1", text)
    return _NINE_DIGITS.sub(r"*****\1", text)


def mask_record(record: dict) -> dict:
    """The record with its name and value masked."""
    masked = dict(record, name=mask(record.get("name", "")))
    if "value" in masked:
        masked["value"] = mask(masked["value"])
    return masked


def _plain(name: str) -> str:
    """A control's label as a person reads it: no access-key marker, no shortcut, no ellipsis."""
    label = (name or "").replace("&", "").split("\t")[0]
    return " ".join(label.replace("...", " ").replace("\u2026", " ").lower().split())


def blocked_word(name: str, words=BLOCKED_WORDS):
    """The first blocked word that `name` contains as a whole word, or None."""
    label = _plain(name)
    for word in words:
        if re.search(rf"(?<![a-z]){re.escape(word)}(?![a-z])", label):
            return word
    return None


def main_window(titles: list, allowed_clients) -> int | None:
    """Index of the first window whose title names an allowed client, or None."""
    markers = [c.lower() for c in allowed_clients if c.strip()]
    for index, title in enumerate(titles):
        if any(marker in title.lower() for marker in markers):
            return index
    return None


def click_refusal(record: dict, ancestors: list, in_dialog: bool, policy: Policy):
    """Why `record` must not be clicked, or None when the click only moves around.

    `ancestors` are its parents from the top window down; `in_dialog` says it sits in a window
    other than the main one."""
    kind, name = record["control_type"], record.get("name", "")
    if kind in VALUE_TYPES:
        return f"clicking a {kind} sets a value"
    if kind not in CLICK_TYPES:
        return f"a {kind or 'control without a type'} is not a navigation control"
    if record.get("enabled") is False:
        return "the control is disabled"
    above = {a["control_type"] for a in ancestors}
    if "ComboBox" in above:
        return "choosing an item of a ComboBox sets a value"
    if "TitleBar" in above:
        return "title bar buttons close or resize the window; use the esc key to leave a dialog"
    word = blocked_word(name, policy.blocked_words)
    if word:
        return f"the name contains the blocked word '{word}'"
    if kind == "MenuItem" and not _plain(name):
        return "the menu item has no name, so what it does is unknown"
    # Undo lists the changes it would revert by their field name, so the menu's own name counts too.
    for parent in ancestors:
        word = blocked_word(parent.get("name", ""), policy.blocked_words)
        if parent["control_type"] in ("Menu", "MenuItem") and word:
            return f"it is in a menu whose name contains the blocked word '{word}'"
    if kind in ("Button", "SplitButton"):
        if not _plain(name):
            return "the button has no name, so what it does is unknown"
        if in_dialog and _plain(name) not in policy.dialog_buttons:
            return (f"inside a dialog only {', '.join(policy.dialog_buttons)} may be pressed; "
                    "record this dialog for a person to decide")
    return None


def hit_refusal(record: dict, hit: list):
    """Why a click must not be made at a point, or None when it reaches `record`.

    `hit` is what is really on screen there: the innermost control, then its parents outwards.
    The rules judge the control that was asked for, so another one must never receive the click."""
    same = ("control_type", "automation_id", "name")
    for found in hit:
        if all(found[key] == record[key] for key in same):
            return None
        if found["control_type"] not in INERT_TYPES:
            break
    there = f'{hit[0]["control_type"] or "?"} "{hit[0]["name"]}"' if hit else "nothing readable"
    return f"the click would land on {there} instead"


def key_refusal(key: str, focused: dict, ancestors: list):
    """Why `key` must not be sent while `focused` has the keyboard, or None.

    `ancestors` are the parents of `focused`: the text box of a combo box is an Edit, and only its
    parent tells that an arrow key there picks another value."""
    if key not in KEYS:
        return f"'{key}' is not an allowed key (allowed: {', '.join(KEYS)})"
    if key in FOCUS_KEYS:
        return None
    if focused.get("control_type") in VALUE_TYPES:
        return f"'{key}' on a {focused['control_type']} sets a value"
    for above in ancestors:
        if above["control_type"] in VALUE_TYPES or above.get("class_name") == "ComboLBox":
            return f"'{key}' inside a {above['control_type']} sets a value"
    if not ancestors:
        return f"what the focused control belongs to cannot be read, so '{key}' might set a value"
    return None
