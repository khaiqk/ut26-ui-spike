# Which box of a 1099-INT and 1099-DIV goes where

From Thomson Reuters' own tables, read on 2026-12-30, and tried the same day with made-up forms (one run each):
[1099-INT](https://www.thomsonreuters.com/en-us/help/ultratax-cs/1040/interest-and-dividends/form-1099-int-data-entry.html),
[1099-DIV](https://www.thomsonreuters.com/en-us/help/ultratax-cs/1040/interest-and-dividends/form-1099-div-data-entry.html),
[US obligations](https://www.thomsonreuters.com/en-us/help/ultratax-cs/1040/interest-and-dividends/us-obligations-exempt-interest-state-return.html),
[tax-exempt interest](https://www.thomsonreuters.com/en-us/help/ultratax-cs/1040/interest-and-dividends/enter-tax-exempt-interest-reported-on-schedule-b.html),
[foreign interest](https://www.thomsonreuters.com/en-us/help/ultratax-cs/1040/interest-and-dividends/enter-foreign-interest-income.html),
[foreign dividends](https://www.thomsonreuters.com/en-us/help/ultratax-cs/1040/interest-and-dividends/enter-foreign-taxes-paid-divi-inc.html).

| Box | Column | How |
|---|---|---|
| INT 1 and 3 | Interest Income | the sum of both |
| INT 3 | US Ob ($ or %) | again, whole dollars without a decimal point: shown as `215$`. With a decimal point it would be a percentage |
| INT 10 | Interest Income | added to boxes 1 and 3 |
| INT 11 and 12 | a second line of the payer: Type Code 6, Interest Income | the sum of both, as a positive amount |
| INT 8, less 13 | Tax Exempt | includes box 9 |
| INT 9 | AMT Int Income (PAB) | again |
| INT 6 | Foreign Tax Paid | hidden column |
| DIV 12 | Tax Exempt Amount | includes box 13 |
| DIV 13 | AMT Exempt Div (PAB) | again |
| DIV 7 | Foreign Tax Paid | hidden column |
| DIV 3, 9, 10 | General > Info, Record of nondividend & liquidating distributions; for a consolidated 1099 the same record on Broker | a record; the taxable part is a sale that a person enters |

## Bond premium

- From the [help](https://www.thomsonreuters.com/en-us/help/ultratax-cs/1040/interest-and-dividends/nominee-oid-abp-interest-adjustments.html): a second line,
  the code, the adjustment as a positive amount; UltraTax "calculates a subtotal for each code and reports it on Schedule B".
- **The return subtracts it**: seen on Schedule B on 2026-12-31. The total beside Interest income on B&D adds the line like any other (5,574 with it on
  2026-12-30).
- US Ob keeps the whole box 3. The help does not say whether box 12 lowers it. Reported for a person.
- The line is typed code first: after a stop, a line with the payer alone would look like the one for the interest.

## Foreign income

- The globe in the toolbar, right after Sort Descending and without a name, shows the columns: Foreign Amt (If different) for interest;
  Foreign Ord Div, Foreign Qual Div and Foreign Cap Gain for dividends; Foreign Tax Paid and X if Foreign for both.
- UltraTax marked X if Foreign by itself once a foreign tax or amount was typed.
- With the X and no foreign amount, UltraTax takes the **whole** income as foreign. A 1099 does not say how much is, so the form data
  must hold `foreign_income`: `"all"` or the amounts. Without it the form is refused.
- INT 7 and DIV 8, the country: fields of the screen, not columns of the statements. Looked at on 2026-12-31 with Tab, nothing typed:

| Field | B&D, section Int & Div | Broker, section Interest, Dividend |
|---|---|---|
| Foreign income/taxes from a mutual fund or other RIC, a small box | 20007 | 20017 |
| Foreign country or possession, code (ComboBox) | 20008 | 20018 |
| Foreign country or possession, name (Edit) | 20009 | 20019 |

- All were blank, none is read-only, and Tab stops on each. Neither pair has an S button, so there is **one country for all payers
  of B&D**, and one for each unit of Broker. Two 1099s from different countries do not both fit on B&D.
- Diagnostics asks for the country **or** the RIC mark, on B&D, Broker or 1116. A person says which of the two it is.
- Typed on Broker on 2026-12-31: `FR`. UltraTax filled in "France", Tab passed the name by, the RIC box turned grey, and no dialog
  came. Both were there after the client was closed and opened again. One of two equal lines about Form 1116 in Diagnostics went
  away; the other is probably B&D's, where the country is still blank.
- Not tried: the same on B&D. The list of codes was not opened. A 1099 gives a name like FRANCE, not the code.

## Record of Nondividend & Liquidating Distributions

Columns: TSJ, Payer, Year of Distribution, Nondividend Distribution, Cash Liquidation Distribution, Noncash Liquidation Distribution,
Do Not Proforma. On Info the keyboard starts on the first S button; the third one opens it with Ctrl+E.

## Not entered

- In-State Muni: how much tax-exempt income is from the client's own state. Left blank and reported.
- DIV 2e and 2f: not needed for US individuals, says the table. Left out and reported.

## Two states on one form

The vendor's table for the 1099-INT says N/A for the second state; for the 1099-DIV it does not name it. For income divided among states it
wants more lines of the same payer, S in F S for a line that only the state sees. How State W/H is taken from such a line is not said. Not tried.
