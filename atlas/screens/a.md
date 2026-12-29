# Itemized Deductions (screen "A")

Read on 2026-12-28. Path: Itemized Deductions > A. Shots: `20261228-073820-scr-a`.

34 stops, in Tab order, from the field that had the focus when the screen opened to the last one, where Tab stays.
"Label as reported" is what UI Automation says; it can be cut or belong to a neighbour. Other labels come from the
screenshots.

| Tab | Section | Field | Control | AutomationId | Notes |
|---|---|---|---|---|---|
| 1 | Medical Expenses | Medical and dental expenses: Amount | Edit | 20001 |  |
| 2 | Medical Expenses | Insurance premiums | Edit | 20003 | label as reported |
| 3 | Medical Expenses | Long-term care premiums | Edit | 20005 | label as reported |
| 4 | Medical Expenses | Prescription drugs | Edit | 20007 | label as reported |
| 5 | Medical Expenses | Medical miles driven: Amount | Edit | 20009 |  |
| 6 | Medical Expenses | Medical miles (7/1-12/31): Amount | Edit | 20011 |  |
| 7 | Medical Expenses | Elect to deduct decedent's medical expenses | Button | 65535 | S button, opens a statement; not an input |
| 8 | Tax Expenses | State and local income tax | Edit | 20014 | label as reported |
| 9 | Tax Expenses | '25 income taxes paid in '26: Amount | Edit | 20016 |  |
| 10 | Tax Expenses | Real estate | Edit | 20018 | label as reported |
| 11 | Tax Expenses | Personal property | Edit | 20020 | label as reported |
| 12 | Tax Expenses | Other taxes | Edit | 20022 | label as reported |
| 13 | Tax Expenses | Additional state or locality | Edit | 20025 | label as reported |
| 14 | Tax Expenses | Major purchases | Edit | 20027 | label as reported |
| 15 | Tax Expenses | Actual expenses | Edit | 20029 | label as reported |
| 16 | Tax Expenses | Non-taxable income | Edit | 20031 | label as reported |
| 17 | Tax Expenses | Force st/local income or sales tax deduction | ComboBox | 20032 | label as reported |
| 18 | Tax Expenses | Do not include refundable portion of refundable tax credits allowed per Notice 2005-31 | Edit | 20033 | label as reported |
| 19 | Interest Expenses | Mortg interest/pts - Form 1098 | Edit | 20035 | label as reported |
| 20 | Interest Expenses | Other mortgage interest | Edit | 20037 | label as reported |
| 21 | Interest Expenses | Other person(s) who received Form 1098 | Button | 65535 | S button, opens a statement; not an input |
| 22 | Interest Expenses | Prepaid mortgage insurance | Edit | 20040 | label as reported |
| 23 | Interest Expenses | Refinancing points paid | Edit | 20042 | label as reported |
| 24 | Interest Expenses | Investment interest | Edit | 20044 | label as reported |
| 25 | Interest Expenses | Explanation of mortgage interest exceeding Form 1098 amount | Button | 65535 | S button, opens a statement; not an input |
| 26 | Charitable Contributions | (excluding any Qualified Charitable Distribution (QCD) from an IRA) | Edit | 20047 | label as reported |
| 27 | Charitable Contributions | cents) | Edit | 20049 | label as reported |
| 28 | Charitable Contributions | Noncash contributions | Edit | 20051 | label as reported |
| 29 | Other Itemized Deductions | Other expenses | Edit | 20071 | label as reported |
| 30 | Other Itemized Deductions | Bond premium amortization | Edit | 20073 | label as reported |
| 31 | Other Itemized Deductions | Gambling losses | Edit | 20075 | label as reported |
| 32 | Other Itemized Deductions | Elect to capitalize carrying charges | Button | 65535 | S button, opens a statement; not an input |
| 33 | Other Itemized Deductions | Form 8615 directly connected itemized deductions | Edit | 20077 | label as reported |
| 34 | Other Itemized Deductions | Form 8615 directly connected itemized deductions | Edit | 20078 | label as reported |

## Notes

- Ids not met on the way: 20000, 20002, 20004, 20006, 20008, 20010, 20012 to 20013, 20015, 20017, 20019, 20021, 20023 to 20024, 20026, 20028, 20030, 20034, 20036, 20038 to 20039, 20041, 20043, 20045 to 20046, 20048, 20050, 20052 to 20070, 20072, 20074, 20076. Some of them are S buttons, others are grey, or Tab skips them.
- Whether the value can be read was checked on the first field and the ComboBoxes only: it can.
- **Tab skips the TSJ box** in front of most amounts. By position its id is the amount's minus one (guess).
- 1098 interest can go here (Mortg interest/pts - Form 1098) or to MortgInt, never to both.
- Most amounts have an S button to the left, which Tab skips; those of Real estate and Personal property were red.
