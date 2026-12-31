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
| K1-2 | 18A | 16A | none | typed in the statement of interest on K1-2 |
| K1-5 | 18B, 18C | 16B, 16C | 42, 44 | other tax-exempt income, nondeductible expenses |
| K1-5 | 19A, 19B | - | 46, 48 | cash distributions, section 737 |
| K1-5 | 19C | 16D | 50 | other property (1065), distributions (1120S) |
| K1-6 | 20A | 17A | none | worked out by UltraTax |
| K1-6 | 20B | 17B | 9 | investment expenses |
| K1-7 | | | 6 | section 199A REIT dividends |
| K1QBI | 20Z | 17V | 9, 10, 11, 12 | ordinary, rental, other rental, royalty |
| K1QBI | 20Z | 17V | 13, 16, 19, 20 | section 1231, section 179, W-2 wages, UBIA |
| K1QBI | | | 8 | specified service business |

More boxes, added on 2026-12-30. UltraTax prints the box beside each of these fields.

| Screen | Box 1065 | Box 1120S | Field |
|---|---|---|---|
| K1-3 | 13B, 13C, 13D, 13E, 13F | 12B to 12F | 15, 17, 19, 21, 23 |
| K1-3 | 13I, 13L, 13S, 13AB | 12I, 12L, 12O, 12AB | 33, 49, 66, 70 |
| K1-3 | 13J drilling, dry wells, circulation, mining | 12J, the same | 36, 39, 41, 43 |
| K1-3 | 13M, 13O | - | 52, 60 |
| K1-4 | 20AQ | - | 13 |
| K1-4 | - | 17AN | 9 |
| K1-4 | 15AP to 15AU | 13AP to 13AU | 23 to 28 |
| K1-4 | 15H | 13H | 31 |
| K1-5 | 17A, 17C, 17D, 17E | 15A, 15C, 15D, 15E | 7, 21, 23, 25 |
| K1-5 | 17B section 1231, section 1250, ordinary, short-term, long-term, 28% | 15B, the same | 9, 11, 13, 15, 17, 19 |
| K1-5 | 17F depreciation, contracts, farm | 15F, the same | 29, 31, 33 |
| K1-6 | 20F or 20G | 17E or 17F | 11, one field for both |
| K1-6 | 13K; 20N ordinary, 20N rental | - | 46; 44, 52 |
| K1-6 | 20AE, 20AF | 17AA, 17AB | 48, 50 |

Codes added later the same day:

| Screen | Box 1065 | Box 1120S | Field |
|---|---|---|---|
| K1-2 | 11B i, ii, iii (Form 4684 line 34(b)) | 10B, the same | 43, 45, 47 |
| K1-2 | 11C; 11E; 11R | 10C; -; - | 49; 51; 56 |
| K1-2 | 11S short-term, long-term, 28% | 10S, the same | 58, 60, 62 |
| K1-2 | 11ZZ schedule 1 | 10ZZ schedule 1 | 66 |
| K1-3 | 13P; 13Z real estate taxes; 13ZZ form 4684 | 12M; 12Z; 12ZZ, the same | 62; 68; 72 |
| K1-4 | 15C or 15D | 13C or 13D | 21, one field for both |
| K1-6 | 20M prior years, recomputed | 17L, the same | 22, 24 |

Lines of a statement (columns found by name). A person gives what the K-1 does not say, under `details` in the data:

| Statement | Opened from | Box 1065 / 1120S / 1041 | Columns typed |
|---|---|---|---|
| Interest Income | K1-2 26, K1T 28 | 18A / 16A / 14A, together with 5 / 4 / 1 | Payer (the entity), Interest Income, Tax Exempt Amount |
| Other Income and Losses | K1-2 64 | 11F, 11ZZ schedule E / 10ZZ schedule E / - | Description, Amount |
| Other Deductions | K1-3 74 | 13N, 13V, 13ZZ other / 12ZZ other / - | Type Code, Description, Amount |
| Pass Through Credits | button on K1-4 and K1T-3 | 15 / 13 / 13, see `CREDITS` in spike/k1.py | Credit Form, Amount; UltraTax writes the description |
| Recapture of Other Credits | K1-6 13, K1T-3 27 | 20I / 17H / 13R other | Type Code, Amount |

Type Code of Other Deductions: blank = does not reduce self-employment income, counts for QBI; 1 = reduces both; 2 = reduces
self-employment income, not QBI; 3 = neither. Type Code of the recapture: 2 child care, 3 new markets, 6 alternative fuel
refueling. The letters of the credits are those of the IRS instructions for 2025 (1041: 2026): **check them against the 2026
instructions of 1065 and 1120S once they are out.**

Foreign taxes (box 21, 16F; 14B of a 1041) go to the screen 1116 of the same unit, as the vendor's page says
(enter-foreign-interest-dividends-k1). One country and one category of income; what the K-3 says stands under `foreign`:

