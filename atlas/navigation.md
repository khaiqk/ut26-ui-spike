# Navigation

Read on 2026-12-28, federal (US) input screens of one 1040 client. Looks are under `sessions/looks/`.
26 of 31 folders were opened. Not opened: Farm, Farm Rental, Accounting Change, 5471, 8858 (below).
The state tabs NC and VA were not opened either.

## Path to an input screen

1. Click the folder in the tree (Tree `#53261`). Its forms appear as tabs (Tab `#1709`), the first one open.
2. Click the form's tab.
3. Optionally click a section tab (Tab `#1710`). Not tried; see the warning in `open-questions.md`.

| Document | Folder | Form tab | Screen title | Opened |
|---|---|---|---|---|
| W-2 | Income | W2 | Wages | yes |
| 1099-INT, 1099-DIV | Income | B&D, section Int & Div | Interest, Dividends, Capital Gain and Losses, REMICs | yes |
| 1099-B | Income | B&D, section Sch D / 8949 (guess, by name) | same | B&D yes, section no |
| Consolidated 1099 (INT, DIV, B) | Income | Broker | Consolidated Broker Statement | yes |
| 1099-R | Retirement | 1099R, 1099R-2, 1099R-3 | Pension and Annuity Information | 1099R only |
| SSA-1099 | Retirement | SSA-1099 | Social Security, Tier 1 Railroad Retirement Benefits | yes |
| 1098 | Itemized Deductions | MortgInt (or A, section Interest; which one is a tax question) | Home Mortgage Interest | yes |
| K-1 (1065, 1120S) | K1 1065, 1120S, then the unit | K1, K1-2 ... K1-7 | Schedule K-1, 1065/1120S | K1, K1-2 |
| K-1 (1041) | K1 1041, then the unit | K1T, K1T-2, K1T-3, K1TQBI | Schedule K-1, 1041 | K1T |
| 1099-MISC, -NEC, -K, -C, W-2G | Income | 1099M, 1099NEC, 1099K, 1099C, W2G | not read | no |

On B&D, interest and dividends are amounts with an "S" button beside them, not one screen per payer.
Guess: "S" opens a statement with one line per payer. To be checked under Screens.

## Units

There are two kinds of form:

- **Folder units** (stacked folder icon: Business, Rent & Royalty, K1 1065, 1120S). Clicking the folder expands it
  and opens a unit. Each unit is a TreeItem below the folder, named `<number> <name>`, readable as text. Numbers
  can have gaps, so a unit's number is not its position. Clicking a unit opens it (tried on K-1).
  Clicking the folder again collapses it.
- **Tab units** (W2). With more than one unit the tab carries a small arrow. Clicking the tab that is already open
  drops down a menu: one line per unit, a tick at the current one, then Add Unit (Ctrl+A). The menu is a
  separate top-level window called "Context", and **its items have no name in UI Automation**
  (ids 40000, 40001, 40003): the text is only in a screenshot. Switching W2 units was therefore not tried.

K1 has both: clicking its open tab drops down the same nameless menu.

Status bar text 2 names the open unit; without a unit it shows a description of the folder instead.

### Reading the W2 units (worked on 2026-12-30, six units, nothing typed)

- The unit menu is a standard Windows menu (`#32768`) that UltraTax draws itself: Windows returns its item count, ids and
  states, but no text. Units have ids 40000 upwards, then comes one separator, then Add Unit.
- So a unit is told from Add Unit **by its place above the separator**. The tick marks the open unit.
- Its item places come at 100% scaling and have to be multiplied by 1.25 here. Check with MenuItemFromPoint first.
- The menu can take more than 0.3 s to appear.
- A unit may open in the middle of the screen: click General Info first, which leads to T, S.
- On a unit carried over from last year Tab and Shift+Tab pass by the filled EIN and name. A click at the known place of
  the EIN makes it readable. The second text of the status bar (`children()[1]`) names the unit.
- After a click on that EIN, Tab came to every filled field as well (state ID, address, box 13, state), on two readings of
  one unit. Coming from T, S it passed them by. `read_carried` in `spike/w2.py` relies on this and clicks what is left out.
- A unit without an employer shows the description of the folder in the status bar.
- `enter_w2.py plan` does this for every unit, at about 13 seconds each. What a client with one W-2 or none shows
  on that click was not tried; without a menu the units count as not read.

