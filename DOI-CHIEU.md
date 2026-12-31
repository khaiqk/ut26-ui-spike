# Bảng đối chiếu trên Form View

Soạn 2026-12-30. Các phần A đến E cộng từ 52 form giả (trừ hai SSA-1099 đã xóa) và **chưa gồm các form gõ ngày 2026-12-31**: tám file của portal ở mục F, 12 form gõ bằng `enter_portal.py` ở mục G. Đây là số **do các form giả đóng góp**, tính từ dữ liệu
nhập, chưa ai so với tờ khai. Client còn dữ liệu năm trước (Business, Rent & Royalty, IRA...), nên tổng của một dòng có
thể lớn hơn. Khi lệch, so theo từng payer ở phần "Gồm".

Tên dòng theo mẫu 2025; mẫu 2026 có thể đổi số dòng, nên tìm theo tên.

## Trước khi so

- [x] W-2 unit 3 dở dang (55,000) đã xóa ngày 2026-12-30; 8 unit còn lại đã đọc lại, không đổi.
- [x] SSA-1099 của S đã xóa, vì client là Single; unit giả của T cũng đã xóa ngày 2026-12-31 để nhập file SSA-1099 của portal.
- [ ] Ghi lại các thông báo (diagnostics) của UltraTax.

## A. Các dòng cộng thẳng từ form

| Xong | Dòng | Số phải thấy | Gồm |
|---|---|---|---|
| [ ] | 1040, wages (1a) | **332,500** | W-2: unit 1 63,000; TIPPED DINER SEVEN 31,000; SAMPLE WORKS TWO 47,000; DEMO TRADING THREE 80,000; TRIAL SERVICES FOUR 31,000; MOCKUP FOODS FIVE 42,000; PRACTICE GOODS SIX 38,500 |
| [ ] | Schedule C, statutory employee | **55,000** | TEST EMPLOYER ONE: form giả đánh dấu Statutory employee, nên thường không vào dòng wages. Nếu wages là 387,500 (đã xóa unit 3) thì UltraTax đã đưa cả số này vào đó |
| [x] | 1040, thuế khấu trừ từ W-2 (25a) | **40,900** | 2,900 + 7,100 + 6,000 + 5,200 + 9,100 + 2,900 + 4,100 + 3,600 |
| [ ] | 1040, thuế khấu trừ từ 1099 (25b) | **6,532** | 1099-R 1,200 + 500 + 2,222; INT 207 + 60; DIV 348; 1099-G 520 + 315 + 90; consolidated 181; SSA của T 889 |
| [x] | Schedule B, interest (2b) | **8,647** | TRIAL PREMIUM TRUST 1,075 - 60 bond premium (**nếu tổng là 8,767 thì UltraTax đã cộng 60 thay vì trừ: báo lại**); TRIAL BOND BANK 855 (gồm 215 trái phiếu chính phủ); TRIAL BROKERAGE TWO 255 (gồm 160); Ngân hàng có sẵn 1,234; SAMPLE SAVINGS BANK 842; DEMO CREDIT UNION 1,508; SAMPLE BROKERAGE ONE 310 + 75 + 128; TRIAL BROKERAGE SIX 85; K-1 1065 210 + 35 + 90 + 110 + 210 + 55; K-1 1120S 95 + 60 + 35 + 130 + 310 + 40; K-1 1041 420 + 90 + 310 + 140 |
| [x] | Schedule B, ordinary dividends (3b) | **13,400** | TRIAL WORLD FUND 1,450; TRIAL BROKERAGE TWO 780; TRIAL BROKERAGE FIVE 460; SAMPLE INDEX FUND 2,500; DEMO EQUITY FUND 980; SAMPLE BROKERAGE ONE 1,500 + 640 + 910; K-1 1065 400 + 260 + 640; K-1 1120S 160 + 220; K-1 1041 1,300 + 260 + 420 + 520 |
| [x] | 1040, qualified dividends (3a) | **10,140** | 1,100; 640; 300; 1,800 + 980; 900 + 500 + 700; 300 + 180; 120 + 150; 1,100 + 200 + 300; K-1 TRIAL WORLD PARTNERS 480, TRUST 390 |
| [x] | 1040, tax-exempt interest (2a) | **1,360** | TRIAL BOND BANK 500 (530 - 30 premium); TRIAL WORLD FUND 260; TRIAL BROKERAGE TWO 210 + 145; K-1 TRIAL CREDIT PARTNERS 95, CORP 70, TRUST 80 |
| [x] | 1040, IRA distributions (4a / 4b) | **6,667 / 6,778** | 1099-R DEMO IRA CUSTODIAN 5,000 / 5,000; BOT TEST PAYER NAME 1,667 / 1,778 (file của portal: phần chịu thuế cố ý lớn hơn tổng, xem UltraTax xử lý thế nào). Form đầu có mã 1 (rút sớm): Diagnostics báo UltraTax đang tính thuế rút sớm ở Form 5329, dù taxpayer trên 59 1/2 tuổi (10% là 500) |
| [x] | 1040, pensions and annuities (5a / 5b) | **12,000 / 11,000** | 1099-R SAMPLE PENSION TRUST, box 1 và 2a. UltraTax tự ghi 4,000 (box 9b) vào Investment/cost in contract: xem phần chịu thuế có còn là 11,000 không |
| [x] | 1040, social security (6a) | **556** | File SSA-1099 của portal, của T |
| [x] | Schedule 1, unemployment | **8,350** | SAMPLE UNEMPLOYMENT OFFICE 5,200; PRACTICE JOBLESS BENEFITS 3,150 |
| [x] | Schedule 1, other income: RTAA | **640** | TRIAL GRANTS AGENCY |
| [x] | Schedule 1, other income: taxable grants | **2,400** | TRIAL GRANTS AGENCY 1,500; MOCKUP GRANT OFFICE 900 |
| [x] | Schedule F, agricultural program payments, farm TRIAL ACRES | **2,710** | 2,400 + 310 market gain. **Nếu chỉ thấy 2,400 thì market gain chưa được tính: báo lại** |
| [ ] | Schedule 1, early withdrawal penalty | **37** | 12 + 25 |