| Screen 1116 | Field |
|---|---|
| description, category of income (A to G) | 2, 9 |
| description of income: UltraTax writes it after the category, so it is not typed | 11 |
| country code; country, which UltraTax fills in after the code and Tab then passes by | 19; 20 |
| gross income, short-term, long-term, qualified dividends (AMT: the next number) | 33, 35, 37, 41 |
| related expenses (statement), other interest, losses: not typed | 43, 45, 47 |
| date paid or accrued | 49 |
| taxes in US dollars on dividends, rents and royalties, interest, other | 57, 58, 59, 62 |

Amount at risk, from a person, under `at_risk` (screen 6198, right of SBasis3). Blank AMT fields count as nothing at risk there,
so `beginning_amt` has to be given. Not typed: the changes at the effective date (13 to 20), guaranteed payments (29), the
state columns, and the section Carryover (42 to 90) with last year's suspended losses.

| Screen 6198 | Field |
|---|---|
| code: 1 adjusted basis (simplified), 2 investment in the activity, 3 last year's line 19b (2 and 3 detailed) | 7 |
| beginning amount, the same for AMT | 9, 10 |
| since the effective date or the end of last year: increase, AMT; decrease, AMT | 21, 22; 25, 26 |

Investment credits (15E, 15P to 15U, 20H and the matches on an 1120S) are left to a person: the screen 3468 asks for about 50
facts about each facility, such as the dates of construction and service, its power, address and coordinates. A K-1 gives
them in a statement, if at all. Name such a box under `person_handles`.

Basis, from a person, under `basis`.

| Screen | What | Field |
|---|---|---|
| PBasis1 | calculate the worksheet; beginning basis, the same for AMT | 7; 9, 12 |
| PBasis1 | contributions of cash, of property | 15, 18 |
| PBasis1 | liabilities at the end: nonrecourse, qualified nonrecourse, recourse; the same at the beginning | 20, 22, 24; 26, 28, 30 |
| SBasis1 | calculate the worksheet and Form 7203; original, purchased, inherited, gift | 7; 9 to 12 |
| SBasis1 | beginning stock basis, the same for AMT, capital contributions | 20, 23, 26 |

SBasis1 lies outside the row of tabs at first. UltraTax names the two scroll buttons the wrong way round: "Less" shows the
tabs further right.

Any other box refuses the whole form, among them 15E and 15P to 15U (screen 3468), 13G, 13R, 20H (needs
the columns of a Form 4255), 20L, 20T and most codes of box 20, with their matches on the 1120S. A box that UltraTax splits
must name its kind. A box named under `person_handles` does not refuse the form: it is not typed, and the script says so.
Typed and read back on UltraTax so far: 1065 13B, 13C, 13I, 13L, 13AB, 15O, 17A, 17B section 1231, 17C, 19B, 20AE, 20AF, 11B i, 11C, 11E, 11F, 11S short-term
and long-term, 11ZZ, 13N, 13V, 13ZZ other, 15D, 15J, 15M, 18A, 20I, 20M recomputed;
1120S 12B, 13O, 15A, 15F depreciation, 17AB, 17AN, 10B ii, 10S 28%, 10ZZ schedule E, 12M, 12Z,
12ZZ other, 13C, 13AH, 13BA, 16A, 17H, 17L prior years; REIT dividends on both. The rest is tested only on the imitation screen.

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
- Box 16E of an 1120S is the field 52 of K1-5, "Repayment of loans from shareholders" (vendor: enter-a-shareholder-loan-repayment-amount).
  It is only there on an 1120S. Typed and read back on 2026-12-31. Whether it is a gain depends on the basis of the loan: a person.
- Add Unit is sometimes missed, and the last unit then stays open. A new unit opens on its blank EIN; the tree lists it only once
  something was typed, and a blank one is dropped when it is left.

Looked for on 2026-12-31, nothing typed:

- **4c**: no field. K1-2 has 4a and 4b only; the box is their total.
- **6c**, dividend equivalents: no field on K1-2. IRS instructions (2025): not reported on Form 1040.
- **15A, 15B (1065) and 13A, 13B (1120S)**: the nuclear power credits of Form 7213 by the IRS instructions for 2025. The list of Credit Form on
  K1-4 runs from 5884 to 8994 without 7213, and none of the screens Cr-Bus to Cr-Bus7 has it. The vendor's page for the 1120S still calls
  A to D the low-income housing credit; the screen itself prints 15C or 15D there.
- **11B / 10B i and ii are losses** (columns (b)(i) and (b)(ii) of line 34 of Form 4684). Seen on the form: 1,120 typed as positive came out as
  -1,120, and -90 in ii as a gain of 90. The script now types a K-1's loss without its sign and refuses a gain. iii is a guess: column (c), gains.
- 10S or 11S **28%** goes to the 28% worksheet only. Schedule D line 12 did not add it, so it has to be in the long-term amount as well.
