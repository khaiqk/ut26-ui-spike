# Screen OtherAdj (folder 1040 Adjustments): qualified tips and overtime

Read on 2026-12-30. The screen has the sections Other Adjust, Business Loss and Deductions. Under **Deductions** (Schedule 1-A)
are four buttons "S" without a field of their own, so they are known by their names only, and Ctrl+E opens each.

| Button | Statement | Columns |
|---|---|---|
| Qualified tips (TTOC) from wages | No Tax on Tips Deduction from Wages | Form, Unit, TS, Employer, TTOC, Qualified Tips from W2, Form 4137 Column 1(c) Tips, State, State Use, Do Not Proforma |
| Qualified tips (TTOC) from a trade or business | not read | |
| Qualified overtime compensation | No Tax on Overtime Deduction | Form, Unit, TS, Employer or Payer, Qualified OT Compensation, State, State Use, Do Not Proforma |
| New car loan interest | not read | |

- **Form takes `W`** for a W-2. Before that the cell Unit is read-only; afterwards it lists the W-2 units with number and employer.
  The numbers are not places: a deleted unit leaves a gap.
- **After the unit is typed UltraTax fills in the row by itself**: TS, employer, TTOC (from box 14b on W2) and, as qualified tips,
  **all of box 7**. A person has to say how much qualifies, so `enter_schedule_1a.py` types the qualified part over it.
- Typing over the tips brings up the Overrule notice on leaving the cell, as on W2. The script presses OK only if the notice
  names the figure it typed.
- Tried on 2026-12-30 with one made-up W-2: both rows read back after Done, after one stop at that notice and `resume`.
- TTOC is a list of nine groups; the code itself has three digits (102 was taken as typed).
- Box 14b on W2 is the two fields `20049` and `20050`. Box 12 codes TP and TT are not typed on W2, as the screen asks.
- Esc closes an open list; without an open list it closes the statement.
- The help describes the link in the same way: [OtherAdj](https://www.thomsonreuters.com/en-us/help/ultratax-cs/1040/screens/ius56.html).