## B. Schedule D và Form 8949

| Xong | Dòng | Số phải thấy | Gồm |
|---|---|---|---|
| [x] | 8949, ngắn hạn | **930** | CORP A 450; FUND C 0 (lỗ 300, wash sale cộng lại 300); CORP E 350; TRIAL COIN 250 và TRIAL TOKEN -120 (tài sản số) |
| [x] | Sch D dòng 1a, tổng ngắn hạn | **400** | TRIAL BROKERAGE SIX: 7,300 - 6,900, 14 giao dịch |
| [x] | 8949, dài hạn | **5,700** | CORP B 3,100; CORP D -600; CORP F 2,100; TRIAL FUND V 1,100 (ngày mua "Various"). **Màn hình nhập hiện dòng này là ngắn hạn, cột Force ghi dài hạn: xem nó có nằm đúng bên dài hạn không** |
| [x] | Sch D dòng 8a, tổng dài hạn | **2,700** | TRIAL BROKERAGE SIX: 12,500 - 9,800, 23 giao dịch; cũng do Force quyết định |
| [x] | Sch D, ngắn hạn từ K-1 | **-1,050** | -250 + 75 + 250 + 75, trừ 1,200 lỗ chuyển tiếp (1041 box 11 mã C) |
| [ ] | Sch D, dài hạn từ K-1 | **3,660** | 900 + 1,400 + 1,100 + 750 + 1,900 + 800 + 145 + 65 (28%), trừ 3,400 lỗ chuyển tiếp (1041 box 11 mã D) |
| [x] | Form 6781, section 1256 (1065 box 11C) | **-340** | Chia 40% ngắn hạn (-136), 60% dài hạn (-204) |
| [x] | Form 4797 / Sch D, section 1231 | **9,100** | 700 + 8,800 - 400 |
| [x] | Sch D, capital gain distributions | **1,270** | TRIAL WORLD FUND 320; SAMPLE INDEX FUND 600; SAMPLE BROKERAGE ONE 200 + 150 |
| [ ] | Sch D, tổng ngắn hạn / dài hạn | **144 / 22,226** | |
| [ ] | 1040, capital gain | **22,370** | Chưa gồm 120 và -90 từ Form 4684 (box 11B / 10B), xem phần D |

FUND C và TRIAL TOKEN phải nằm ở nhóm noncovered; các giao dịch còn lại ở nhóm covered. TRIAL COIN và TRIAL TOKEN phải nằm ở nhóm tài sản số.

