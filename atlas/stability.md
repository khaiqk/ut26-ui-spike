# Stability

Checked 2026-12-28 to 2026-12-30, one client, one window size. Sources: 243 saved readings of the first day in
`sessions/looks/` (06:40 to 08:59) and the Tab sweeps behind `screens/`.

A reading holds only the field that is active, so most comparisons here cover the **first active field** of a
screen, not every field.

## Do ids survive leaving a screen and coming back?

**Yes, in every case seen.**

| Screen | Check | Result |
|---|---|---|
| A | opened 07:38, left, opened again 08:58 (`073819-scr-a`, `085825-stab-away`), `compare_dumps.py` logic | stable: same id `#20001`, same place |
| 1099R, B&D, Broker, SSA-1099, MortgInt | first active field, navigation visit against the later sweep | same id, same place |
| W2 | 51 readings with `#20000` or `#20001` active | each id always at the same place |

`#20000 + n` went with status bar `Zip:n+1` in all 32 screen and field pairs checked, without exception.

`compare_dumps.py` reports `stable: false` when **another field is active** in the second reading, even though no
id changed (`074015-scr-k1` against `085911-scr-stab-k1-u2`). Compare readings with the same active field.

## Do ids survive switching units?

**Yes for K-1: all 96 fields Tab reaches** on K1 (19), K1-2 (46) and K1-3 (31). Unit 1 was read on 2026-12-28,
unit 2 on 2026-12-30: same ids, same kinds, same places, same Tab order. S buttons are left out, they all share `#65535`.

One label differed: `#20016` on K1 is Final Schedule K-1, but on unit 2 its name carried the label of a field on
screen A, the screen visited just before. The label was stale, the id right (`20261230-052411-stab4-u2-k1`).

**Still do not count Tabs.** On K-1 Tab skips filled boxes (`screens/k1.md`). On K1 the boxes noted as filled on unit 1
are filled on unit 2 as well, so the equal order does not show what happens when other boxes are filled. Check the id after each Tab.

## Do ids survive restarting UltraTax?

**Yes for the same 96 K-1 fields**: UltraTax was closed and opened again between the two readings. After opening
the client it returned to the unit and field left before.

The id of the **Input Screen window changed** from `#65280` to `#65281`. Find that window by its name.

## Not stable

- **Id of the Input Screen window**: see above.

- **Label of the active field**: can be stale, cut or a neighbour's (`screens/README.md`).
- **Place on screen**: long screens scroll, so different fields share one place.
- **Element numbers of `explore.py look`**: valid for that one reading only.

## Not tested

- W2 units (the explorer cannot switch them), Rent and Business units.
- Other screens after a restart; another client; an UltraTax update. Ids are
  positions, so an update that adds a field would probably shift the ones after it (guess).
