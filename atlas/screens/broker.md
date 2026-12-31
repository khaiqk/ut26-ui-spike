# Consolidated Broker Statement (screen "Broker")

Read on 2026-12-28. Path: Income > Broker. Shots: `20261228-073145-scr-broker`.

26 stops, in Tab order, from the field that had the focus when the screen opened to the last one, where Tab stays.
"Label as reported" is what UI Automation says; it can be cut or belong to a neighbour. Other labels come from the
screenshots.

| Tab | Section | Field | Control | AutomationId | Notes |
|---|---|---|---|---|---|
| 1 |  | EIN | Edit | 20000 |  |
| 2 |  | Payer's Name | ComboBox | 20001 |  |
| 3 |  | Account number | Edit | 20002 | label as reported |
| 4 |  | Unit (grey) | Edit | 20003 |  |
| 5 | General Information | Include last four digits of account number in payer name on Schedule B | Edit | 20008 | label as reported |
| 6 | General Information | Delete on next year's proforma | Edit | 20009 | label as reported |
| 7 | Interest, Dividend | Interest income (Forms 1099-INT & 1099-OID) | Edit | 20010 |  |
| 8 | Interest, Dividend | Dividend income: Ordinary | Edit | 20011 |  |
| 9 | Interest, Dividend | Dividend income: Qualified Dividends | Edit | 20012 |  |
| 10 | Interest, Dividend | Dividend income: Total Capital Gains | Edit | 20013 |  |
| 11 | Interest, Dividend | Dividend income: Section 1250 | Edit | 20014 |  |
| 12 | Interest, Dividend | Dividend income: Section 1202 | Edit | 20015 |  |
| 13 | Interest, Dividend | Record of nondividend & liquidating distributions (Form 1099-DIV, boxes 3, 9 and 10) | Button | 65535 | S button, opens a statement; not an input |
| 14 | Interest, Dividend | Foreign income/taxes from a mutual fund or other regulated investment company (RIC) | Edit | 20017 | label as reported |
| 15 | Interest, Dividend | Foreign country or possession code/name | ComboBox | 20018 | label as reported |
| 16 | Interest, Dividend | Foreign country or possession code/name | Edit | 20019 | label as reported |
| 17 | Sales Transactions | Proceeds from broker transactions | Button | 65535 | S button, opens a statement; not an input |
| 18 | Sales Transactions | Proceeds from broker transactions | Edit | 20021 | label as reported |
| 19 | Sales Transactions | Cost or other basis | Edit | 20022 | label as reported |
| 20 | Sales Transactions | Basis other than actual cost | Button | 65535 | S button, opens a statement; not an input |
| 21 | Sales Transactions | Net section 1256 contracts loss election | Edit | 20024 | label as reported |
| 22 | Sales Transactions | Aggregate profit (loss) on contracts (Form 1099-B Box 11) | Edit | 20025 | label as reported |
| 23 | Sales Transactions | Form 1099-B Adjustments | Edit | 20026 | label as reported |
| 24 | 1256 Carryback | Section 1256 Carryback | Edit | 20027 | label as reported |
| 25 | Other Miscellaneous Information | (State use only) | Edit | 20028 | label as reported |
| 26 | Other Miscellaneous Information | Margin interest | Edit | 20029 | label as reported |

## Notes

- Ids not met on the way: 20004 to 20007, 20016, 20020, 20023. Some of them are S buttons, others are grey, or Tab skips them.
- Whether the value can be read was checked on the first field and the ComboBoxes only: it can.
- Read on a screen without a unit. "T, S, J" is not reached with Tab: field 20004, found by a click.
- **Statement of Proceeds from broker transactions** (read 2026-12-30, look `20261230-0547*-stmt-broker`, empty): the grid
  Capital Gains and Losses of [bd-sales.md](bd-sales.md), with the same columns and cell ids, **but without TSJ**. The
  person, the EIN and the account come from this screen, so here a sale does belong to a known 1099.
- That statement was read while another program covered UltraTax: the cells of a grid need no focus, unlike the fields.
- **Statements of the interest and dividend boxes** (read 2026-12-30, `st-brint`, `st-brdiv`): the grids of
  [bd-interest.md](bd-interest.md) and [bd-dividend.md](bd-dividend.md) with a column F S instead of TSJ. Tax withheld and
  the other boxes of the 1099-INT and 1099-DIV go there. Tab stops at 20010, 20011 and 20021 while they are blank.
- **Record of nondividend & liquidating distributions**: Tab stops on its S button after 20015, and the button is known by
  its name. The grid has the columns Payer, Year of Distribution, Nondividend Distribution, Cash Liquidation Distribution,
  Noncash Liquidation Distribution and Do Not Proforma. Rows of other years stay as they are. After Done the keyboard is
  back on the button. It is a record only: a person has to compare it with the basis.
- The S button of Basis other than actual cost was not opened.
- The screen says to enter only information not entered elsewhere: the same 1099 must not go to B&D as well.
- Typed on 2026-12-30: a whole made-up form with three sales. **Tab passes by 20010, 20011 and 20021 once they show a
  total**; a click on them opens the statement. A unit whose total Tab passes by therefore holds amounts.
- The date cells take two digits for the year and drop what comes after.
- Esc in a cell leaves the statement and asks "Save changes to statement?". No drops only what was typed since it was opened.
- UltraTax fills in the payer's name from an EIN it knows, and Tab passes the name by. It is then compared, not typed.
- **State tax** (looked up 2026-12-31): the statements of interest and dividends have State, State W/H and State ID No., the one of sales State
  and State W/H but no State ID. Not typed yet on Broker.
- **Market discount** (1099-B box 1f) has no column. The vendor puts it in Adj to G/L with Adj Code D; the sign, and whether UltraTax adds it to the
  interest, are not said. IRS: it lowers the gain and is reported as interest as well.
