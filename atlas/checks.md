# Checks before and after typing

What code can read to know where it is. Everything here was seen while reading; **nothing was typed**, so the
"after" checks are proposals. UltraTax must be in front: otherwise the active field and the status bar are empty.

| Question | Read | Certainty |
|---|---|---|
| Right year and client? | main window title: `2026 UltraTax CS / 1040 [<id and name>] - [Input Screen ...]` | seen in every reading |
| Right SSN? | not found as text outside an input field | **open** |
| Right screen? | name of the active field: `Input screen <screen>: <title>, Section ..., Field ...` | seen on 31 screens; later fields often carry only `Field ...` |
| Right unit? | status bar text 2 (unit name) | seen on W2, K-1, Rent. Without a unit it is a folder description |
| Right field? | AutomationId of the active field, confirmed by status bar `Zip:<id - 20000 + 1>` | no exception seen |
| Right kind of value? | status bar text 5 (`EIN`, `Number`, `X`, `TSJ` ...) | seen |
| Value now in the field? | value of the active control; the name also ends in `data is <value>` | seen on part of the fields |
| No dialog open? | no Window inside the main window other than the one named `Input Screen` (its id changes) | seen with the Overrule, EFIN and Pending Updates notices |

## Suggested order

**Before typing**, stop on the first mismatch:
1. UltraTax in front, not minimized, no dialog.
2. Title names the expected year and client.
3. Screen: right after opening it, before any Tab, the active field's name starts with `Input screen <screen>:`.
4. Unit: status bar text 2 is the expected one.
5. Field: id **and** `Zip` agree with the map in `screens/`. Do not trust the label alone.
6. The field is empty, or holds what is expected. If not, stop: do not overwrite.

**After typing** (untested): leave the field, come back, compare id and value, and check again for a dialog.
For a ComboBox the focus is on an inner `#1001`; the id is on its parent.

## Weak points

- **Two units with the same name** cannot be told apart by status bar text 2. For K-1 and Rent the folder line also
  has a number; for W2 the lines have no name. Reading the EIN field would settle it.
- **The screen name can be stale** just after switching: wait until name and id both fit.
- **The status bar said "No change" while the Overrule notice reported a changed field** (`dialogs.md`), so it
  does not prove that nothing changed.
- Fields Tab skips cannot be reached, so not checked either.
- The last four digits of the SSN: probably readable from the SSN field on screen 1040 (guess). Reading it there
  means moving to that screen first.

## EIN and duplicate forms

The rules are in `spike/ein.py` and `spike/entries.py`. They need two things from UltraTax: the EIN of the open unit,
and the EIN and amounts of every unit there already is.

| Form | EIN of the open unit | All units |
|---|---|---|
| W2 | `#20001`, Tab stops there | **open**: the unit menu has no names, so units cannot be switched |
| 1099R | `#20001` | not seen with several units |
| Broker | `#20000`, account number `#20002` | not seen with data |
| K1 | on screen K1; Tab skips it when filled | unit names are readable in the tree, EINs only one by one |
| B&D, interest | no EIN column in the statement | all rows readable at once: payer name, TSJ, amounts. Compare by name |
| B&D, dividends | no EIN column in the statement | same as interest |
| Broker, sales | on the Broker screen, not in the statement | rows readable; they belong to the open unit |
| B&D, sales | no payer and no EIN column | rows readable, but not whose they are: compare sale by sale |
| MortgInt | no such field found | not seen with data |

Where units cannot be read, pass `units=None`: the check then asks a person instead of reporting that all is well.