## C. Schedule E, trang 2

Thu nhập đã trừ section 179. Basis chỉ nhập cho hai entity TRIAL WORLD, at-risk chỉ nhập cho TRIAL RISK PARTNERS, nên UltraTax có thể cảnh báo.

| Xong | Entity | Số phải thấy | Gồm |
|---|---|---|---|
| [ ] | SAMPLE PARTNERS FOUR | **26,500** | 24,000 - 1,500 + 6,000 (guaranteed) - 2,000 (179) |
| [ ] | DEMO RENTAL PARTNERS | **-4,300** | Passive; được phép trừ vì có 8,800 lãi 1231 passive cùng entity |
| [ ] | MOCKUP VENTURES SIX | **14,500** | 15,500 - 1,000 (179) |
| [ ] | SAMPLE SCORP FIVE | **28,700** | 31,000 - 800 - 1,500 (179) |
| [ ] | PRACTICE HOLDINGS SEVEN | **17,300** | 18,200 - 900 (179) |
| [ ] | TRIAL ENERGY PARTNERS | **4,200** | Passive. Còn 60 ở box 13I, chưa rõ UltraTax đưa vào đâu |
| [ ] | TRIAL FARMS INC | **8,800** | |
| [ ] | TRIAL CREDIT PARTNERS | **6,685** | 7,000 + 260 (11F) - 130 (11ZZ) - 90 (13N) - 310 (13V) - 45 (13ZZ) |
| [ ] | TRIAL CREDIT CORP | **6,330** | 6,200 + 240 (10ZZ) - 110 (12ZZ). Chưa tính 150 trồng rừng (12M) |
| [ ] | TRIAL WORLD PARTNERS | **5,200** | Có nhập basis: đầu năm 18,000, góp thêm 2,500, nhận phân phối 1,500 |
| [ ] | TRIAL WORLD CORP | **-900** | Lỗ được trừ hết, vì basis đầu năm 9,000 lớn hơn nhiều |
| [ ] | TRIAL LOAN CORP | **3,300** | Có 450 trả nợ vay cổ đông (box 16E), chưa nhập basis của khoản vay: xem UltraTax có báo gì không |
| [ ] | TRIAL RISK PARTNERS | **-2,600** | Có nhập at-risk: đầu năm 5,000, tăng 700, giảm 300, nên lỗ được trừ hết. Xem Form 6198 có hiện đúng các số này không |
| [ ] | Tổng partnership và S corp | **113,715** | |
| [ ] | SAMPLE TRUST SIX | **7,830** | 5,200 + 2,600 + 340 - 310 (depreciation) |
| [ ] | DEMO ESTATE TWO | **0** | Chỉ có interest, dividend và các mã box 11 |
| [ ] | TRIAL FAMILY TRUST | **0** | Chỉ có interest, dividend, lãi dài hạn và AMT |
| [ ] | TRIAL CREDIT TRUST | **300** | Box 5 |
| [ ] | TRIAL WORLD TRUST | **0** | Chỉ có dividend và thuế nước ngoài |

## D. Các dòng UltraTax phải tính thêm: xem có xuất hiện và có hợp lý không

Đây là ước tính, kém chắc hơn ba phần trên. Lệch ở đây chưa chắc là lỗi nhập.

