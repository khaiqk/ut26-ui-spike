# Open questions

## Refusals

| When | Step | Reason | Meaning |
|---|---|---|---|
| 06:48:14 | `key left` | the keyboard focus is not in the application | The open menu had closed by itself and the focus had left UltraTax for a moment. No key was sent. The menu was opened again by clicking File. |
| 07:03:08 | `click` on the folder Retirement | the window is minimized | Restored by a person, not by the explorer. |
| 06:58:03 | dry run on "Input screen overview" | inside a dialog | See point 8 below. |
| 06:59:53 | `key down` on "T, S" | sets a value | Deliberate test of the new rule. |
| 07:06:47 | `click` on Income | no longer that control | The tree had moved. Read again, then clicked. |
| 07:08 to 07:14 | `click` on K1 and one of its units, Personal Sale, Foreign Bank & Asset, Foreign Exclusion, 1040 Adjustments, Elections, Review | not visible | Pushed out of view by an expanded folder. Clicked after collapsing it. |
| 07:09 to 07:10 | `click` on 11 folders | disabled | The EFIN notice was open. |
| 07:11:19 | `click` on Rent & Royalty | would land on a Pane | A tooltip covered it. |
| 08:59:14 | `key tab` on K1, unit 2 | the keyboard focus is not in the application | Focus left UltraTax between two Tabs. From then on every screenshot failed too. Session active, not locked. Guess: the Remote Desktop window was minimized. |
| 2026-12-29, after 09:13 | `click` on Itemized Deductions, K-1 unit 2, K1-2, K1-3, and `key tab` | would land on VS Code; focus not in the application | UltraTax did not come to the front, and screenshots failed again. Same guess as the day before. Nothing was clicked. |

## For a person to fix in the explorer

1. FIXED 2026-12-28: menu bar clicks missed at 125% scaling, because UI Automation reports the bar at
   unscaled coordinates. `click` now takes the place from Windows, and refuses when another control is there.
2. FIXED 2026-12-28: `click` worked on a minimized window. Now refused.
3. FIXED 2026-12-28: arrow and paging keys were allowed in the text box of a combo box. Now refused.
4. FIXED 2026-12-28: undo, cut, paste, reassign, sync, close client, email and repair are now blocked, and so
   is every item of a menu with a blocked name (Undo, Send to).
5. **`shot` crashes** when the window is minimized, and failed twice with `screen grab failed` otherwise.
   The second came back at 08:59 and lasted for minutes. Guess: a minimized Remote Desktop window.
   Measured 2026-12-29 09:17 while it failed: session active, input desktop normal, but no foreground window, no
   cursor position, and copying the screen fails with error 6. Windows is not drawing the desktop, which fits.
   Data-entry code will meet this too: check that the screen can be captured before starting.
6. **Screenshots are not masked**, and capture whatever covers UltraTax. Full EINs are visible in them.
7. **Section tabs are drawn narrower than they report** (General Info, W2 Facsimile, State/City). A click on
   State/City would land right of the visible tab. The new check does not notice, since it relies on the
   same coordinates. Look or take a screenshot after clicking a section tab.
8. **Buttons on the input screen are refused as if in a dialog**, e.g. "Input screen overview" (dry run):
   the input screen is itself a Window inside the main window.
9. FIXED 2026-12-28: menu items without a name passed the guard, Add Unit in the W2 unit menu among them. Now
   refused. So the explorer cannot switch W2 units through that menu.

## About UltraTax

1. What blanked "T, S" on the W2? See `dialogs.md`.
2. When is a typed value saved: on leaving the field, or with File > Save? Undo listed the changes to the
   field individually, so they are recorded per field; whether that means saved is not known.
3. Undo exists (Edit > Undo, Ctrl+Z) and lists single changes plus Undo all Changes. How far back does it go,
   and does it survive closing the client?
4. A unit is added with Edit > Add Unit (Ctrl+A), judging by the name. What it does is not known.
5. What are Tax Automation, Data Sharing > Updates and SurePrep > Integration? See `menus.md`.
6. ANSWERED 2026-12-28 by the user: the client's data is made up.
7. After visiting other screens Edit > Undo was disabled, though it had listed two changes before. Does leaving a
   screen save the changes and empty the list?
8. (answered for K1 1041: a blank screen, no unit until data is typed) What happens on clicking an empty folder form (Farm ...)?
9. How does code reach a field that Tab skips (TSJ boxes, box 15 of the 1099-R, filled boxes on K1)? A click on its place, or a key that
   jumps to a position (status bar "Zip")?
10. What do the statements behind the S buttons look like? Interest, sales and W-2 boxes 12 and 14 depend on them.
    Opening one needs Ctrl+E or a click, neither of which the explorer allows on them.
    PARTLY ANSWERED 2026-12-30: Interest, dividends and sales on B&D, and sales on Broker, are
    grids, fully readable (`screens/bd-*.md`). So are W-2 boxes 12 and 14
    (`screens/w2-box12.md`, `screens/w2-box14.md`).
11. Form 1098: MortgInt or Screen A? UltraTax says never both. A tax decision.
12. Do ids survive another client or an update? They did survive a restart on K-1 (96 fields). See `stability.md`.
13. Answered: the SSN is read on General > 1040, see `screens/1040.md`.
14. How does code know that a value was accepted: does the value read back change at once or on leaving the field?
15. Does UltraTax warn about a duplicate entry (the same W-2 or 1099 twice)? Not seen; needs typing.
16. Where does foreign tax paid (1099-INT box 6, 1099-DIV box 7) go? No column in the two statements.
17. Which codes do 8949 Box, 1099B Errors, Type, Force and Form take in the sales statement?
18. Answered: qualified tips and overtime are two statements on OtherAdj, see `screens/otheradj.md`.
19. Which codes does W-2 box 14 take, and which text on the paper form belongs to which?
20. Answered on 2026-12-31: Schedule B does subtract an interest line with Type Code 6 (bond premium). Form View opens with View > Form.
21. Why does UltraTax crash? Three times on 2026-12-30 (11:34, 19:58, 23:06) in `mfc140.dll` at the same offset `0x0029ea0e`,
    each time while a script was moving between screens or units; the last time from K1-5 to 1116, right after typing. Since
    then the scripts wait longer after such a click, before they ask Windows for the controls again, and write what they do
    (no values) to `sessions/trace.log`. Whether that helps is not known. Another crash (16:30, `wintax.dll`)
    came without a script. A fifth, 2026-12-31 13:58:00, was of another kind: in `utw26.exe` itself (exception `0xc0000409`,
    offset `0x00009a86`), while a script pressed Tab on K1-2, after box 11A and at field 20024. The client had been open for
    about an hour and a half, with nine forms typed before it. Whether the long session matters is not known.
    Until this is known, the scripts are for the test client only.
22. **For the tax preparer, not decided here:** B&D has one foreign country (code 20008, name 20009) for all payers together. How are
    two 1099s with foreign tax from two different countries entered? Diagnostics names B&D, Broker and 1116 as places for a
    country. Until this is answered
    the scripts type the country a person gives, and stop when B&D already names another one. See `screens/bd-boxes.md`.
23. After Form View has been open, the scripts stop with "the input area was not found": UltraTax seems to keep the form as a second
    window inside. Closing and opening the client clears it (seen 2026-12-31).
