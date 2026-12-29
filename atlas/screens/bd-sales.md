# Statement "Capital Gains and Losses" (S button of Schedule for detail on B&D, for 1099-B)

Read on 2026-12-30, opened by a person. Source: look and shot `20261230-0544*-stmt-sales`. The statement was empty.

Same kind of grid as [bd-interest.md](bd-interest.md): `#ultraGrid1`, every cell readable at any time. One row per sale.

## Columns

First line of a row:

| Cell id | Column | Notes |
|---|---|---|
| 1 | TSJ | drop-down |
| 2 | 8949 Box | the codes it takes were not seen |
| 3 | 1099B Errors | meaning not known |
| 4 | Type | codes not known |
| 5 | Quantity Sold | |
| 6 | Stock/Other Symbol | |
| 7 | Desc | |
| 8 | Date Acq'd | how "various" is entered is not known |
| 9 | Date Sold | |
| 10 | 1=S,2=L 3=28% | READ-ONLY, grey. Guess: worked out from the dates |
| 11 | Force | guess: overrides column 10 |

Second line, in a DataGrid below it:

| Cell id | Column | Notes |
|---|---|---|
| 12 | Sales Price | |
| 13 | Cost/ Basis | |
| 14 | Adj to G/L | the only place seen for a wash sale amount |
| 15, 16 | Adj Code, Adj Code 2 | guess: the codes of Form 8949 column (f), such as W |
| 17 | Gain -Loss | READ-ONLY |
| 18, 19 | AMT Cost If Diff, AMT Adj G/L If Diff | |
| 20 | AMT Gain -Loss | READ-ONLY |
| 21, 22 | Fed W/H, State W/H | |
| 25 | Form | meaning not known |
| 26 | Unit | READ-ONLY |
| 29 | State | |
| 30 | State Use | READ-ONLY |
| 33 | 1099B Box 2 | |
| 34 | FATCA | |

Ids 23, 24, 27, 28, 31 and 32 are not shown.

## What this means for data entry

- **No column names the broker or its EIN.** Which 1099-B a sale came from cannot be read back, so duplicates can only be
  looked for sale by sale (description, dates, quantity, price, cost). Two equal rows may be two real lots.
- **No column says covered or noncovered.** Guess: it goes into 8949 Box.
- After typing, Gain -Loss is worked out by UltraTax: comparing its sum with the statement of the broker is a check that
  does not repeat what was typed.
- Entering one total per group instead of every sale: no column for it was recognised. A person decides whether totals
  are allowed and what must be attached.

The same grid opens on Broker, without the column TSJ: see [broker.md](broker.md).

## Tabs of the window

The Dividend Income tab, blank a moment before, was gone here, while Interest Income was still there with its mark. Guess:
only statements with data and the open one get a tab, and the blank row of the dividend statement was not kept.