| Xong | Dòng | Ước tính | Vì sao |
|---|---|---|---|
| [x] | 1040, social security chịu thuế (6b) | 473 | 85% của 556, vì thu nhập cao |
| [x] | Schedule 3, social security khấu trừ dư | 14,043 | Tổng box 4 là 25,482, trừ mức tối đa 11,439 (trần 2026 là 184,500, theo trí nhớ, cần kiểm lại). Chưa tính unit 3 |
| [ ] | Schedule SE, SAMPLE PARTNERS FOUR | 30,000 hoặc 28,000 | Box 14A; có thể trừ 2,000 section 179 |
| [ ] | Form 8995 / 8995-A, QBI | khoảng 97,200 | Từ 8 K-1 có QBI, đã trừ 179; còn trừ phần self-employment. Thêm 340 section 199A dividends (160 + K-1 85 + 40 + 55) |
| [ ] | Schedule 3, foreign tax credit (hoặc Form 1116) | 260 | 18 + 62 + 27 + K-1 64 + 37 + 52; thu nhập nước ngoài trên form 1116: 120 + 870 + 110 + 410 + K-1 640 + 310 + 520 |
| [ ] | Form 6251, private activity bond | 175 | 75 + 45 + 35 + 20 |
| [ ] | Tờ khai bang: trừ lãi trái phiếu chính phủ | 685 | 215 + 160 + 310; có thể là 663 nếu bang trừ bond premium 22 trước |
| [ ] | Schedule A, charity | 1,515 | 350 + 220 + 275 + 180 + 130 + 120, và 240 tài sản (có thể cần Form 8283) |
| [ ] | Schedule A, medical (trước giới hạn) | 2,700 | Medicare và Part D của T |
| [ ] | Form 4952, margin interest | 45 | SAMPLE BROKERAGE ONE, TEST-9001 |
| [x] | Schedule 1, excess deductions (1041 box 11 mã A) | 1,230 | 480 + 750 |
| [x] | Backup withholding từ K-1 | 230 | 1041 box 13 mã B: 75; 1065 box 15 mã O: 95; 1120S box 13 mã O: 60 |
| [ ] | Form 6251, các khoản AMT từ K-1 mới | xem từng khoản | 1065 box 17: -320, 75, 40; 1120S box 15: -140, 25; 1041 box 12: -20, 35, 60 |
| [x] | Credit từ K-1, từng form (Form 3800) | 1,200 | 5884: 210; 6765: 380; 8882: 125; 8941: 275; 7207: 115; 7218: 95. Số được dùng tùy giới hạn |
| [x] | Low-income housing credit (Form 8586) | 164 | 64 + 48 + 52 |
| [x] | Clean renewable energy bond credit (Form 8912) | 36 | TRIAL CREDIT TRUST |
| [x] | Recapture các credit | 214 | New markets 85; child care 60; refueling 41; housing (Form 8611) 28. Box 20M / 17L (33 và 44) cũng là số để tính recapture: xem UltraTax dùng ra sao |
| [x] | Cancellation of debt (1065 box 11E) | 180 | TRIAL CREDIT PARTNERS |
| [x] | Schedule 1, other income từ K-1 | 55 | 1065 box 11ZZ |
| [ ] | Form 4684, từ K-1 | 120 và -90 | 1065 box 11B; 1120S box 10B |
| [ ] | Real estate taxes / trồng rừng từ K-1 | 85 / 150 | 1120S box 12Z và 12M: xem UltraTax đưa vào đâu |
| [ ] | Dependent care benefits / tip | 2,000 / 100 | Box 10 và box 8 của TEST EMPLOYER ONE |
| [ ] | Schedule 1-A, tip / overtime đủ điều kiện | 2,600 / 850 (số nhập) | TIPPED DINER SEVEN. Khoản được trừ có thể là **0**: cả hai giảm dần khi thu nhập trên 150,000 (Single) |
| [ ] | State refund chịu thuế | tối đa 680 | SAMPLE REVENUE DEPT 412 + PRACTICE TAX DEPARTMENT 268. Tùy tờ khai năm trước. Thêm 350 của TRIAL GRANTS AGENCY, đánh dấu trade or business: xem UltraTax đưa vào đâu |
| [ ] | Form 8959 và 8960 | có xuất hiện | Thu nhập vượt 200,000 (Single) |

## E. Tiểu bang (chỉ từ form)

| Xong | Bang | Wages | Thuế khấu trừ |
|---|---|---|---|
| [ ] | NC | 264,500 | **11,653**: 1099-R 450 + 200; W-2 10,790; 1099-INT 33; 1099-G 180 |
| [ ] | CO | | **7,778**: 1099-R 3,667 + 4,111. Client chưa có tờ khai CO, nên có thể không hiện ở đâu |
| [ ] | VA | 123,000 | **6,095**: 1099-R 120; W-2 5,850; 1099-G 95 + 30 |

## F. Tám file của portal, cộng thêm vào các dòng trên

Tính từ số đã gõ, chưa ai so với tờ khai. Số trong file cố ý không hợp lý (qualified lớn hơn ordinary...), nên UltraTax có thể tự giới hạn.

