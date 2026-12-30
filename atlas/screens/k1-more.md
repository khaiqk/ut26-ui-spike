# K-1 screens K1-2 to K1-7 and K1QBI: which box is which field (1065 and 1120S)

Read on 2026-12-30 on a unit without amounts, so that Tab stopped on every field; labels checked against the shots
`20261230-095*-kn-*`. This completes [k1.md](k1.md), [k1-2.md](k1-2.md) and [k1-3.md](k1-3.md). Ids are 20000 + the
number given. The number in brackets is the column "State, if different". Where there is one number for two forms, the
box of the 1065 comes first. "-" means that the form has no such box.

| Screen | Box 1065 | Box 1120S | Field | Meaning |
|---|---|---|---|---|
| K1-2 | | | 7 | passive activity code: 1 other passive, 2 rental with active participation, 3 not passive, 4 real estate professional |
| K1-2 | | | 9 | net investment income tax: 1 yes, 2 no |
| K1-2 | 1, 2, 3 | 1, 2, 3 | 15 [16], 17 [18], 19 [20] | ordinary, rental real estate, other rental |
| K1-2 | 4a, 4b | - | 22 [23], 24 [25] | guaranteed payments |
| K1-2 | 5 | 4 | 26 | interest, has a statement for tax-exempt and state interest |
| K1-2 | 6a, 6b | 5a, 5b | 27, 28 | dividends; 27 has a statement |
| K1-2 | 7, 8 | 6, 7 | 29 [30], 31 [32] | royalties, short-term gain |
| K1-2 | 9a, 9b, 9c | 8a, 8b, 8c | 33 [34], 35, 37 | long-term gain, collectibles, section 1250 |
| K1-2 | 10, 11A | 9, 10A | 39 [40], 41 [42] | section 1231, other portfolio income |
| K1-3 | 12, 13A, 13H | 11, 12A, 12H | 11 [12], 13, 25 | section 179, cash gifts, investment interest to Schedule A (27: Schedule E) |
| K1-4 | 14A, 14B, 14C | - | 7 [8], 9, 11 | self-employment: net, gross farming, gross nonfarm |
| K1-4 | 15O | 13O | 32 | tax withheld |
| K1-5 | 17A to 17F | 15A to 15F | 7 to 39 | AMT items |
| K1-5 | 18A | 16A | none | typed in the statement of interest on K1-2 |
| K1-5 | 18B, 18C | 16B, 16C | 42, 44 | other tax-exempt income, nondeductible expenses |
| K1-5 | 19A, 19B | - | 46, 48 | cash distributions, section 737 |
| K1-5 | 19C | 16D | 50 | other property (1065), distributions (1120S) |
| K1-6 | 20A | 17A | none | worked out by UltraTax |
| K1-6 | 20B | 17B | 9 | investment expenses |
| K1-7 | | | 6 | section 199A REIT dividends |
| K1QBI | 20Z | 17V | 9, 10, 11, 12 | ordinary, rental, other rental, royalty |
| K1QBI | 20Z | 17V | 13, 16, 19, 20 | section 1231, section 179, W-2 wages, UBIA |
| K1QBI | | | 8 | specified service business |

Everything else on these screens is mapped in the readings only and refuses the whole form.

- On a blank new unit UltraTax wants data on K1 first: "Data must be entered on input screen K1 before proceeding."
- A click on the tab of the screen that is open drops down the menu of units.
- A click on the folder in the tree shows or hides its units in turn. Its tooltip can cover the line afterwards.
- Tried on 2026-12-30 with a made-up 1065: 22 fields typed in one run, the unit left and opened again, all 31 fields
  read back. A loss is typed with a minus sign. The interest and dividend fields take an amount without their statement.
- Fields that were typed are still stopped at by Tab on K1-2 and later; on K1 the head is passed by once filled.
- Tried the same day with a made-up 1120S in a new unit: all fields read back after leaving the unit, with stops at T, S, J,
  at the zip and once while reading back, then `resume` and `verify`. After typing into T, S, J its list stays open, and the
  next click only closes that list. State and zip of the address are filled in from the city. A Tab is now and then
  answered more than a second late.
