"""Find the running UltraTax process, its windows and the focused element (Windows only).

The spike never launches or signs in to UltraTax: a person does that, and these helpers attach to
what is already on screen.
"""
import time
import ctypes
from ctypes import wintypes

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


def focus_within(pids: set, seconds: float = 20):
    """The focused element, after waiting while none of `pids` has the keyboard: Windows shows no focus for a
    moment when the Remote Desktop picture stops. Only waits, never brings it back. Returns the last one seen."""
    desktop_ready()
    until = time.time() + seconds
    while True:
        try:
            info = focused_info()
            if info.process_id in pids or time.time() > until:
                return info
        except Exception:  # comtypes raises its own errors while nothing can be read
            if time.time() > until:
                raise
        time.sleep(0.5)


def parent_infos(info, limit: int = 40) -> list:
    """The parents of an element info, from the nearest outwards. Stops where one cannot be read."""
    found = []
    while len(found) < limit:
        try:
            info = info.parent
        except Exception:  # noqa: BLE001 - the element is gone or does not answer
            break
        if info is None:
            break
        found.append(info)
    return found


def infos_at(x: int, y: int) -> list:
    """The innermost element on screen at a point, then its parents outwards."""
    from pywinauto.uia_element_info import UIAElementInfo

    info = UIAElementInfo.from_point(x, y)
    return [info] + parent_infos(info)


def is_minimized(handle: int) -> bool:
    return bool(ctypes.windll.user32.IsIconic(wintypes.HWND(handle)))


def menu_bar_point(handle: int, index: int, name: str):
    """The screen point of entry `index` of a window's menu bar, or None when the entry is not
    called `name` or is not what lies at that point.

    UltraTax is not DPI aware: at a display scaling other than 100% UI Automation reports its menu
    bar at unscaled coordinates, which belong to another menu. Windows itself knows the real ones."""
    user32 = ctypes.WinDLL("user32")
    user32.GetMenu.argtypes = [wintypes.HWND]
    user32.GetMenu.restype = wintypes.HMENU
    user32.GetMenuStringW.argtypes = [wintypes.HMENU, wintypes.UINT, wintypes.LPWSTR, ctypes.c_int, wintypes.UINT]
    user32.GetMenuItemRect.argtypes = [wintypes.HWND, wintypes.HMENU, wintypes.UINT, ctypes.POINTER(wintypes.RECT)]
    user32.MenuItemFromPoint.argtypes = [wintypes.HWND, wintypes.HMENU, wintypes.POINT]

    menu = user32.GetMenu(handle)
    if not menu:
        return None
    text = ctypes.create_unicode_buffer(256)
    user32.GetMenuStringW(menu, index, text, len(text), 0x400)  # MF_BYPOSITION
    label = text.value.split("\t")[0].replace("&", "").strip()
    rect = wintypes.RECT()
    if not label or label != name or not user32.GetMenuItemRect(handle, menu, index, ctypes.byref(rect)):
        return None
    point = wintypes.POINT((rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2)
    if user32.MenuItemFromPoint(handle, menu, point) != index:
        return None
    return point.x, point.y


def handle_at(x: int, y: int) -> int:
    """The top-level window on screen at a point."""
    user32 = ctypes.WinDLL("user32")
    user32.WindowFromPoint.argtypes = [wintypes.POINT]
    user32.WindowFromPoint.restype = wintypes.HWND
    user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    user32.GetAncestor.restype = wintypes.HWND
    return user32.GetAncestor(user32.WindowFromPoint(wintypes.POINT(x, y)), 2)  # GA_ROOT


def visible_windows(pids: set) -> list:
    """(handle, class, title) of every window of `pids` that is on screen, dialogs included. Fast enough
    to ask before every key. Tooltips, drop-down lists and windows without a size are left out."""
    user32 = ctypes.WinDLL("user32")
    found = []

    def visit(handle, _):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(wintypes.HWND(handle), ctypes.byref(owner))
        if owner.value not in pids or not user32.IsWindowVisible(wintypes.HWND(handle)):
            return True
        kind, title, rect = ctypes.create_unicode_buffer(256), ctypes.create_unicode_buffer(256), wintypes.RECT()
        user32.GetClassNameW(wintypes.HWND(handle), kind, 256)
        user32.GetWindowTextW(wintypes.HWND(handle), title, 256)
        user32.GetWindowRect(wintypes.HWND(handle), ctypes.byref(rect))
        quiet = "tooltip" in kind.value.lower() or kind.value == "ComboLBox"
        if not quiet and rect.right > rect.left and rect.bottom > rect.top:
            found.append((handle, kind.value, title.value))
        return True

    callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)(visit)
    user32.EnumWindows(callback, 0)
    return found


