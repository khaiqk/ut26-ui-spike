"""Find the running UltraTax process, its windows and the focused element (Windows only).

The spike never launches or signs in to UltraTax: a person does that, and these helpers attach to
what is already on screen.
"""
import psutil


def process_ids(name: str) -> set:
    """Process ids of every running process called `name` (case-insensitive)."""
    wanted = name.lower()
    return {p.pid for p in psutil.process_iter(["name"]) if (p.info["name"] or "").lower() == wanted}


def ultratax_candidates() -> list:
    """Names of running processes that look like UltraTax (`utw*.exe`), to suggest --process."""
    names = {(p.info["name"] or "") for p in psutil.process_iter(["name"])}
    return sorted(n for n in names if n.lower().startswith("utw"))


def top_windows(pids: set) -> list:
    """Every top-level window that belongs to one of `pids`. Dialogs UltraTax owns are nested under
    its main window in UI Automation, so walking these reaches them too."""
    from pywinauto import Desktop

    return [w for w in Desktop(backend="uia").windows() if w.element_info.process_id in pids]


def focused_info():
    """The element that has the keyboard focus, as a pywinauto element info."""
    from pywinauto.uia_defines import IUIA
    from pywinauto.uia_element_info import UIAElementInfo

    return UIAElementInfo(IUIA().get_focused_element())
