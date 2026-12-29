# Interest, dividends, capital gains (screen "B&D", for 1099-INT, 1099-DIV, 1099-B)

Read on 2026-12-28. Path: Income > B&D. Shots: `20261228-070456-nav-bd`, `20261228-073035-scr-bd`.

26 stops, in Tab order, from the field that had the focus when the screen opened to the last one, where Tab stays.
"Label as reported" is what UI Automation says; it can be cut or belong to a neighbour. Other labels come from the
screenshots.

| Tab | Section | Field | Control | AutomationId | Notes |
|---|---|---|---|---|---|
| 1 | Schedule B - Interest and Dividend Income | Interest income | Edit | 20000 | READ-ONLY |
| 2 | Schedule B - Interest and Dividend Income | Seller-financed mortgage interest income | Edit | 20001 | label as reported |
| 3 | Schedule B - Interest and Dividend Income | Dividend income: Ordinary | Edit | 20002 |  |
| 4 | Schedule B - Interest and Dividend Income | Dividend income: Qualified Dividends | Edit | 20003 |  |
| 5 | Schedule B - Interest and Dividend Income | Dividend income: Total Capital Gains | Edit | 20004 |  |
| 6 | Schedule B - Interest and Dividend Income | Dividend income: Section 1250 | Edit | 20005 |  |
| 7 | Schedule B - Interest and Dividend Income | Dividend income: Section 1202 | Edit | 20006 |  |
| 8 | Schedule B - Interest and Dividend Income | Foreign income/taxes from a mutual fund or other regulated investment company (RIC) | Edit | 20007 | label as reported |
| 9 | Schedule B - Interest and Dividend Income | Foreign country or possession code/name | ComboBox | 20008 | label as reported |
| 10 | Schedule B - Interest and Dividend Income | Foreign country or possession code/name | Edit | 20009 | label as reported |
| 11 | Schedule B - Interest and Dividend Income | Elect exemption from foreign tax credit limitation | Edit | 20010 | label as reported |
| 12 | Schedule B - Interest and Dividend Income | Amount exempt from foreign tax credit limitation (Force) | Edit | 20011 |  |
| 13 | Schedule B - Miscellaneous Information | Interest in or signature/authority over foreign account | ComboBox | 20012 |  |
| 14 | Schedule B - Miscellaneous Information | (1 = Yes, 2 = No) | ComboBox | 20017 | label as reported |
| 15 | Schedule B - Miscellaneous Information | (1 = Single category method, 2 = Double category method) | ComboBox | 20018 | label as reported |
| 16 | Schedule B - Miscellaneous Information | Elect to recognize current income on noninterest-bearing discount bonds | Edit | 20019 | label as reported |
| 17 | Schedule D / Form 8949 / Form 8997 | Schedule for detail | Button | 65535 | S button, opens a statement; not an input |
| 18 | Schedule D / Form 8949 / Form 8997 | Basis other than actual cost | Button | 65535 | S button, opens a statement; not an input |
| 19 | Schedule D / Form 8949 / Form 8997 | Unrecaptured section 1250 gain from sale/exchange of Partnership interest | Edit | 20022 | label as reported |
| 20 | Schedule D / Form 8949 / Form 8997 | Unrecaptured section 1250 gain reported on line 11 of section 1250 worksheet | Edit | 20023 | label as reported |
| 21 | Schedule D / Form 8949 / Form 8997 | ) | Edit | 20024 | label not established |
| 22 | Schedule D / Form 8949 / Form 8997 | 1202 Corp reported on 1099-DIV | Edit | 20025 | label as reported |
| 23 | Schedule D / Form 8949 / Form 8997 | Qualified Opportunity Fund (QOF) detail | Button | 65535 | S button, opens a statement; not an input |
| 24 | Schedule D / Form 8949 / Form 8997 | (1 = Yes, 2 = No) | ComboBox | 20027 | label as reported |
| 25 | Form 1040 - Digital Assets Information | Digital asset transactions | Button | 65535 | S button, opens a statement; not an input |
| 26 | Schedule E - REMICs Information | Schedule for detail | Button | 65535 | S button, opens a statement; not an input |

## Notes

- Ids not met on the way: 20013 to 20016, 20020 to 20021, 20026. Some of them are S buttons, others are grey, or Tab skips them.
- Whether the value can be read was checked on the first field and the ComboBoxes only: it can.
- **Interest income is read-only** here. Its S button is red because the statement holds a row: see [bd-interest.md](bd-interest.md).
  Whether the box can be typed into while the statement is empty is not known.
- Each amount for interest and dividends has an S button to its left, which Tab skips. One line per payer probably goes in there.
- Sales (1099-B) go into the statement "Schedule for detail" (section Schedule D / Form 8949), not into boxes on this screen.