| Xong | Dòng | Cộng thêm | Gồm |
|---|---|---|---|
| [ ] | W-2 box 1 | 1,556 | Đánh dấu Statutory employee: có thể vào Schedule C thay vì wages |
| [ ] | Thuế khấu trừ từ W-2 | 1,667 | |
| [ ] | Thuế khấu trừ từ 1099 | 31,777 | INT 2,333; DIV 2,889; 1099-G 1,333; consolidated 2,333 + 2,889 + 20,000 của sales |
| [ ] | Interest | 12,556 | INT 6,889 - 6,111 premium; consolidated như vậy; K-1 6,222 + 2,778 + 2,000 |
| [ ] | Tax-exempt interest | 24,944 | INT 1,344; DIV 3,778; consolidated 1,344 + 3,778; K-1 7,300 + 4,000 + 3,400 |
| [ ] | Ordinary dividends | 15,111 | DIV 1,889; consolidated 1,889; K-1 6,333 + 2,889 + 2,111 |
| [ ] | Qualified dividends | 15,666 | DIV 2,000; consolidated 2,000; K-1 6,444 + 3,000 + 2,222 |
| [ ] | Early withdrawal penalty | 4,000 | INT 2,000; consolidated 2,000 |
| [ ] | Capital gain distributions | 4,222 | DIV 2,111; consolidated 2,111 |
| [ ] | 8949, ngắn hạn / dài hạn | 5,000 / 13,333 | A 2,111 và B 2,889; D 3,666, E 4,445 và "other" 5,222 |
| [ ] | Unemployment | 111 | |
| [ ] | Other income: RTAA / grants | 1,556 / 1,667 | |
| [ ] | Schedule F, farm TRIAL ACRES | 4,333 | 1,889 + 2,444 market gain |
| [ ] | State refund, trade or business | 778 | |
| [ ] | CO, thuế khấu trừ | 29,000 | W-2 4,444 + 5,222; INT 7,667; DIV 8,778; 1099-G 2,889 |

Ba K-1 nên so theo tên entity: BOT TEST PARTNERSHIP NAME, BOT TEST CORPORATION NAME, BOT TEST NAME OF ESTATE OR TRUST. Số từng box
nằm trong file gốc.

## Kết quả

Xem trên Form View ngày 2026-12-31, chỉ đọc. Dòng đã đánh dấu là khớp sau khi cộng thêm mục F.

| Dòng lệch | UltraTax hiện | Đã tính | Ghi chú |
|---|---|---|---|
| Wages 1a | 386,000 | 332,500 | Hai W-2 statutory (55,000 và 1,556) cũng vào đây vì không có Schedule C; 3,056 ở box 11 chuyển sang Schedule 1 dòng 8t |
| 25b | 38,219 | 38,309 | 90 của MOCKUP GRANT OFFICE nằm ở 25c; tổng 25d đúng |
| Early withdrawal penalty | 4,052 | 4,037 | Bảng quên 15 ở box 13AB của TRIAL ENERGY PARTNERS |
| Sch D dòng 12 | 16,261 | 16,326 | 65 ở ô 28% (box 10S) chỉ vào bảng 28%, không vào tổng dài hạn |
| Schedule 1 dòng 4 | -1,120 | 1,120 | **Lỗi nhập:** box 11B / 10B i và ii là ô lỗ. Script đã sửa, client thử chưa sửa |
| Schedule E dòng 32 | 138,760 | khoảng 138,716 | Lệch 44, xem mục G |

Thuế khấu trừ tiểu bang: tổng 54,526, đúng bằng NC + VA + CO. Chưa xem: từng entity trên Schedule E, QBI, Schedule A, Form 1116, 6251, tờ khai NC và VA.

## G. Sau khi gõ 12 form bằng `enter_portal.py` (2026-12-31, buổi chiều)

12 form: TWOSTATE TEST BANK, FUND, BROKER và chín form NORTHPOINT TEST. Cột "Phải thấy" là số UltraTax hiện ở lần xem trước, cộng phần của
12 form này. Chỉ đọc, sau khi đóng và mở lại client; ba K-1 mới đọc lại đều khớp.

