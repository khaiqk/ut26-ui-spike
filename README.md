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
- A click is made only if the control that was judged is what UI Automation (for the menu bar: Windows)
  finds at that point. A minimized window is never clicked.
- Only tab, shift+tab, esc and the arrow and paging keys can be sent. Nothing types text. Arrow and
  paging keys are refused on a combo box and on the text box or list inside one.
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

## Typing a test 1099-INT

`enter_1099_int.py` is the only script here that types values, first run on the test client on 2026-12-30
(three amounts, all read back, and still there after Done). It fills one
row of the statement Interest Income that already names the payer and has no amounts. It adds no rows, overwrites
nothing, corrects nothing, and leaves Done to a person. Back the test client up first.

```
# a person opens the statement: Income > B&D, S button of Interest income
python enter_1099_int.py plan    --client "<as in the title>" --payer-from-row 1
python enter_1099_int.py type    --client "<as in the title>" --payer-from-row 1 --approved-by <initials>
# the person checks the row, presses Done and opens the statement again
python enter_1099_int.py confirm --client "<as in the title>" --payer-from-row 1
```

After a stop in the middle the entry stays open and blocks that form. A person clears the row by hand, then runs
`abandon`. Boxes 1, 2, 4 and 5 are supported; a form with any other amount is refused as a whole.

## Typing a whole test W-2

`enter_w2.py` entered three made-up W-2s on the test client on 2026-12-30 and read all of them back. The first two took
stops and `resume`; the third (`samples/w2-fake-3.json`, two states) went in with one run of `type`, in 202 seconds.
Boxes 3 to 6 and 16 are the only places where it types over something: figures that UltraTax worked out itself and that
differ from the form. It then presses OK on the Overrule notice about them.

It opens Income > W2, presses Add Unit, types every box of `samples/w2-fake.json` into the blank unit, fills the
statements of boxes 12 and 14 and presses their Done. Then it goes back to the top of the same unit and reads everything
again. It does not leave the screen for that, since W2 then opens on the first unit: whether the values are still there
later has to be checked by a person, on the new unit. `verify` reads the unit that is open, from its top, and opens none itself.
Back the test client up first.

```
python enter_w2.py plan    --client "<as in the title>"                             # opens and reads the W-2s, types nothing
python enter_w2.py type    --client "<as in the title>" --approved-by <initials>
python enter_w2.py resume  --client "<as in the title>" --approved-by <initials>  # go on in the open, half-typed unit
python enter_w2.py verify  --client "<as in the title>"                             # after a stop, if the form is complete
python enter_w2.py abandon --client "<as in the title>"                             # after a person deleted the unit
```

Not typed: box 9 (no field), the Ohio
fields, and the employee's name, SSN and address, which UltraTax wants only when they differ from screen 1040.

Before anything is typed, `plan` and `type` open every W-2 unit already there, whoever entered it, and read EIN, name
and boxes 1 and 2. The same employer with the same amounts always stops. These stop too, until a person has looked and
passes `--units-checked`: the same employer with other or no amounts, a unit without EIN and name, and units that cannot
be listed. A unit carried over from last year stops too: add `--carried` to fill it in instead of adding another.

With `--carried` (also for `plan`, `resume` and `verify`) the script opens the one unit with the same EIN and person and
no amounts, reads all of it, and compares it with the form **before anything is typed or recorded**. Whatever is there
and right stays. Anything else that is filled, such as an old address or a tick the form does not have, stops it with a
list: a person corrects the unit and runs it again. In boxes 12 and 14 a line of last year gets its amount; a line that is
not on the form stays without one and is reported, and a box 14 line linked to another form stops. The reading was tried
on carried-over units on 2026-12-30, and one was filled in whole and read back, after one stop at box 3 and `resume`.

Qualified tips and overtime are two rows on another screen, linked to the W-2, and `enter_schedule_1a.py` enters them after
the W-2 is in UltraTax, from the same file (`samples/w2-fake-7.json`). Code TT of box 12 is the overtime. Code TP is all cash
tips, so the file has to say in `qualified_tips` how much of it qualifies, with the occupation code of box 14b.

`enter_1099.py` does the same for one 1099-INT, 1099-DIV or 1099-G: it opens the screen and the statement itself, fills in last year's
row of the payer or adds one, presses Done, opens the statement again and reads the row back. Boxes: INT 1 to 6, 8 to 13, 17;
DIV 1a to 2d, 3 to 7, 9, 10, 12, 13, 16; G 1, 2, 4 to 9 and
the state tax, box 11 or, on the form of December 2026, 12 (where each goes: `atlas/screens/bd-boxes.md`, `1099-g.md`). A form with any other box is refused whole. Amounts are typed in whole
dollars, since UltraTax keeps no cents. `resume` goes on in a row that a stop left half-typed.

A 1099-G with box 7 or 9 also needs `farm`, the description of a unit that is already in the folder Farm; box 8 is `"trade_or_business": true`.

A form with foreign tax also needs `foreign_income`, which a 1099 does not show and a person has to say: `"all"`, or amounts such as
`{"interest": 120}` or `{"ordinary": 870, "qualified": 690, "capital_gain": 110}`. On a consolidated form it is given for `int` and `div` apart.

`enter_form.py` enters a form that is one screen of plain fields, so far the SSA-1099. Every person gets a unit; a second form of the same person is left to a person.

