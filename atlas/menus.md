# Menus

Read on 2026-12-28 in a 1040 client, input screen view, W2 > General Info. All seven menus and every
enabled submenu were opened; no item was run. "Attached Text" is a disabled submenu and was not opened.
Looks are under `sessions/looks/`; the screenshots `*-menu-<name>.png` under `sessions/shots/`.

"Blocked" is what `spike/guard.py` says about the item's name, evaluated on the saved readings.
These items were not clicked, so no refusal was provoked. Every item under Undo and Send to is blocked too. Which items are enabled may depend on the
screen and field in use.

## Anything that replaces Source Data Entry?

No menu item is called Source Data Entry. Candidates, by name only; none was opened:

| Item | Why it is of interest |
|---|---|
| Utilities > Data Sharing > Updates... | named in EXPLORING.md; not blocked by the guard |
| Utilities > Data Sharing > Imported Fields Listing... | suggests that UltraTax tracks which fields were imported; not blocked |
| Utilities > Data Sharing > Relationships... | not blocked |
| Utilities > SurePrep > Integration... | integration with a document-scanning product (guess) |
| Edit > Import spreadsheet... | disabled on this field; may be enabled in other fields or screens (guess) |
| Tax Automation (Ctrl+W), toolbar button `#1303` | not in any menu; purpose unknown |
| View > Data Entry Mode | purpose unknown; it may be a toggle, so not tried |
| Utilities > Trial Balance Excel Import..., Fixed Assets CS (Import), Third Party | business and accounting imports, judging by their names |

## How to open them

- Works: click **File**, then `key right` from menu to menu, `key down` or `key up` to an item with a
  submenu, `key right` to open it, `key esc` to go back one level.
- Also works since the fix of 2026-12-28: clicking any menu name. Other code must not trust the coordinates
  UI Automation gives for the menu bar: they are unscaled (at 125%, Help opened Window).
- The first status bar text describes the highlighted item.

## Items

### File

Look: `20261228-064845-menu-file.json`

| Item | Shortcut | Id | Notes |
|---|---|---|---|
| New Client... | Ctrl+N | 57600 | blocked: 'new' |
| Open Client... | Ctrl+O | 57601 |  |
| Client Properties... |  | 41063 |  |
| Close Client |  | 41012 | blocked: 'close client' |
| Save | Ctrl+S | 41065 | blocked: 'save' |
| Save As... |  | 41077 | blocked: 'save' |
| Rename... |  | 41069 | blocked: 'rename' |
| Delete... |  | 41066 | blocked: 'delete' |
| Backup... |  | 41087 | blocked: 'backup' |
| Restore... |  | 41068 | blocked: 'restore' |
| Send to |  | - | submenu, blocked: 'send' |
| Print Returns... | Ctrl+P | 57607 | blocked: 'print' |
| Print Extensions... |  | 41397 | blocked: 'print' |
| Print Input Screens... |  | 41399 | blocked: 'print' |
| Print Organizers... | Ctrl+G | 41131 | blocked: 'print' |
| Preview... |  | 42523 |  |
| Print Current Page | Ctrl+1 | 42522 | blocked: 'print' |
| Email re: Missing Data |  | 41276 | blocked: 'email' |
| Print Spooled Returns |  | 41088 | disabled, blocked: 'print' |
| (recent client 1) |  | 41089 |  |
| (recent client 2) |  | 41090 |  |
| Sign Out |  | 41409 | blocked: 'sign out' |
| Exit |  | 57665 | blocked: 'exit' |

### Send to

Look: `20261228-065319-submenu-send-to.json`

| Item | Shortcut | Id | Notes |
|---|---|---|---|
| Email Recipient... |  | 41114 | blocked: 'email' |
| File... |  | 41115 |  |
| Support... |  | 41430 |  |

### Edit

Look: `20261228-064854-menu-edit.json`

