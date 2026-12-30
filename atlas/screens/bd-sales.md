# Statement "Capital Gains and Losses" (S button of Schedule for detail on B&D, for 1099-B)

Read on 2026-12-30, opened by a person. Source: look and shot `20261230-0544*-stmt-sales`. The statement was empty.

Same kind of grid as [bd-interest.md](bd-interest.md): `#ultraGrid1`, every cell readable at any time. One row per sale.

## Columns

First line of a row:

| Cell id | Column | Notes |
|---|---|---|
| 1 | TSJ | drop-down |
| 2 | 8949 Box | see the codes below |
| 3 | 1099B Errors | meaning not known |
| 4 | Type | see the codes below |
| 5 | Quantity Sold | |
| 6 | Stock/Other Symbol | |
| 7 | Desc | |
| 8 | Date Acq'd | digits, or V, which UltraTax turns into "Various" (tried 2026-12-31). Other letters are dropped |
| 9 | Date Sold | |
| 10 | 1=S,2=L 3=28% | READ-ONLY, grey. Guess: worked out from the dates |
| 11 | Force | 1 short-term, 2 long-term; needed with "Various", where column 10 goes on showing 1 (vendor: form-8949-substitute-paper-copy) |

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

## Codes (read 2026-12-30 from the lists that F4 drops down, shots `cd-8949box`, `cd-type`)

- 8949 Box: A/D reported on 1099-B, basis reported; B/E the same, basis not reported; C/F not reported on a 1099-B or
  1099-DA; G/J, H/K and I/L the same three for digital assets; X Schedule D line 1a or 8a, basis reported, no adjustments.
- Type: B business, C collectible, M money market with floating NAV, N nonbusiness, S section 1244, V X Y Z section 1202.
- F4 a second time picks the highlighted line: it left N in a blank row. That was removed again.

## What this means for data entry

- **No column names the broker or its EIN.** Which 1099-B a sale came from cannot be read back, so duplicates can only be
  looked for sale by sale (description, dates, quantity, price, cost). Two equal rows may be two real lots.
- **No column says covered or noncovered**: the code in 8949 Box does.
- After typing, Gain -Loss is worked out by UltraTax: comparing its sum with the statement of the broker is a check that
  does not repeat what was typed.
- One total per term instead of every sale: code X, both dates "Various", and Force. Only for sales with their basis
  reported and no adjustment. The script types a total only where the data has it under `totals`: a person decides that.

The same grid opens on Broker, without the column TSJ: see [broker.md](broker.md).

## Tabs of the window

The Dividend Income tab, blank a moment before, was gone here, while Interest Income was still there with its mark. Guess:
only statements with data and the open one get a tab, and the blank row of the dividend statement was not kept.
