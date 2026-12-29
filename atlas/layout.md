# Layout of the main window

Read on 2026-12-28 with one client open on Income > W2 > General Info. This describes that screen, at
125% display scaling with the window maximized.

Sources: look `20261228-064030-main-start` (minimized), look `20261228-065450-main-closed` and shot
`20261228-065451-main-closed` (normal), all under `sessions/`, local only.

| Area | Where | In the control tree | Readable as text |
|---|---|---|---|
| Title bar | top | Window (root) | yes: program year, return type, client id and name, active view |
| Menu bar | below the title | MenuBar "Application" `#MenuBar`: File, Edit, View, Utilities, Setup, Window, Help | names yes; items once opened, see `menus.md` |
| Toolbar | below the menu | ToolBar `#59392` | most buttons are named, with their shortcut; five SplitButtons have no name |
| Input search ("Find input for...") | toolbar | Edit `#34536` | yes, with `--values` |
| Tax Automation, client group, Home Page | right of the toolbar | Buttons `#1303`, `#1110`, `#1111` | yes |
| Jurisdictions | left, top | Tab `#48879`: US, NC, VA | names yes |
| Folder list | left | Tree `#53261`, 31 TreeItems (General ... Non Calculating) | names yes; icon differences only from a screenshot |
| Forms of the folder | above the input area | Tab `#1709`: W2, B&D, Broker, Income, Refunds, 1099M, 1099NEC, 1099K, 1099C, W2G, 2439, 6781, FEC, 8992 | names yes; the square marks only from a screenshot |
| Sections of the form | below the forms | Tab `#1710`: General Info, W2 Facsimile, State/City | names yes; the dot marks only from a screenshot |
| Input area | centre | Pane `#59664` | only the field being edited (below) |
| Status bar | bottom | StatusBar `#59393`, 7 Texts | yes, but only while a field is active |

## Where the context is shown

- **Client** (id and name): window title, as text.
- **Tax year**: window title, as text. The input area also shows "W2 (2026)", screenshot only.
- **Form**: the name of the active field's ComboBox, `Input screen W2: Wages, Field , S, data is <value>`.
  It holds the screen, the field label (cut: the screen shows "T, S") and the current value. The selected
  form tab and folder are visible in the screenshot; `look` does not print a selected state.
- **Unit**: status bar text 2 showed the employer name of the W2 on screen. Guess: this is the unit.
  It was empty while UltraTax did not have the focus.
- **Status bar text 1**: a description of the highlighted menu item.
- **Status bar texts 4 to 7**: `Zip:1` (field position), `TSJ` (kind of value), `No change`, `T111010`.
  The meaning of the last two is not established.
  `No change` was still displayed with the Overrule dialog open, so it must not be used as proof
  that nothing changed.

## The input area is drawn, not built from controls

The screenshot shows about a dozen fields, but the tree holds only the field being edited: ComboBox
`#20000` with a child Edit `#1001`. Labels and other fields are absent from the tree.
The id belongs to the field's position on the screen, and the label in the name can be stale: see `navigation.md`.

## The active field needs the focus

In the readings taken with UltraTax minimized or behind another window, the ComboBox and Edit are missing and
status bar texts 1 to 6 are empty. Code must bring the window to the front before reading a field.
