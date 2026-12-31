# K-1 of a Form 1041 (folder K1 1041): which box is which field

Read on 2026-12-30; labels checked against the shots `20261230-11*-k1041-*`. Ids are 20000 + the number given. The number
in brackets is the column "State, if different".

| Screen | Section | Box | Field | Meaning |
|---|---|---|---|---|
| K1T | General Info | | 0, 1, 2, 3, 4 | unit number, T S J, EIN, name of entity, state |
| K1T | General Info | | 5, 6, 7, 8, 9 | grantor trust, address, city, state, zip |
| K1T | General Info | | 10 to 14 | foreign country, province, postal code, IRS center |
| K1T | General Info | | 15, 16, 17 | fiscal year begin and end, net investment income tax (1 yes, 2 no) |
| K1T | General Info | | 21, 22 | final K-1, disposition of activity |
| K1T | Income/Deducts | 1, 2a, 2b | 28, 29, 30 | interest and dividends (both with a statement), qualified dividends |
| K1T | Income/Deducts | 3, 4a, 4b | 31 [32], 33 [34], 37 [38] | short-term, long-term, 28% gain |
| K1T | Income/Deducts | | 35 [36] | capital gain from passive activities |
| K1T | Income/Deducts | 4c | 39 [40], 41 [42] | section 1250 gain: trust, or partnership interest |
| K1T | Income/Deducts | 5, 6, 7, 8 | 43 [44], 45 [46], 47 [48], 49 [50] | other portfolio, business, rental real estate, other rental |
| K1T | Income/Deducts | 9A, 9B, 9C | 51 [52], 53 [54], 55 [56] | depreciation, depletion, amortization |
| K1T-2 | Deducts/Pref | 10 | 6 | estate tax deduction |
| K1T-2 | Deducts/Pref | 11A to 11F | 8 [9], 10, 12 [13], 14 [15], 16, 18 | final year deductions and carryovers |
| K1T-2 | Deducts/Pref | 12A to 12F | 20, 22, 24, 26, 28, 30 | AMT adjustments |
| K1T-2 | Deducts/Pref | 12G, 12H, 12I, 12J | 32 and 34, 36, 38, 40 | depreciation before 87 and after 86, depletion, amortization, exclusion items |
| K1T-2 | Deducts/Pref | 13A, 13B | 42, 45 | estimated tax paid by the trust, backup withholding |
| K1T-2 | Deducts/Pref | 14B | 50, read-only | foreign taxes: on screen 1116 of the folder |
| K1T-2 | Deducts/Pref | 14F, 14H | 54, 57 | gross farming income, section 1411 adjustment |
| K1T-3 | QBID | | 31 | section 199A REIT dividend |
| K1T-3 | PAL & Other | | 33 | passive activity code, as on K1-2 |
| K1TQBI | QBI | 14I | 9, 10, 11, 12 | ordinary, rental, other rental, section 1231 |
| K1TQBI | QBI | 14I | 13, 16, 17, 8 | section 179, W-2 wages, UBIA, specified service business |

`enter_k1.py` types box 4c into 39. Boxes 12B to 12J are typed too; 12G must say `before 1987` or
`after 1986`. Typed and read back so far: 12A, 12B, 12D, 12G after 1986, 12J, the REIT dividend, 13C, 13D,
13L, 13P clean renewable, 13R housing, 13R other and 14A. On K1T-3: 13C 12;
13P clean renewable, new clean renewable, energy conservation, zone academy, school construction, build america 19 to 24;
13R housing 25. Lines of a statement (k1-more.md): 14A with box 1, credits 13D, 13H, 13J, 13L, 13O, and 13R other. Refused:
the other letters of 13, grantor trusts, state amounts. Box 14E is only reported.

- A click on the empty folder shows a blank K1T and creates nothing. The unit appears in the tree with the first data.
- While the EIN is blank the screen opens on it, afterwards on the unit number.
- The other screens open only after data was entered on K1T, as on K1.
- K1T-3 opens on a button, which names no screen; the selected tab tells which screen is open.
- Tried on 2026-12-30 with two made-up K-1s: the first went into the blank unit, after UltraTax had crashed once before the
  first amount and `resume`; the second into a new unit in one run. Both were read back after leaving the unit.
- The vendor's page sends 14H to the screen ACA Tax ("Other modifications to investment income"), while the script types it
  on K1T-2, field 57, where UltraTax prints 14H. A person should look at the Form 8960 of such a return.
- 14B goes to the screen 1116 of the same unit, see `k1-more.md`. Typed and read back in one run on 2026-12-30.
- Address and city typed on 2026-12-31: UltraTax filled in state and zip from the city. No dialog.
- Diagnostics, Critical: "Entity name and postal code are required entries on Screen K1T unit 6", on K1 "Postal code is required entry".
  It stayed after address and zip were there. The three units that have it are the three whose field State at the top (K1T 4, K1 13)
  is blank; 18 others have a state, two of them without any address. So it is about that state code, not the zip.
  Confirmed: with CO typed into K1T 4 the line of that unit was gone from Diagnostics. No dialog, no other field changed.
