# Statement "Interest Income" (S button of Interest income on B&D, for 1099-INT)

Read on 2026-12-30, opened by a person. Source: look and shot `20261230-0539*-stmt2-interest`. One row, no amounts.

A Window "Interest Income" inside the main window, with a grid `#ultraGrid1`. **Unlike the input screens, every cell is
readable at any time**, not only the active one: each row is a DataItem, each cell an Edit named after its column.

## Columns

| Cell id | Column | Notes |
|---|---|---|
| 1 | F S | drop-down; meaning not established (federal/state?) |
| 2 | TSJ | |
| 3 | Type Code | codes not known |
| 4 | Payer | name only |
| 5 | Interest Income | |
| 6 | Tax Exempt | |
| 7 | AMT Int Income (PAB) | |
| 8 | Early W/D Penalty | |
| 9 | Inv Exp | |
| 10 | Fed W/H | |
| 11 | State W/H | |
| 13 | US Ob ($ or %) | amount or percentage: how the two are told apart is not known |
| 14 | In-State Muni ($ or %) | same |
| 15 | In-State Source % | |
| 16 | State | |
| 17 | State Use | read-only in the row seen, grey |

Second line of the same row (a DataGrid below it, open here):

| Cell id | Column |
|---|---|
| 18 | State ID No. |
| 19 | OID Box |
| 27 | FATCA |
| 28 | Do Not Proforma |

Ids 12 and 20 to 26 are not shown. Guess: hidden columns, to be found in the menu Column.

## Rows

- DataItem `#0` is the first row. DataItem `#-1` below it is the empty line "Click here to add new item...". A second
  `#-1` at the bottom holds the totals (Text, not Edit). Tell them apart by the kind of their cells.
- The status bar of the window repeats the content of the row's payer.

## What this means for data entry

- **There is no EIN column.** A payer can only be recognised by name, TSJ and amounts. The EIN of a 1099-INT has no
  place among the columns shown.
- **The row that was there has a payer and TSJ but no amounts.** Guess: carried over from last year (proforma). Code
  must fill such a row, not add a second one for the same bank.
- The box on B&D was empty although the S is red: red means the statement has a row, not that there is an amount.
- The window has Done `#1` and a title bar Close, no Cancel. Whether Close drops changes is not known.
- Add (Ctrl+A), Insert (Ctrl+I), Delete (Ctrl+D), Cut and Paste are in the toolbar: none was used.

## Seen while typing (first test, 2026-12-30, shot `20261230-0604*-after-type`)

Three made-up whole-dollar amounts were typed into the row with `enter_1099_int.py`: Interest Income, Early W/D Penalty, Fed W/H.

- Click on the cell, type the digits, Tab: the value can be read back at once, before Done. No dialog came up.
- An amount is shown with a comma for thousands and without cents. **UltraTax keeps no cents**: 842.37 was shown as 842.
- The totals line at the bottom followed each amount. No other cell of the row changed.
- Typed values are black, the ones that were there before blue. The mark on the tab went from blue to black. Guess: blue means
  carried over from last year.
- **Done keeps the values**: after a person pressed Done and opened the statement again, `confirm` found the same row with the
  same amounts. Whether they survive closing the client was not tested.
- Asked for the same form again, both layers stopped it: the ledger (duplicate) and the statement (in-ultratax).
- Not known yet: what the box on B&D shows afterwards, and how the entry reaches the return.

## Adding a row (2026-12-30, `enter_1099.py`)

- A click on "Click here to add new item..." makes row 2 at once, **in another place than the line that was clicked**: the second
  line of cells of row 1 closes and the rows move up. Read the places again before typing.
- **Only the active row shows its second line of cells** (State ID No. and so on). A click into a row makes it active.
- The line for adding is gone while the new row is blank. A row left blank is dropped by Done.
- Payer, TSJ, amounts, State and State ID took plain typing and Tab. All was there after Done and opening the statement again.