| Item | Shortcut | Id | Notes |
|---|---|---|---|
| Cut | Ctrl+X | 57635 | disabled, blocked: 'cut' |
| Copy | Ctrl+C | 57634 | disabled |
| Paste | Ctrl+V | 57637 | blocked: 'paste' |
| Undo | Ctrl+Z | - | submenu, blocked: 'undo' |
| Client Specific Paragraph |  | 41073 |  |
| Electronic Filing Attachments... |  | 41145 | disabled |
| Client External Documents |  | - | submenu |
| Add Unit | Ctrl+A | 42524 | blocked: 'add' |
| Edit Statement... | Ctrl+E | 44403 | disabled |
| Delete Screen Data |  | 44401 | blocked: 'delete' |
| Reassign Input Screen... |  | 44415 | disabled, blocked: 'reassign' |
| Field Note |  | - | submenu |
| Tickmark |  | - | submenu |
| Client Note... |  | 42526 |  |
| Attached Text |  | - | disabled, submenu |
| Impromptu To Do... |  | 42540 |  |
| Estimated Value... |  | - | submenu |
| Custom Fieldview... |  | 42525 | disabled |
| Custom Statements... |  | 44416 | disabled |
| Calculator... | F7 | 42099 | disabled |
| Import spreadsheet... |  | 44279 | disabled, blocked: 'import' |

### Undo

Look: `20261228-065201-submenu-undo.json`

| Item | Shortcut | Id | Notes |
|---|---|---|---|
| (one line per change: field and value) |  | 41171 |  |
| (one line per change: field and value) |  | 41172 |  |
| Undo all Changes |  | 41405 | blocked: 'undo' |

### Client External Documents

Look: `20261228-065213-submenu-client-external-documents.json`

| Item | Shortcut | Id | Notes |
|---|---|---|---|
| Add/Edit Links... |  | 41273 | blocked: 'add' |

### Field Note

Look: `20261228-065229-submenu-field-note.json`

| Item | Shortcut | Id | Notes |
|---|---|---|---|
| Add/Edit Field Note... |  | 42527 | blocked: 'add' |
| Delete Field Note |  | 44380 | disabled, blocked: 'delete' |
| Delete Input Screen Field Notes |  | 44381 | blocked: 'delete' |
| Delete All Input Screen Field Notes |  | 44382 | blocked: 'delete' |

### Tickmark

Look: `20261228-065241-submenu-tickmark.json`

| Item | Shortcut | Id | Notes |
|---|---|---|---|
| Add/Edit Tickmark... |  | 42529 | blocked: 'add' |
| Delete Tickmark |  | 44383 | disabled, blocked: 'delete' |
| Delete Input Screen Tickmarks |  | 44384 | blocked: 'delete' |
| Delete All Input Screen Tickmarks |  | 44385 | blocked: 'delete' |

### Estimated Value...

Look: `20261228-065255-submenu-estimated-value.json`

| Item | Shortcut | Id | Notes |
|---|---|---|---|
| Add/Edit Estimated Value |  | 42557 | blocked: 'add' |
| Continuous Mode |  | 42561 |  |
| Delete Estimated Value |  | 42562 | disabled, blocked: 'delete' |
| Delete Input Screen Estimated Values |  | 42563 | disabled, blocked: 'delete' |
| Delete All Input Screen Estimated Values |  | 42564 | disabled, blocked: 'delete' |

### View

Look: `20261228-064903-menu-view.json`

| Item | Shortcut | Id | Notes |
|---|---|---|---|
| Input Screen | Ctrl+I | 41075 |  |
| Client Organizer | Ctrl+R | 42536 |  |
| Allocation... | Ctrl+B | 44573 |  |
| Form | Ctrl+F | 41076 |  |
| Client View |  | 41274 | disabled |
| Thumbnail of Client View |  | 41275 | disabled |
| Prior Year Data | F8 | 42533 |  |
| Return Summary | Ctrl+Q | 41086 |  |
| Diagnostics | Ctrl+D | 42530 |  |
| View/Customize Invoice |  | 42539 |  |
| Data Entry Mode |  | 41411 |  |
| Web Research |  | - | submenu |
| Next State | Ctrl+F11 | 44400 |  |
| 1 Federal |  | 44432 |  |
| 2 North Carolina |  | 44433 |  |
| 3 Virginia |  | 44434 |  |

