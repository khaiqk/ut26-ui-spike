# Input screens

| Screen | File | State when read |
|---|---|---|
| 1040 (names, SSN, filing status) | [1040.md](1040.md) | read only |
| W2 | [w2.md](w2.md) | unit with data |
| W2, statement Box 12 | [w2-box12.md](w2-box12.md) | one row without amount |
| W2, statement Other (box 14) | [w2-box14.md](w2-box14.md) | one row without amount |
| B&D (1099-INT, 1099-DIV, 1099-B) | [bd.md](bd.md) | with data |
| B&D, statement Interest Income (1099-INT) | [bd-interest.md](bd-interest.md) | one row without amounts |
| B&D, statement Dividend Income (1099-DIV) | [bd-dividend.md](bd-dividend.md) | empty |
| B&D, statement Capital Gains and Losses (1099-B) | [bd-sales.md](bd-sales.md) | empty |
| Boxes of 1099-INT and 1099-DIV | [bd-boxes.md](bd-boxes.md) | tried with made-up forms |
| Broker (consolidated 1099) | [broker.md](broker.md) | empty |
| 1099R | [1099r.md](1099r.md) | empty |
| SSA-1099 | [ssa1099.md](ssa1099.md) | empty |
| Income and Refunds (1099-G) | [1099-g.md](1099-g.md) | two statements, tried |
| MortgInt (1098) | [mortgint.md](mortgint.md) | empty |
| A (itemized deductions) | [a.md](a.md) | with data |
| K1, K1-2, K1-3 (1065, 1120S) | [k1.md](k1.md), [k1-2.md](k1-2.md), [k1-3.md](k1-3.md) | unit 1, with data |
| K1-2 to K1-7, K1QBI by box (1065, 1120S) | [k1-more.md](k1-more.md) | unit without amounts |
| OtherAdj, qualified tips and overtime | [otheradj.md](otheradj.md) | blank |
| K1T, K1T-2, K1T-3, K1TQBI (1041) | [k1t.md](k1t.md) | blank |

Not read: the K1 tabs for credits, sales, states and basis, 1099M, 1099NEC, 1099K, 1099C, W2G,
the statements not listed above, and the state screens.

**Statements are grids** (`#ultraGrid1`) and work the other way round from screens: every cell is readable at any time, and a
cell is found by its column name, since ids differ between statements.

## What holds on every screen read

- A field is `#20000 + position`; it exists in UI Automation only while it is active. A ComboBox has the focus on
  its inner Edit `#1001`: the id is on the parent.
- The label UI Automation reports can be missing, cut, or belong to another field. Identify a field by screen name plus id.
- Tab does not visit every field and stops at the last one. Reaching a skipped field needs a click or another way,
  not tried here.
- Tick boxes are Edits. S buttons all have the id `#65535`.
- Ids are positions, so an update of UltraTax may shift them. Check them again after each update.
