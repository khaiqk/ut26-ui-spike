# Dialogs

## Overrule (unexpected, 2026-12-28 06:41)

- Window "Overrule" `#OverruleWarning`, a child of the main window, which is disabled meanwhile.
  `explore.py windows` does not list it as a separate window; `look` does show it.
- Text: a Proforma field was overruled from its value to blank, and the new value will be used in the calculation.
  It also says the calculated value can be restored from the right mouse menu.
- Controls: CheckBox `#checkBox_dontShowAgain`, Button OK `#button_OK`, a link to
  Setup > User Preferences > Data Entry, title bar Close. There is no Cancel.
- Field on screen: W2 > General Info, "T, S".
- Source: look and shot `20261228-0641*-dialog-overrule`.
- Closed by a person, who also restored the value. Verified in look `20261228-065450-main-closed`.
- Edit > Undo afterwards listed both changes of this field.
- 2026-12-29: after UltraTax was closed and reopened, the user found "T, S" still at its restored value.

What is known about the cause:

| Time | Observation |
|---|---|
| 06:40:30 | Window minimized; no field control in the tree, so its value is unknown |
| 06:40:56 | `click` on Help restored the window; the click opened the System menu instead |
| 06:41:00 | Screenshot: "T, S" is already blank, with the cursor in it. No dialog |
| 06:41:08 | `key esc`, the only key sent |
| 06:41:12 | Focus is outside the application. No dialog |
| 06:41:26 | Dialog present |

The field was blank before `esc` was sent. Whether it was already blank before the click at 06:40:56
is not known. Guess: the notice appeared when the field lost the focus.

## Missing EFIN (2026-12-28 07:09)

- Window "UltraTax CS", a child of the main window, which is disabled meanwhile. Text: no Electronic Filing
  Identification Number has been entered; enter it under Setup > Office Configuration.
- Controls: Button OK `#1`, title bar Close. No Cancel.
- Appeared on leaving the folder Electronic Filing for Payments. Closed with `key esc`; Payments then opened.
- Source: look `20261228-071012-dialog-elf-payments`.

## Data Sharing - Pending Updates (2026-12-29 09:12)

- Window "Data Sharing - Pending Updates", a child of the main window. Present after the client was opened.
- Text: one category has pending updates; a series of dialogs follows to process them. A list shows category
  (here a bank entry), description (with a full TIN, unmasked in the screenshot) and source (another UltraTax client).
- Controls: Button Review... `#1`, title bar Context help and Close. No Cancel. Review was not clicked.
- Closed with `key esc`; the input screen was usable again. It was there again on 2026-12-30 and was closed the same way: closing does not settle the update.
- For code: check for it after opening a client. Whether to accept shared data is for a person to decide.
- Source: look `20261229-*-restart-start`.

## Overrule for a calculated field (2026-12-30, while typing a made-up W-2)

- Comes when the field is left after typing over a figure in blue: "You have overruled a Calculated field from '55,000'
  to '60,000', and your new value will be used in the calculation." Same window and controls as above.
- For a carried-over value the text says "Proforma field" instead.
- `enter_w2.py` presses OK only when the notice names an amount of the form for boxes 3 to 6 or 16, and leaves
  "Do not present this informational notice again" alone.
- With box 3 typed, box 5 still followed box 1: it went from 59,000 to 55,000 when box 1 was typed.