| Dòng | Phải thấy | UltraTax hiện | |
|---|---|---|---|
| Wages 1z | 396,654 | 396,654 | khớp: W-2 385,000; allocated tips 4,766; dependent care 6,888 |
| Tax-exempt interest 2a | 51,248 | 51,248 | khớp |
| Interest 2b | 35,161 | 35,161 | khớp |
| Qualified / ordinary dividends 3a, 3b | 42,676 / 45,226 | 42,676 / 45,226 | khớp |
| IRA 4a / 4b | 8,334 / 8,556 | 8,334 / 8,556 | khớp |
| Pensions 5a / 5b | 12,000 / 11,000 | 12,000 / 11,000 | khớp |
| Social security 6a / 6b | 556 / 473 | 556 / 473 | khớp |
| Khấu trừ W-2 (25a) | 44,234 | 44,234 | khớp |
| Khấu trừ 1099 (25b) | 72,539 | 72,539 | khớp |
| Khấu trừ khác (25c) | 5,145 | 5,145 | khớp: 90 + 230 + 660 và 4,165 của Form 8959 |
| Estimated tax (26) | 6,600 | 6,600 | khớp: box 13A của hai K-1 1041 |
| Unemployment | 8,572 | 8,572 | khớp |
| Schedule 1 dòng 8t / 8z | 5,612 / 29,541 | 5,612 / 29,541 | khớp |
| Early withdrawal penalty | 8,052 | 8,052 | khớp |
| Schedule F | 11,376 | 11,376 | khớp |
| 8949 ngắn hạn / dài hạn | 11,130 / 32,166 | 11,130 / 32,166 | khớp |
| Sch D, K-1 ngắn hạn / dài hạn | 23,616 / 28,927 | 23,616 / 28,927 | khớp |
| Form 4797, section 1231 | 30,878 | 30,878 | khớp |
| Capital gain distributions | 9,918 | 9,918 | khớp |
| Capital gain, tổng (7a) | 139,395 | 139,395 | khớp |
| Schedule E dòng 37, estate và trust | 25,306 | 25,306 | khớp |
| Social security khấu trừ dư | 17,821 | 17,821 | khớp |
| Schedule SE dòng 2 | 41,800 | 41,800 | khớp: 28,000 + 2 x 6,900, tức là đã trừ 2,000 section 179 |
| Form 6251, private activity bond | 26,843 | 26,843 | khớp |
| Thuế khấu trừ tiểu bang / địa phương | 128,656 / 39,217 | 128,656 / 39,217 | khớp; dòng state thứ hai của cùng payer và thuế bang của từng sale đều được cộng |
| Schedule E dòng 32 | 163,717 | 163,761 | **lệch 44** |
| Schedule 1 dòng 4 | 1,120 | -1,120 | **ngược dấu**, từ các K-1 gõ trước khi sửa script |
| Schedule A dòng 5a | 167,873 | 148,474 | **lệch 19,399, chưa rõ vì sao** |

Nguyên nhân có thể (chưa kiểm chứng):
- **44:** đúng bằng box 17L "prior years" của TRIAL CREDIT CORP. Có lẽ UltraTax đưa phần recapture section 179 này vào thu nhập trên Schedule E; bảng tính của tôi không có nó. Hai K-1 mới góp đúng 25,001, nên không làm lệch thêm.
- **5a:** cột phải thấy là tổng thuế bang và địa phương đã khấu trừ. Có thể UltraTax không tính một phần thuế địa phương, hoặc trừ phần hoàn thuế. Dòng 5e bị giới hạn ở 10,100 nên không đổi số thuế lần này.

Chưa xem: từng entity trên Schedule E, Form 1116 chi tiết, 8960, 8995-A chi tiết, 3800, tờ khai NC và VA. Foreign tax credit hiện 13,933 (có giới hạn trên Form 1116), QBI 20,934; chưa so.

## H. Diagnostics còn lại, tab Critical (2026-12-31, 15:45)

53 dòng; lần trước (10:27) 49. **Mới: 4. Đã hết: 0.** UltraTax chỉ đưa ra khoảng 250 ký tự đầu của dòng dài. "..." là chỗ bị cắt.

