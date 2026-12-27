# UT26 UI spike

A throwaway repo to answer one question before any real work starts: **can UltraTax CS 2026's own
input screens be automated through Windows UI Automation?**

UltraTax 2026 no longer has Source Data Entry, so the Push to UltraTax flow in `mitchell_webservice`
has to type into UltraTax's input screens instead. This repo only reads those screens. What is
learned here is rewritten into `mitchell_webservice` later; the code here is not meant to be kept.

## The three questions

| # | Question | Answered by |
|---|---|---|
| 1 | Does each input field have an AutomationId? | `dump_screen.py`: `fields_with_automation_id` against `fields` |
| 2 | Can a field's value be read back? | `dump_screen.py`: `fields_value_readable` |
| 3 | Are the ids the same after the screen is closed and reopened? | `compare_dumps.py` on two readings |

Three times "yes" means an AI can build a field map from the readings and a script can type by id.
A "no" means falling back to screenshots, which is a different project.

## Setup

On the Windows machine that runs UltraTax 2026 (not WSL - UI Automation only sees the signed-in
Windows session), at the same elevation level as UltraTax:

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
```

## Run

Open UltraTax 2026 by hand, sign in, open the **test client** and its 1099-INT input screen. Then:

```powershell
.venv\Scripts\python dump_screen.py --label 1099-int          # questions 1 and 2
.venv\Scripts\python tab_order.py --label 1099-int            # click the first field during the countdown
# close the input screen, open it again
.venv\Scripts\python dump_screen.py --label 1099-int-again
.venv\Scripts\python compare_dumps.py dumps\<first>.json dumps\<second>.json   # question 3
```

If the process is not `utw26.exe`, the script lists the running `utw*.exe` names; pass the right
one with `--process`. A reading that ends "(truncated)" hit `--max-elements`; narrow it with
`--title-contains` or raise the limit.

Tests need neither UltraTax nor Windows: `.venv\Scripts\python -m pytest -q`.

## Exploring with a coding agent

Nobody has mapped UltraTax 2026 yet, so before any field map is drafted a coding agent explores
the application on the test client and writes what it finds to `atlas/`. `explore.py` is the only
way it touches UltraTax:

```powershell
copy explore.example.json explore.json      # then put the test client's id in allowed_clients
.venv\Scripts\python explore.py windows     # must report a main window
.venv\Scripts\python explore.py look --label main
.venv\Scripts\python explore.py click 12    # a control number from the last look
.venv\Scripts\python explore.py key tab --times 5
.venv\Scripts\python explore.py shot --label main
```

Then start the agent in this folder and tell it to follow [EXPLORING.md](EXPLORING.md).

What keeps this safe is in `spike/guard.py`, not in the agent's instructions:

- `click` and `key` are refused unless the main window title names a client from `explore.json`.
- Only navigation controls can be clicked. Checkboxes, radio buttons, combo boxes and their items
  are refused, and so is any control whose name contains a blocked word (delete, save, print,
  e-file, transmit, roll forward, add, OK, yes, ...). `explore.json` can add words, not remove them.
- Inside a dialog the only buttons that can be pressed are Cancel and Close.
- Only tab, shift+tab, esc and the arrow and paging keys can be sent. Nothing types text.
- Names and values are masked to the last four digits of anything shaped like an SSN or EIN.
  Screenshots are **not** masked: the test client must hold made-up data only.
- Every step, including refusals, is appended to `sessions/steps.jsonl` with the screen state
  before and after.

Checked so far on Windows Character Map only, never on UltraTax. Two things to confirm on the
first run there: that the main window title shows the client (the allowed-client check depends on
it), and that clicking a form in the tree does not by itself create a unit.

## Safety rules

- **Test client only.** Never run these with a real client open.
- `dump_screen.py` clicks and types nothing. `tab_order.py` sends the Tab key only, and stops when
  the focus leaves UltraTax.
- Field values are not saved unless `--values` is given. Names and window titles are saved, so
  **read a dump before sharing it**; `dumps/` is git-ignored for that reason.
- No credentials in this repo: signing in is done by hand.
- If this machine also runs the scheduled UltraTax jobs, run the spike outside their hours.

## Layout

```
dump_screen.py     read the control tree of the UltraTax windows -> dumps/*.json
tab_order.py       record the Tab order of the open screen -> dumps/*-tab-order.json
compare_dumps.py   compare the field ids of two readings
explore.py         look, screenshot, guarded click and key for the exploring agent -> sessions/
EXPLORING.md       what the exploring agent has to find out and the rules it works under
spike/guard.py     what may be clicked or sent, and masking (pure, tested)
spike/records.py   element -> dict, summary, comparison (pure, tested)
spike/windows.py   process, window and focus lookups (pywinauto, psutil)
dumps/             readings (local only)
maps/              field maps drafted from the readings (field -> IRS box, typing order)
tests/             tests on fake elements
```

## Next, once the three answers are "yes"

1. Draft `maps/1099-int.json` from the readings and review it against the screen.
2. Add a script that types a test value into each mapped field and reads it back, on the test client.
3. Look at what the readings cannot show: how a second unit is added, which fields UltraTax
   calculates itself, which dialogs come up while typing.
