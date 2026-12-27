# Exploring UltraTax 2026

Instructions for the coding agent that explores UltraTax CS 2026 on the test machine. Nobody has
mapped this application yet: your job is to find out how it works and write it down in `atlas/`,
so that deterministic data-entry code can be written from your notes later.

You do not enter data in this phase. You look, move around and record.

## Before you start

A person has opened UltraTax, signed in and opened the **test client**. `explore.json` (copied from
`explore.example.json`) names that client in `allowed_clients`. Run:

```powershell
.venv\Scripts\python explore.py windows
```

If it does not report a main window, stop and tell the person: either the wrong client is open, or
UltraTax 2026 does not show the client in its window title and the check in `explore.py` has to be
adapted by a person first. Do not edit `spike/guard.py`, `explore.py` or `explore.json` yourself.

## Your tools

| Command | What it does |
|---|---|
| `explore.py windows` | Lists the windows and where the keyboard focus is. |
| `explore.py look --label NAME [--find TEXT] [--values]` | Reads one window and prints its controls, numbered. Full reading saved under `sessions/looks/`. |
| `explore.py shot --label NAME` | Saves a screenshot under `sessions/shots/`. Read the PNG when the control list is not enough. |
| `explore.py click N` | Clicks control N of the **last** look. Look again after every click: the numbers change. |
| `explore.py key tab --times N` | Sends tab, shift+tab, esc, arrows, pgup, pgdn, home or end, and prints where the focus lands. |

Menus only show their items once opened: click the menu, look, then `key esc` to close it.

## The rules

- A line that starts with `REFUSED:` is a finding, not an obstacle. Write down what was refused and
  why in `atlas/open-questions.md`, then move on. Never look for another way to do the same thing.
- If a dialog appears that you did not expect, `look` and `shot` it, record it in
  `atlas/dialogs.md`, and leave with `key esc` or its Cancel button. If it does not go away, stop.
- If the window title stops naming the test client, stop.
- Values are masked to their last four digits before you see them. Never try to recover a full
  number, and never copy a value into the atlas: record the field, not what is in it.
- Use only `explore.py` to touch UltraTax. No other automation, no scripts of your own that click
  or type.

## What to find out

Work through these in order. Each one ends in a file under `atlas/`.

1. **Layout** (`atlas/layout.md`): the areas of the main window (menu bar, toolbar, folder or form
   tree, input area, status bar), and where the open client, the tax year and the current form and
   unit are shown. Which of these can be read as text, which only from a screenshot.
2. **Menus** (`atlas/menus.md`): every menu and its items, with shortcut keys, including the items
   that were refused. Look in particular for anything that replaces Source Data Entry: an import,
   Data Sharing, Updates.
3. **Navigation** (`atlas/navigation.md`): how to get from the main window to each input screen
   (W-2, 1099-INT, 1099-DIV, 1099-R, 1099-B, 1098, K-1 and whatever else the tree offers), as
   exact steps. How units of the same form are listed and switched. What is on screen when a form
   has no unit yet.
4. **Screens** (`atlas/screens/<form>.md`, one per input screen): every field with its label,
   control type, AutomationId, whether its value can be read, whether it is read-only (calculated),
   and the Tab order. Note fields that have no AutomationId or share one.
5. **Stability** (`atlas/stability.md`): leave a screen, come back, look again, and compare the
   two readings with `compare_dumps.py`. Do the ids survive? Do they survive switching units?
6. **Checks** (`atlas/checks.md`): how code could verify, before and after typing, that it is in
   the right client (name, last four of the SSN), the right form and the right unit, and how it
   could read a field back.
7. **Open questions** (`atlas/open-questions.md`): everything you could not find out without
   changing data - when a typed value is saved, whether there is an undo, how a unit is added,
   what happens on duplicate entry - and every refusal. These are decided with a person.

Write facts you observed, with the look or screenshot file that shows them. Mark guesses as guesses.