| | Nguyên văn |
|---|---|
| **mới** (thêm một dòng giống hệt) | Dividend income schedule, total capital gains are less than the sum of 1099-DIV Sec. 1250, Sec. 1202 & 28% Cap Gain |
| **mới** | Screen 1099R, NORTHPOINT TEST PENSION, Box 1 Gross distribution is less than Box 2a Taxable amount.  Review data entry. |
| **mới** | Federal withholding on Screen 1099R, NORTHPOINT TEST PENSION, is greater than the gross distribution.  Review data entry. |
| **mới** | Screen Broker, unit 9, dividend and distributions schedule, total capital gains are less than the sum of 1099-DIV Sec. 1250, Sec. 1202 & 28% Cap Gain |
| còn | For Form 1116, Foreign Tax Credit, enter the foreign country code and name (or indicate the income is from a mutual fund or other regulated investment company (RIC)) on the related Screen B&D, Screen Broker or Screen 1116 (unless the taxpayer qualifies for and... |
| còn | Dividend income schedule, total capital gains are less than the sum of 1099-DIV Sec. 1250, Sec. 1202 & 28% Cap Gain |
| còn | Taxable interest and ordinary dividends exceed $1,500; foreign account and foreign trust questions must be answered on Screen B&D. |
| còn | Form 2441, Child and Dependent Care Expenses information not complete, dependent care benefits from W-2 reported as wages on Form 1040, line 1. |
| còn | Screen 1099R, BOT TEST PAYER NAME, Box 1 Gross distribution is less than Box 2a Taxable amount.  Review data entry. |
| còn | Federal withholding on Screen 1099R, BOT TEST PAYER NAME, is greater than the gross distribution.  Review data entry. |
| còn | On Schedule E, Supplemental Income and Loss, specify if any payments were made in the current year for the Schedule E activities that would require Form(s) 1099 to be filed. |
| còn | Enter agricultural activity code  for Schedule F, Profit or Loss From Farming, unit 1 |
| còn | On Screen F, unit #1, specify if any payments were made in the current year for the Schedule F, Profit or Loss From Farming activity that would require Form(s) 1099 to be filed. |
| còn | Third Party Designee information is missing or invalid on Screen Contact or on Setup > Office Configuration > Preparers tab. Refer to the Third Party Designee section of IRS Form 1040, U.S. Individual Income Tax Return instructions for reporting requirements. |
| còn | Screen Broker, unit 7, dividend and distributions schedule, total capital gains are less than the sum of 1099-DIV Sec. 1250, Sec. 1202 & 28% Cap Gain |
| còn | For activity SAMPLE SCORP FIVE (K1, unit 5) - Schedule E, line 28(e) requires Form 7203, Shareholder's basis computation to be attached. Amounts have not been entered on Screens SBasis1 or SBasis2 for K1.   To automatically calculate basis worksheet and track ... |
| còn | For activity PRACTICE HOLDINGS SEVEN (K1, unit 8) - Schedule E, line 28(e) requires Form 7203, Shareholder's basis computation to be attached. Amounts have not been entered on Screens SBasis1 or SBasis2 for K1.   To automatically calculate basis worksheet and ... |
| còn | For activity TRIAL FARMS INC (K1, unit 10) - Schedule E, line 28(e) requires Form 7203, Shareholder's basis computation to be attached. Amounts have not been entered on Screens SBasis1 or SBasis2 for K1.   To automatically calculate basis worksheet and track c... |
| còn | IRS Security Summit  guidelines require annual verification by the taxpayer of bank information used on the tax return. On Screen Bank, select the applicable verification method used on field "Taxpayer verified all bank information by:" |
| còn | Postal code is required entry on Screen K1 unit 17 |
| còn | Postal code is required entry on Screen K1 unit 18 |
| còn | Enter a preparer's PTIN for paid preparer signature block on return; See File > Client Properties to select a preparer. |
| còn (31 dòng) | Rental, unit ... "Rental activity rises to level of Section 162 trade or business" question not answered. (dữ liệu có sẵn, bỏ tên bất động sản) |

Cả bốn dòng mới do số giả trong file portal. Cảnh báo nước của Form 1116 vẫn còn dù B&D và hai Broker mới đã có `FR`; có thể do các unit Broker giả cũ có thuế nước ngoài mà không có nước (suy đoán).
Tab Forms Approval có một dòng: "Proforma only release". Tab FYI có 155 dòng, lưu trong `sessions/`, ngoài git. Đáng chú ý: UltraTax coi toàn bộ capital gain distributions của các dòng có thuế nước ngoài là thu nhập nước ngoài khi cột đó để trống. Một tab nữa nằm khuất, chưa đọc.
