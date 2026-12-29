# Statement "Other" (S button of box 14 on W2)

Read on 2026-12-30, opened by a person as the tab Other of the window "Statements From W2". Source: look and shot
`20261230-0550*-stmt-w2-box14`. One row, no amount. The box shaded red behind the window is box 14, so Other is box 14.

Same kind of grid as [bd-interest.md](bd-interest.md).

| Cell id | Column | Notes |
|---|---|---|
| 1 | Code | **a number of UltraTax, not what the W-2 prints**; 3 = Medical insurance premiums |
| 2 | Description | fits the code in the row seen |
| 3 | Amount | |
| 4 | State | |
| 5 | Form/Sch | K-1 in the row seen |
| 6 | Unit | the unit of that form; can be typed into here, unlike in Box 12 (not read-only) |

## What this means for data entry

- **Employers write free text in box 14**; UltraTax wants a code. Somebody has to decide which text gets which code. Only
  code 3 is known so far.
- **A row can point to another form.** Here the premiums go to a K-1 unit. Screen K1-3 says the same from its side: health
  insurance of a more than 2% shareholder goes in box 14 of the W-2 and is linked to the activity. The link is a tax
  decision: code must not set or change it by itself.
- The number in Unit is the number in front of the K-1 in the folder tree (guess). If units are added or removed, the link must be checked.
- The row has code and link but no amount. Guess: carried over from last year. Fill it in, do not add another.
