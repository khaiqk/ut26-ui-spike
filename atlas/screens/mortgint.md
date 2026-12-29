# 1098 (screen "MortgInt", title Home Mortgage Interest)

Read on 2026-12-28. Path: Itemized Deductions > MortgInt. Shots: `20261228-073706-scr-mortgint`.

35 stops, in Tab order, from the field that had the focus when the screen opened to the last one, where Tab stays.
"Label as reported" is what UI Automation says; it can be cut or belong to a neighbour. Other labels come from the
screenshots.

| Tab | Section | Field | Control | AutomationId | Notes |
|---|---|---|---|---|---|
| 1 |  | Unit | Edit | 20000 | READ-ONLY |
| 2 |  | Description of loan/property | Edit | 20001 | label as reported |
| 3 | Home Mortgage Interest Limitations | Loan origination date | Edit | 20003 | label as reported |
| 4 | Home Mortgage Interest Limitations | If refinanced debt, date of initial loan | Edit | 20004 | label as reported |
| 5 | Home Mortgage Interest Limitations | Fair market value of home(s) as of last debt secured | Edit | 20005 |  |
| 6 | Home Mortgage Interest Limitations | No. of months loan was outstanding (if not 12) | Edit | 20006 |  |
| 7 | Home Mortgage Interest Limitations | No. of months home was a qualified home, if different from months loan was outstanding | Edit | 20007 | label as reported |
| 8 | Home Mortgage Interest Limitations | Principal payments made in the year | Edit | 20008 |  |
| 9 | Home Mortgage Interest Limitations | Interest payments made in the year as reported on Form 1098 | Edit | 20009 |  |
| 10 | Home Mortgage Interest Limitations | Interest paid on home equity debt NOT used to buy/build/improve home | Edit | 20010 |  |
| 11 | Home Mortgage Interest Limitations | Points reported on Form 1098 | Edit | 20011 | label as reported |
| 12 | Home Mortgage Interest Limitations | Home mortgage interest not reported on Form 1098 | Edit | 20012 | label as reported |
| 13 | Home Mortgage Interest Limitations | Grandfather debt | Edit | 20019 | label as reported |
| 14 | Home Mortgage Interest Limitations | Grandfather debt | Edit | 20020 | label as reported |
| 15 | Home Mortgage Interest Limitations | Home acquisition/improvement debt | Edit | 20021 | label as reported |
| 16 | Home Mortgage Interest Limitations | Home acquisition/improvement debt | Edit | 20022 | label as reported |
| 17 | Home Mortgage Interest Limitations | Home equity debt used to buy/build/improve home | Edit | 20023 | label as reported |
| 18 | Home Mortgage Interest Limitations | Home equity debt used to buy/build/improve home | Edit | 20024 | label as reported |
| 19 | Home Mortgage Interest Limitations | Home equity debt NOT used to buy/build/improve home | Edit | 20025 | label as reported |
| 20 | Home Mortgage Interest Limitations | Home equity debt NOT used to buy/build/improve home | Edit | 20026 | label as reported |
| 21 | Home Mortgage Interest Limitations | (1 = Average of first and last balance, 2 = Average monthly balance) | ComboBox | 20027 | label as reported |
| 22 | Home Mortgage Interest Limitations | grandfather debt (Force) | Edit | 20028 | label as reported |
| 23 | Home Mortgage Interest Limitations | home acquisition/improvement debt (Force) | Edit | 20029 | label as reported |
| 24 | Home Mortgage Interest Limitations | all types of debt (Force) | Edit | 20030 | label as reported |
| 25 | Home Mortgage Interest Limitations | Form/Schedule, activity, unit and home ID | ComboBox | 20031 | label as reported |
| 26 | Home Mortgage Interest Limitations | Form/Schedule, activity, unit and home ID | ComboBox | 20032 | label as reported |
| 27 | Home Mortgage Interest Limitations | Form/Schedule, activity, unit and home ID | Edit | 20033 | label as reported |
| 28 | Home Mortgage Interest Limitations | Form/Schedule, activity, unit and home ID | Edit | 20034 | label as reported |
| 29 | Home Mortgage Interest Limitations | Elect out of treatment as debt secured by qualified residence | Button | 65535 | S button, opens a statement; not an input |
| 30 | Home Mortgage Interest Limitations | Election history | Button | 65535 | S button, opens a statement; not an input |
| 31 | Home Mortgage Interest Limitations | Delete on next year's proforma | Edit | 20037 | label as reported |
| 32 | Debt Proceeds Tracing Information | Portion of interest from above paid on home equity debt not used to build/improve home | Edit | 20038 | label as reported |
| 33 | Debt Proceeds Tracing Information | Portion of interest from above paid on refinanced debt | Edit | 20039 | label as reported |
| 34 | Debt Proceeds Tracing Information | Interest from above paid on excess refinanced debt reinvested | Edit | 20040 | label as reported |
| 35 | Debt Proceeds Tracing Information | Portion of interest from above paid on loan originating prior to July 1, 1982 | Edit | 20041 | label as reported |

## Notes

- Ids not met on the way: 20002, 20013 to 20018, 20035 to 20036. Some of them are S buttons, others are grey, or Tab skips them.
- Whether the value can be read was checked on the first field and the ComboBoxes only: it can.
- **The screen says: enter Form 1098 EITHER here OR on Screen A, but not in both.** One screen per loan.
- Unit is read-only. "T, S, J" was not reached with Tab. Recipient name, SSN or EIN and address are grey.
- Several debt lines have two boxes with the same reported label: tell them apart by the id.
