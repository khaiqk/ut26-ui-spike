# Statement "Dividend Income" (S button of Dividend income, Ordinary, on B&D, for 1099-DIV)

Read on 2026-12-30, opened by a person. Source: look and shot `20261230-0542*-stmt-dividend`. The statement was empty.

Same kind of grid as [bd-interest.md](bd-interest.md): `#ultraGrid1`, every cell readable at any time.

## Columns

First line of a row:

| Cell id | Column |
|---|---|
| 1 | F S (drop-down) |
| 2 | TSJ |
| 3 | Type Code |
| 4 | Payer |
| 5 | Ordinary Dividend |
| 6 | Qualified Dividend |
| 7 | Total Cap Gain |
| 8 | Sec. 1250 |
| 9 | Sec. 1202 |
| 10 | 1202 Excl Code |
| 11 | 28% Cap Gain |

Second line, in a DataGrid below it:

| Cell id | Column | Notes |
|---|---|---|
| 12 | Tax Exempt Amount | |
| 13 | AMT Exempt Div (PAB) | |
| 14 | Sec. 199A Div | |
| 15 | Inv Exp | |
| 16 | Fed W/H | |
| 17 | State W/H | |
| 19 | US Ob ($ or %) | amount or percentage |
| 20 | In-St Muni ($ or %) | amount or percentage |
| 21 | In-St Src % | |
| 22 | State | |
| 23 | State Use | read-only in the row seen, grey |
| 24 | State ID No. | |
| 34 | FATCA | |
| 35 | Do Not Proforma | |

Ids 18 and 25 to 33 are not shown. **No EIN column.**

## Boxes of the 1099-DIV without a column here

- 3, 9, 10 (nondividend and liquidating distributions): B&D points to **Screen Info**. Not opened.
- 7, 8 (foreign tax, foreign country): not among the columns shown. B&D itself has the RIC box and a country, but no
  amount of tax was seen. Where the tax goes is open.
- 2e, 2f (section 897): not seen.

## Things to know

- **The window has a different name depending on what is in it**: "Interest Income" when opened from interest, "Statements
  From B&D" here, with the tabs Interest Income and Dividend Income. Find it by the grid `#ultraGrid1`, and check the tab
  and the column names, not the title.
- **An empty statement opens with a blank row 1**, and without the line "Click here to add new item...". So one row does not
  mean one payer: look at Payer and the amounts.
- **A blank code cell can report one character** (TSJ, FATCA, Do Not Proforma), while the screenshot shows nothing.
  Probably a space: strip before comparing.
- Cell ids differ from the interest statement for the same column (Fed W/H is 10 there, 16 here). Use the column name.
- The blank row seems not to be kept after leaving: see the end of [bd-sales.md](bd-sales.md).

## Seen while typing (2026-12-30, `enter_1099.py`, one made-up form)

- Payer, TSJ, boxes 1a, 1b, 2a, 2b, 4 and 5 went into the blank row 1 and were there after Done and opening the statement again.
- **A field whose statement holds lines opens it on a click, and that can take more than 3 seconds.** Ctrl+E sent meanwhile opened it
  a second time after Done. Wait before trying another way.