### Web Research

Look: `20261228-065144-submenu-web-research.json`

| Item | Shortcut | Id | Notes |
|---|---|---|---|
| Government |  | - | submenu |

### Government

Look: `20261228-065434-submenu-government.json`

| Item | Shortcut | Id | Notes |
|---|---|---|---|
| W-2, Instructions for Forms W-2 and W-3 |  | 44154 |  |
| IRS Payment Agreement |  | 44155 |  |
| IRS e-file for Individual Income Tax Returns |  | 44156 | blocked: 'e-file' |
| IRS e-file Table of PDF Attachments |  | 44157 | blocked: 'e-file' |
| What to Expect for Refunds This Year |  | 44158 |  |
| IRS Where's My Refund |  | 44159 |  |
| FEMA Declared Disasters |  | 44160 |  |
| healthcare.gov Health coverage and your federal income taxes |  | 44161 |  |
| cms.gov Centers for Medicare and Medicaid (CMS) tax information |  | 44162 |  |
| Clean Vehicle Tax Credits |  | 44163 |  |
| Form 1099-K Frequently Asked Questions |  | 44164 |  |
| Section 199A - Qualified Business Income Deduction (QBID) FAQs |  | 44165 |  |
| Trump Accounts website |  | 44166 |  |
| Trump Account Election(s) |  | 44167 |  |
| Trump Accounts App and Next Steps |  | 44168 |  |
| VIN Decoder to Identify a Vehicle’s Plant of Manufacture (NHTSA) |  | 44169 |  |
| Virtual currency: IRS guidance on tax treatment of reporting obligations |  | 44170 |  |
| Virtual Currency Transactions FAQs |  | 44171 |  |
| BSA E-Filing System |  | 44172 |  |
| Pub509, Tax Calendars |  | 44173 |  |
| Pub1345, Handbook for Authorized IRS e-file Providers of Individual Income Tax Returns |  | 44174 | blocked: 'e-file' |
| Pub4164, Modernized e-File (MeF) Guide for Software Developers And Transmitters |  | 44175 | blocked: 'e-file' |
| Pub4557, Safeguarding Taxpayer Data |  | 44176 |  |
| Protection Plus Audit Assistance Enrollment |  | 44177 |  |
| FinCEN Beneficial Ownership Information (BOI) |  | 44178 |  |
| FinCEN Beneficial Ownership Information (BOI) FAQs |  | 44179 |  |
| FinCEN Filing the Beneficial Ownership Information Report (BOIR) |  | 44180 |  |
| FinCEN (BOIR) Quick Reference Guide and Step-by-Step Instructions |  | 44181 |  |

### Utilities

Look: `20261228-064912-menu-utilities.json`

| Item | Shortcut | Id | Notes |
|---|---|---|---|
| Proforma... |  | 41079 | blocked: 'proforma' |
| Sync Clients to ultratax.com... |  | 41434 | blocked: 'sync' |
| Client Status... | F5 | 41116 | disabled |
| Data Sharing |  | - | submenu |
| Blank Forms/Input Screens... |  | 41078 |  |
| Custom Fieldview Editor |  | 41401 |  |
| Mailing Labels |  | - | submenu |
| Client Listing Reports... |  | 41099 |  |
| Reassign Clients... |  | 41127 | blocked: 'reassign' |
| Electronic Filing Status... | Ctrl+T | 41429 |  |
| Electronic Filing Status (Original)... |  | 41118 |  |
| Filing Status Optimization... |  | 41100 | disabled |
| Family Transfer Utility... |  | 41104 |  |
| SurePrep |  | - | submenu |
| CS Connect... | Ctrl+K | 41106 |  |
| Fixed Assets CS (Import) |  | 41101 | blocked: 'import' |
| Trial Balance Excel Import... |  | 41112 | blocked: 'import' |
| Third Party |  | - | submenu |