## A form without a unit

1099R, SSA-1099 and Broker showed an empty input screen, ready to type in. Looking did not create a unit: the 1099R tab had
no data mark after leaving. Guess: the unit comes into being with the first value typed.

A folder form without any unit (Farm, Farm Rental, Accounting Change, 5471, 8858) was **not** clicked.
K1 1041 was, on 2026-12-30: it showed a blank screen and created nothing until data was typed.

## Marks (screenshots only)

Black square on a form tab, dot on a section tab, lines on a folder icon: seem to mean "has data" (guess).

## Traps for code

1. **The field label can be stale.** Right after changing screens, the name of the active field keeps the label
   of an earlier screen ("Property description" on the W2's EIN). The screen part of the name was right each time.
   It once became right only after a menu was opened and closed. Do not identify a field by its label alone.
2. **The field ids look like positions.** Active field `#20000 + n` went with status bar text `Zip:n+1` in
   every reading. So `#20001` is the EIN on W2 but something else elsewhere: use it with the screen name.
   This replaces the guess that all fields share `#20000`; the inner Edit `#1001` of a ComboBox is shared.
3. **The first field with the focus varies**: "T, S" at the start, the EIN after coming back to W2.
4. **The tree moves.** An expanded folder pushes others out of view (Rent & Royalty has over 30 units here), and
   they cannot be clicked. Collapse it first, and read the tree again before each click.
5. **Tooltips cover the tree item just clicked**, so an immediate second click is refused.
6. **Leaving Electronic Filing raised a notice** about a missing EFIN; it blocks everything until closed.
7. Status bar text 5 names the kind of value expected (EIN, Alpha, Number, X, TSJ, `1,2`).

## Forms in each folder

| Folder | Form tabs | Look |
|---|---|---|
| General | 1040, Contact, Bank, Info, 1310, 8332, 2120, IDTheft, 8379, ComPSt, Letter, Consent, Family | `20261228-070833-nav-general.json` |
| Nonresident Alien | NRA, NRA-2, DualStat, 8840, 8833, 8843, TermStmt, SSA1042S, 1042S, 1042S-2, 8288A, 8805 | `20261228-070848-nav-nonresident-alien.json` |
| Electronic Filing | ELF, PIN, IDAuth, eSign, 8453, RAL, 8453-TR | `20261228-070902-nav-electronic-filing.json` |
| Payments | Est, St Pmt, Ext, Pen, 9465, 433, 433-2, 656 | `20261228-071022-after-efin.json` |
| Income | W2, B&D, Broker, Income, Refunds, 1099M, 1099NEC, 1099K, 1099C, W2G, 2439, 6781, FEC, 8992 | `20261228-070440-nav-income.json` |
| Retirement | 1099R, 1099R-2, 1099R-3, SSA-1099, IRA, 4547, 8915F21, F21Wrk2, 8915F22, F22Wrk2, 8915F23, F23Wrk2, 8915F24, F24Wrk2, 8915F25, F25Wrk1A, F25Wrk1B, F25Wrk2, Keogh | `20261228-070354-nav-retirement.json` |
| Business (units) | C, C-2, C-3, St CO, 1099M, 1099NEC, 1099K, 1099C, 1099P, 6198, 6198-2, Keogh, InstPY, 4684PY, Cr-Bus, Cr-Bus2, Cr-Bus3, Cr-Bus4, Cr-Bus5, Cr-Bus6, Cr-Bus7, 3468, 3468-2, 3468-3, 7218, 8609A, 8911, 8936, 8941, COPALCr, CO6765, 2YrC, Asset | `20261228-070555-nav-business.json` |
| Rent & Royalty (units) | Rent, Rent-2, Rent-3, St CO, 1099M, 1099K, 1099C, 6198, 6198-2, InstPY, 4684PY, Cr-Bus, Cr-Bus2, Cr-Bus3, Cr-Bus4, Cr-Bus5, Cr-Bus6, Cr-Bus7, 3468, 3468-2, 3468-3, 7218, 8609A, 8911, 8936, COPALCr, CO6765, 2YrRent, Asset | `20261228-070637-nav-rent-royalty.json` |
| K1 1065, 1120S (units) | K1, K1-2, K1-3, K1-4, K1-5, K1-6, K1-7, K1QBI, 1116, K1Sale, 3468, 3468-2, 3468-3, K1-St, K1-St2, PBasis1, PBasis2, SBasis1, SBasis2, SBasis3, 6198, 6198-2, Keogh, InstPY, 4684PY, PALCrCO, 8911, 8936, CO6765, 8824, 8082, Asset | `20261228-070621-nav-k1-1065-1120s.json` |
| Personal Sale | Home, InstPY, Sale, 8824, 8824-2 | `20261228-071208-nav-personal-sale.json` |
| Foreign Bank & Asset | 8938, 8938-2, 114, FrgnAcct | `20261228-071221-nav-foreign-bank-asset.json` |
| Foreign Exclusion | 2555, 2555-2, 673 | `20261228-071234-nav-foreign-exclusion.json` |
| 1040 Adjustments | 3903, OtherAdj, 2106, 2106-2, InstPY, 4684PY, Asset | `20261228-071248-nav-1040-adjustments.json` |
| Educate | Educate, 1099Q, FAFSA | `20261228-071300-nav-educate.json` |
| Itemized Deductions | A, A-St, MortgInt, 4952, 8283P1, 8283P2, 1098C, 4684P, Ponzi, 4684Elec, CasPY | `20261228-070541-nav-itemized.json` |
| Health Care | Coverage, 1095A, PTC, QSEHRA, 5498SA, 1099SA, 1099QA | `20261228-071313-nav-health-care.json` |
| Taxes | AMT, 8801, OtherTax, ACA Tax, Clergy, 8615, 8615Sib, 8814, 5329, H, 8697, 4255, 8828, J, 962, 965-A | `20261228-071326-nav-taxes.json` |
| Credits | 8867, EIC, 8862, 8862-2, 8862-3, Cr, Cr-2, 1116, 1116CO, 7204, 8839, Cr-Bus, Cr-Bus2, Cr-Bus3, Cr-Bus4, Cr-Bus5, Cr-Bus6, Cr-Bus7, 3468, 3468-2, 3468-3, 7218, 8609A, 8911, 8912, 8936, 8936QC, 8941, 4136, 4136-2, 4136-3 | `20261228-071340-nav-credits.json` |
| Other With Return | 8594, 8621, 8621-2, 8621-3, 5074, 8689, 8886, 8886-2, 8990, 926, 926-2, W7, W7-2, 970, 970-2, 982, Insolve, 8275, OthAsset | `20261228-071353-nav-other-with-return.json` |
| Separate Filings | Amend, POA, BOI, 8822, 8822B, 8857, 8857-2, 8857-3, 8898, 8918, 3520, 3520-2, 3520-3, W4, 56, 8404, 8802, 8802-2 | `20261228-071421-nav-separate-filings.json` |
| Carryovers | CO, CO-2, COGBCr | `20261228-071434-nav-carryovers.json` |
| 1045 & NOL | 1045, 1045-2, 1045-3, 1045-4, NOLCO | `20261228-071446-nav-1045-nol.json` |
| Elections | Elect | `20261228-071531-nav-elections.json` |
| Review | PRR, 2Yr, History, TPW, TPW-2, TPW-3, TPW-ACA, TPW-Comp | `20261228-071544-nav-review.json` |
| Non Calculating | EIN Application | `20261228-071557-nav-non-calculating.json` |

Forms such as 1099M, InstPY and Cr-Bus occur in several folders.

## Deleting a unit (2026-12-30, on a person's request)

- Edit > Delete Screen Data deletes the open unit **at once, without asking**, and shows the first unit. Check which unit is
  open right before. The programs here never do it.
- Alt+E did not open the Edit menu while the keyboard was in a number field or a list; a click on the menu bar did.

## A client that opens read-only

- Seen after UltraTax crashed (16:30, in wintax.dll, no program of ours running): "The Fixed asset client is network locked
  out by user ...", then grey fields, and Save, Add Unit, Form and Diagnostics off.
- The lock was a 24-byte file named after the client in `DEPRDATA/$DEPCID`, held by no program. Once a person had made sure
  that nobody had the client open, it was moved away and the client opened normally. W2 and SSA-1099 were as before; the other screens were not read again.