`enter_broker.py` enters a consolidated 1099 as one unit of Income > Broker: EIN, payer, account and person, the interest
and dividend statements (boxes as above; 3, 9 and 10 of the 1099-DIV go to a record that does not reach the return), margin interest, and **every sale as its own row**. It compares the gain and the
short or long term that UltraTax works out with the form. A purchase date can be "Various" if the term is
given; `digital` marks a digital asset; `totals` types one line per term for sales with a reported basis and no adjustment,
which a person decides. Refused: 1099-MISC and OID parts, negative amounts. The unit is found by EIN and account, so two accounts at one broker are two units.
A sale takes about a minute, so a statement with hundreds of sales is not practical yet.

`enter_k1.py` enters a K-1 of a Form 1065, 1120S or 1041 as one unit over its screens (K1 to K1-6 and K1QBI, or K1T to K1TQBI). It reads EIN and
person of every unit, fills in the one of this entity that has no amounts, or adds one. The data must hold `passive_code`
and `niit_code`, which are not on a K-1: a person decides them. Investment income (box 20A, 17A or 14E) is worked out by
UltraTax and only reported. Foreign taxes need `foreign` (from the K-3), a basis is entered only when a person gives it under
`basis`. The amount at risk goes under `at_risk` in the same way. Not entered: shares of profit and capital, state amounts. Boxes that
have a place are listed in `atlas/screens/k1-more.md` and `k1t.md`; any other box refuses the form, unless the data name it
under `person_handles`: then it is not typed, and the script says that a person has to. Boxes that are lines of a statement
(other income, other deductions, recapture) need `details`: a description or a type code that a person gives.


### Forms of the web portal

[PORTAL-DATA.md](PORTAL-DATA.md) (in Vietnamese) tells the portal's developers what to send for each form and what to ask a
person; `portal_examples/` holds a made-up file per form that the tests check.

`portal.py convert FILE` turns a form of the portal into the data the entry scripts read, in `sessions/portal/`. It lists what
the portal does not say and what has no place; until both are settled the scripts refuse the result. What a person decides
goes into a JSON file for `--answers`. `portal.py boxes FILE` shows box by box what the scripts would do. Neither touches
UltraTax. The table for the ten test forms is in `BANG-PORTAL.md`. A 1099-R is typed by `enter_form.py`;
three forms with made-up data were typed in UltraTax, and `atlas/screens/1099r.md` lists the boxes not tried yet.

`enter_portal.py` does it all in one go: it converts the file and starts the script made for the form.

```
.venv\Scripts\python enter_portal.py check FILE.json --answers ANSWERS.json
.venv\Scripts\python enter_portal.py type  FILE.json --answers ANSWERS.json --client "..." --approved-by XY
```

`check` does not touch UltraTax. `resume` goes on after a stop, once a person has looked at the unit. On 2026-12-31 nine
full made-up forms, one of each kind but the SSA-1099, were entered this way and read back equal. UltraTax crashed once,
during the 1065 K-1, which was then resumed.

## Whose form is it?

Before `plan` and `type` open anything, all five scripts read General > 1040 and compare the recipient with the form data:

```
"person": {"name": "PAT EXAMPLE", "ssn_last4": "0001"}
```

Only the last four digits: a whole number is refused. Another SSN always stops, and so does a form of S or J when the filing status
is not married filing jointly. A name written differently, or missing name or digits, stops until a person has compared
them and adds `--person-checked`. The files in `samples/` have no `person`, because the test client's details do not belong in
git, so they need that flag. `resume` and `verify` do not repeat the check, and `enter_1099_int.py` does not have it. Rules: `spike/person.py`.

## Checks for data entry

Used by the script above. Both modules are plain functions with tests.

- `spike/ein.py`: `check_source` before typing (missing, malformed, SSN format, made-up number, prefix not on the
  IRS list, name and number that disagree with confirmed pairs) and `check_entered` after typing (what the field
  holds against the document). It cannot tell whether the IRS has the number under that name.
- `spike/entries.py`: `Ledger.begin` before the first key, `finish` after reading the form back. It stops on a form
  that was entered before, on one that was started and not finished, on a payer entered both as a consolidated and
  as a single 1099, and on a unit UltraTax already holds. It never skips or removes anything: a person decides.

`Ledger.begin` refuses on any finding until a person approves it; an unfinished entry must be settled first and cannot
be approved. The EIN findings are not part of `begin`: the caller has to run `check_source` and act on them. The ledger is kept in
`ledger/` as keyed hashes; the key belongs in `.env` as `UT26_LEDGER_KEY`.

## Layout

```
dump_screen.py     read the control tree of the UltraTax windows -> dumps/*.json
tab_order.py       record the Tab order of the open screen -> dumps/*-tab-order.json
compare_dumps.py   compare the field ids of two readings
enter_w2.py         add a W-2 unit and enter one whole made-up W-2, reading everything back
enter_schedule_1a.py  link the qualified tips and overtime of a W-2 to it on the screen OtherAdj
enter_1099.py      add or fill in the row of one 1099-INT, 1099-DIV or 1099-G, from opening the screen to reading it back
enter_broker.py    enter one consolidated 1099 with its sales
enter_form.py      enter one form that is an input screen of plain fields: SSA-1099
enter_k1.py        enter one K-1 of a Form 1065, 1120S or 1041
enter_1099_int.py  type one made-up 1099-INT into the open statement, reading every cell back
explore.py         look, screenshot, guarded click and key for the exploring agent -> sessions/
EXPLORING.md       what the exploring agent has to find out and the rules it works under
spike/guard.py     what may be clicked or sent, and masking (pure, tested)
spike/interest.py  what to type into the interest statement and whether it arrived (pure, tested)
spike/w2.py        which field gets which box of a W-2, and whether it arrived (pure, tested)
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