### Data Sharing

Look: `20261228-065010-submenu-data-sharing.json`

| Item | Shortcut | Id | Notes |
|---|---|---|---|
| Updates... |  | 41117 |  |
| Relationships... |  | 41125 |  |
| Sync with Practice CS... |  | 41404 | disabled, blocked: 'sync' |
| Imported Fields Listing... |  | 41272 |  |

### Mailing Labels

Look: `20261228-065022-submenu-mailing-labels.json`

| Item | Shortcut | Id | Notes |
|---|---|---|---|
| Government... |  | 41154 |  |
| Client... |  | 41155 |  |
| Custom... |  | 41156 |  |

### SurePrep

Look: `20261228-065041-submenu-sureprep.json`

| Item | Shortcut | Id | Notes |
|---|---|---|---|
| Integration... |  | 41426 |  |
| Retrieve status of TaxCaddy client creation |  | 41433 |  |

### Third Party

Look: `20261228-065055-submenu-third-party.json`

| Item | Shortcut | Id | Notes |
|---|---|---|---|
| Accounting Power (Import)... |  | 41140 | blocked: 'import' |
| Accounting for Practitioners (Import)... |  | 41189 | blocked: 'import' |
| Dillner's FCAS (Import)... |  | 41142 | blocked: 'import' |
| ProSystem fx Engagement (Import)... |  | 41392 | blocked: 'import' |
| Universal Business Computing Company (Import)... |  | 41143 | blocked: 'import' |

### Setup

Look: `20261228-064920-menu-setup.json`

| Item | Shortcut | Id | Notes |
|---|---|---|---|
| Security... |  | 41245 |  |
| System Configuration... |  | 41001 |  |
| Office Configuration... |  | 41391 |  |
| User Preferences... |  | 41002 |  |
| Client Communications... |  | 41148 |  |
| 1040 Individual... |  | 41211 |  |
| 1120 Corporation... |  | 41212 |  |
| 1065 Partnership... |  | 41213 |  |
| 1041 Fiduciary... |  | 41214 |  |
| 706 Estate Tax... |  | 41217 |  |
| 709 Gift Tax... |  | 41218 |  |
| 990 Exempt Organizations... |  | 41216 |  |
| 5500 Benefit Plans... |  | 41215 | disabled |
| 2290 Heavy Vehicle Use Tax... |  | 41219 | disabled |

### Window

Look: `20261228-064743-menu-help.json`

| Item | Shortcut | Id | Notes |
|---|---|---|---|
| Display Settings... |  | 42549 |  |
| Display Configurations |  | - | submenu |
| Switch Form && Input Screen Positions |  | 41186 | disabled |

### Display Configurations

Look: `20261228-064955-submenu-display-configurations.json`

| Item | Shortcut | Id | Notes |
|---|---|---|---|
| 1-monitor configuration #1 |  | 41367 |  |

### Help

Look: `20261228-064807-menu-help.json`

| Item | Shortcut | Id | Notes |
|---|---|---|---|
| Help and Support |  | 57666 |  |
| Chat Support |  | 41294 |  |
| Keyboard Help |  | 42090 |  |
| Alerts and Notices |  | 41412 |  |
| Form and E-File Approval |  | 41427 | blocked: 'e-file' |
| E-File Help and Support |  | 41395 | blocked: 'e-file' |
| Learning Center |  | 41428 |  |
| Ideas Community |  | 41388 |  |
| Tax Subject Index... | Ctrl+H | 42528 |  |
| Bulletins... |  | 42532 |  |
| CS Professional Suite Home Page |  | 41291 |  |
| Video Library |  | 41413 |  |
| IRS e-services |  | 41167 |  |
| Repair... |  | 42521 | blocked: 'repair' |
| About UltraTax CS... |  | 57664 |  |