def menu_items(handle: int) -> list:
    """(id, state) of every item of an open popup menu. UltraTax draws some menus itself: those have no text."""
    user32, menu = _menu(handle)
    return [(user32.GetMenuItemID(menu, i), user32.GetMenuState(menu, i, 0x400))
            for i in range(user32.GetMenuItemCount(menu))]


def menu_point(handle: int, index: int):
    """The middle of a menu item on screen, or None when it is not certain. UltraTax reports item places at 100%
    scaling while its windows are drawn at 125%; the menu itself is asked what lies at the place."""
    user32, menu = _menu(handle)
    item, window = wintypes.RECT(), wintypes.RECT()
    user32.GetWindowRect(wintypes.HWND(handle), ctypes.byref(window))
    if not user32.GetMenuItemRect(None, menu, index, ctypes.byref(item)) or item.left + item.right <= 0:
        return None
    x, y = (item.left + item.right) // 2, (item.top + item.bottom) // 2
    if user32.MenuItemFromPoint(None, menu, wintypes.POINT(x, y)) != index:
        return None
    scale = (window.left + window.right) / (item.left + item.right)
    known = [k for k in (1.0, 1.25) if abs(scale - k) < 0.02]
    if not known:
        return None
    x, y = round(x * known[0]), round(y * known[0])
    return (x, y) if window.left < x < window.right and window.top < y < window.bottom else None


def _menu(handle: int):
    user32, pointer = ctypes.WinDLL("user32"), ctypes.c_void_p
    user32.SendMessageW.restype = pointer
    user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, pointer, pointer]
    user32.GetMenuItemCount.argtypes = [pointer]
    user32.GetMenuItemID.argtypes = [pointer, ctypes.c_int]
    user32.GetMenuState.argtypes = [pointer, wintypes.UINT, wintypes.UINT]
    user32.GetMenuItemRect.argtypes = [wintypes.HWND, pointer, wintypes.UINT, ctypes.POINTER(wintypes.RECT)]
    user32.MenuItemFromPoint.argtypes = [wintypes.HWND, pointer, wintypes.POINT]
    return user32, user32.SendMessageW(handle, 0x1E1, None, None)  # MN_GETHMENU


def desktop_ready(seconds=600) -> bool:
    """Whether Windows draws this desktop, waiting up to ten minutes for it. It stops while Remote Desktop is minimized:
    nothing can be clicked, typed or photographed then."""
    import ctypes
    import time
    from ctypes import wintypes

    until = time.time() + seconds
    while not ctypes.windll.user32.GetCursorPos(ctypes.byref(wintypes.POINT())):
        if time.time() > until:
            return False
        time.sleep(0.5)
    return True


def click(point: tuple) -> None:
    """A click that stops the script, instead of failing on it, when the session has no screen to click on."""
    import pywintypes
    from pywinauto import mouse

    from spike.interest import Stop

    try:
        mouse.click(coords=point)
    except pywintypes.error as error:
        raise Stop("the screen is gone: the Remote Desktop window was minimized or closed") from error
