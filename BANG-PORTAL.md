# File của web portal: từng box đi đâu

Soạn 2026-12-31. **Cả 10 file đã được gõ vào UltraTax trên client thử**, từ bản sao có bổ sung và thay đổi (xem ngay dưới). Các file gốc, để nguyên, vẫn bị từ chối. Làm lại bằng `python portal.py boxes FILE`.

- **Có chỗ nhập:** quy tắc của script nhận box này khi các thông tin chung (T/S/J, mã passive...) đã có. Đây là kết quả tính
  từ code, chưa phải kết quả trên màn hình.
- **Đã gõ thử:** box này đã được gõ và đọc lại trên UltraTax.
- **Chỉ báo:** không gõ, script nhắc người, không chặn form.
- **Cần người:** thiếu thông tin mà file không có.
- **Bị từ chối:** cả form không được nhập, không chỉ riêng box đó.

Các bảng theo box bên dưới nói về **file gốc**, chưa có câu trả lời của người.

## Đã gõ trên UltraTax

| File | Một mạch / số lần chạy | Thời gian | Crash | Đọc lại sau khi đóng và mở client |
|---|---|---|---|---|
| 1099r_full | 1 / 1 | 6 phút 6 giây | 0 | khớp 36 ô; 13 số tiền so thẳng với file gốc cũng khớp |
| 1099ssa_full | 1 / 1 | 1 phút 29 giây | 0 | khớp 5 ô; 4 số tiền so thẳng với file gốc cũng khớp |
| w2_full | 0 / 1, dừng 3 lần rồi chạy tiếp | 10 phút 55 giây | 0 | khớp 35 ô và 5 dòng bảng |
| 1099int_full | 1 / 1 | 3 phút 46 giây | 0 | khớp 2 dòng |
| 1099div_full | 1 / 1 | 3 phút 53 giây | 0 | khớp 2 dòng |
| 1099g_full | 1 / 1 | 6 phút 2 giây | 0 | khớp 5 dòng trên ba màn hình |
| consolidated_1099_full | 0 / 1, dừng 1 lần rồi chạy tiếp | 21 phút 46 giây | 0 | khớp 4 ô, 4 dòng INT/DIV và 5 dòng sales |
| k1_1065_full | 0 / 1, dừng 1 lần rồi chạy tiếp | 21 phút 37 giây | 0 | khớp 33 ô và 1 dòng interest |
| k1_1120s_full | 1 / 1 | 16 phút 19 giây | 0 | khớp 26 ô và 1 dòng interest |
| k1_1041_full | 0 / 1, dừng 1 lần rồi chạy tiếp | 16 phút 10 giây | 0 | khớp 32 ô và 1 dòng interest |

Thời gian là tổng các lần chạy của form đó, không tính lúc chờ người. Mọi lần gõ đều trong ngày 2026-12-31.

### Đã bổ sung hoặc thay gì trong bản sao để tám file gõ được

Đây là **lựa chọn để thử**, không phải đáp án về thuế. Với hồ sơ thật, portal phải gửi hoặc người phải trả lời.

| File | Bổ sung hoặc thay |
|---|---|
| Cả tám | T/S/J là T; SSN và tên theo client thử |
| w2 | Bốn mã "TEST" của box 12 thành D, DD, E, G; số tiền giữ nguyên |
| 1099int | Hai dòng state cùng bang và State ID cộng thành một; toàn bộ lãi là thu nhập nước ngoài; box 13 từ 3,222.19 thành 1,322.19 |
| 1099div | Hai dòng state cộng thành một; toàn bộ cổ tức là thu nhập nước ngoài |
| 1099g | Box 3 thành 2025; farm TRIAL ACRES; box 4 và thuế bang khấu trừ từ box 1. State ID không gõ |
| consolidated | EIN giả khác; bỏ thuế bang và market discount; ngày mua Various, ngày bán 06/30/2026; dòng "other" là 8949 E, dài hạn; INT box 13 thành 1,322.19 |
| k1_1065 | Tên đầy đủ; passive 3, NIIT 2, partner 2; 11B là i; 17B là ordinary; 4c, 6c, 15A, 15B để người nhập tay |
| k1_1120s | Tên đầy đủ; EIN giả khác; passive 3, NIIT 2; 10B là i; 15B là ordinary; 13A, 13B để người nhập tay |
| k1_1041 | EIN giả khác; passive 3, NIIT 2; thuế nước ngoài: Canada, loại C, 12/31/26, thu nhập 2,000, thuế 340 |

### Vì sao có form phải dừng

- **w2:** một cú bấm vào nhầm ô khi màn hình tự cuộn; hai lần sau, ô đã có số UltraTax tự tính (box 5, 6, state wages). Không gõ nhầm số nào. Đã sửa script.
- **consolidated:** bàn phím chuyển sang cửa sổ khác khi có người dùng máy.
- **k1_1065:** UltraTax tự điền tên theo EIN. Mười file chung một EIN nên nó điền tên của W-2. Gõ đè thì hiện thông báo Overrule;
  người dùng đã duyệt bấm OK. Script vẫn dừng ở trường hợp này, vì với hồ sơ thật nó là dấu hiệu EIN hoặc tên bị đọc sai.
- **k1_1041:** bảng Interest Income hiện chậm hơn thời gian script chờ. Đã sửa để chờ tới 20 giây.

Gõ từ một bản sao ngoài git: chỉ đổi SSN (4 số cuối của client thử), tên người nhận và tsj = T. Khi gõ box 2a lớn hơn box 1,
UltraTax không hiện hộp thoại nào, nhưng cửa sổ Diagnostics (View > Diagnostics) có hai cảnh báo ở tab Critical, nguyên văn:

- "Screen 1099R, BOT TEST PAYER NAME, Box 1 Gross distribution is less than Box 2a Taxable amount. Review data entry."
- "Federal withholding on Screen 1099R, BOT TEST PAYER NAME, is greater than the gross distribution. Review data entry."

Cả hai đều đúng với số giả trong file, không phải lỗi nhập. Chưa sửa gì.

**1099ssa_full:** client thử đã có một SSA-1099 giả của T. Script không tự tạo unit thứ hai cho cùng một người, nên unit cũ được xóa
trước, theo yêu cầu của người dùng. UltraTax tự tính box 5 là -111 (box 3 trừ box 4); script gõ đè bằng 556 như trong file.
Diagnostics (Critical, FYI) không có dòng nào về form này.

Box 16 và 19 không gõ được vì ô màu xám, với cả bang CO.

### Đã kiểm tra thêm

- Chạy `plan` lại cho cả tám file: đều bị chặn vì form đã được nhập.
- Các box không gõ dù file có: quốc gia, FATCA, CUSIP, DIV 2e và 2f, State ID của 1099-G, thuế bang và market discount của consolidated,
  địa chỉ trong K-1 1041 (lúc đó bộ chuyển đổi chưa nhận), và 20A (1065), 17A (1120S) vì UltraTax tự tính.

### Diagnostics (tab Critical) sau khi gõ cả mười file

| Cảnh báo | Ý nghĩa |
|---|---|
| "Postal code is required entry on Screen K1 unit 17", "... unit 18", và "Entity name and postal code are required entries on Screen K1T unit 6" | **Là ô `State` ở đầu màn hình K1 và K1T, không phải zip** (xem dưới). Ba K-1 của portal để trống ô này |
| "Screen Broker, unit 7, dividend and distributions schedule, total capital gains are less than the sum of 1099-DIV Sec. 1250, Sec. 1202 & 28% Cap Gain" | Đúng với số giả: 2b + 2c + 2d lớn hơn 2a |
| "For Form 1116, Foreign Tax Credit, enter the foreign country code and name..." | Script chưa gõ quốc gia cho INT, DIV, consolidated |
| "Taxable interest and ordinary dividends exceed $1,500; foreign account and foreign trust questions must be answered on Screen B&D." | Người trả lời, không thuộc form nào |

### Địa chỉ entity và bang của K-1, từ sau lần gõ này

Bộ chuyển đổi gõ địa chỉ entity khi đủ cả bốn phần, nếu không thì chỉ báo. File 1041 dùng địa chỉ fiduciary trong `info`; file 1065 và
1120S không có địa chỉ. Bang của K-1 (`state`) thì bắt buộc: chưa có câu trả lời thì cả ba file bị chặn.

**Đã gõ thử với K-1 1041 (2026-12-31):** gõ Address và City; UltraTax tự điền CO và 80202, đúng như file. Không có hộp thoại, không ô nào
khác đổi, và còn nguyên sau khi đóng rồi mở lại client.

**Cảnh báo về "postal code" vẫn còn sau khi đã có địa chỉ và zip.** Trong client thử, ba K-1 bị cảnh báo là đúng ba K-1 để trống ô `State`
ở đầu màn hình. 18 K-1 giả kia đều có ô này và không bị, kể cả hai K-1 không có địa chỉ. Hướng dẫn của hãng cho màn hình 1099R
cũng gọi mã trong ô State là "state postal code". **Đã xác nhận:** gõ `CO` vào ô State của K-1 1041 thì cảnh báo của
unit đó hết ngay; hai K-1 còn lại chưa điền nên vẫn bị báo. `CO` chỉ là giá trị để thử. K-1 thuộc bang nào là việc của người làm thuế.

### Mã nước trên Broker (2026-12-31)

Gõ `FR` vào unit của file consolidated: UltraTax tự điền "France", Tab bỏ qua ô tên, ô RIC thành xám, không có hộp thoại. Còn nguyên sau khi
mở lại client. Một trong hai cảnh báo Form 1116 giống nhau đã hết; cái còn lại có lẽ là của B&D, vì ô nước ở đó vẫn trống.

## Tổng hợp

`plan` của 10 file gốc đều dừng khi đọc file, trước khi chạm UltraTax. SSN trong file cũng không khớp client thử, và chỗ này
script không cho bỏ qua. Số trong bảng tổng hợp chỉ đếm box; các dòng như tsj hay tên nằm ở cuối mỗi bảng.

| File | Có chỗ nhập | Chỉ báo | Cần người | Bị từ chối |
|---|---|---|---|---|
| w2_full | 16 | 0 | 0 | 4 |
| 1099int_full | 12 | 3 | 1 | 1 |
| 1099div_full | 16 | 4 | 1 | 0 |
| 1099g_full | 3 | 0 | 3 | 4 |
| 1099r_full | 22 | 0 | 0 | 0 |
| 1099ssa_full | 4 | 0 | 0 | 0 |
| consolidated_1099_full | 24 | 7 | 2 | 10 |
| k1_1065_full | 26 | 1 | 2 | 4 |
| k1_1120s_full | 20 | 1 | 2 | 2 |
| k1_1041_full | 21 | 0 | 1 | 0 |


### w2_full.json

| Box | Kết quả | Lý do hoặc ghi chú | Đã gõ thử |
|---|---|---|---|
| 1 | có chỗ nhập |  | có |
| 2 | có chỗ nhập |  | có |
| 3 | có chỗ nhập |  | có |
| 4 | có chỗ nhập |  | có |
| 5 | có chỗ nhập |  | có |
| 6 | có chỗ nhập |  | có |
| 7 | có chỗ nhập |  | có |
| 8 | có chỗ nhập |  | có |
| 10 | có chỗ nhập |  | có |
| 11 | có chỗ nhập |  | có |
| 12 TEST 24 | bị từ chối | không phải mã box 12 (một hoặc hai chữ cái) |  |
| 12 TEST 26 | bị từ chối | không phải mã box 12 (một hoặc hai chữ cái) |  |
| 12 TEST 28 | bị từ chối | không phải mã box 12 (một hoặc hai chữ cái) |  |
| 12 TEST 30 | bị từ chối | không phải mã box 12 (một hoặc hai chữ cái) |  |
| 13 statutory | có chỗ nhập |  | có |
| 13 retirement | có chỗ nhập |  | có |
| 13 third_party_sick | có chỗ nhập |  | có |
| 14 TEST 35 | có chỗ nhập |  | có |
| state 1 | có chỗ nhập |  | có |
| state 2 | có chỗ nhập |  | có |
| tsj | cần người | T hay S | |
| employer, control_number | có chỗ nhập |  | |
| địa chỉ employee | không gõ, chỉ báo | UltraTax đã có địa chỉ client | |

### 1099int_full.json

| Box | Kết quả | Lý do hoặc ghi chú | Đã gõ thử |
|---|---|---|---|
| 1 | có chỗ nhập |  | có |
| 2 | có chỗ nhập |  | có |
| 3 | có chỗ nhập |  | có |
| 4 | có chỗ nhập |  | có |
| 5 | có chỗ nhập |  | có |
| 6 | cần người | phần thu nhập nước ngoài là bao nhiêu |  |
| 8 | có chỗ nhập | người điền phần thuộc bang của client | có |
| 9 | có chỗ nhập | lớn hơn box tổng của nó: script hỏi lại | có |
| 10 | có chỗ nhập | cộng vào tiền lãi; người xem có phần miễn thuế không | có |
| 11 | có chỗ nhập | lớn hơn box tổng của nó: script hỏi lại; thành dòng thứ hai, mã 6; chưa xác nhận Schedule B trừ khoản này | có |
| 12 | có chỗ nhập | lớn hơn box tổng của nó: script hỏi lại; thành dòng thứ hai, mã 6; chưa xác nhận Schedule B trừ khoản này; người quyết định cách tính cho bang | có |
| 13 | bị từ chối | nhập được khi nhỏ hơn box 8; file này box 13 (3,222.19) lớn hơn box 8 (2,666.64) nên cả form bị từ chối |  |
| 7 | không gõ, chỉ báo | tên quốc gia không gõ: màn hình chỉ có một ô chung |  |
| 14 | không gõ, chỉ báo | số CUSIP không gõ |  |
| fatca | không gõ, chỉ báo | dấu FATCA không gõ |  |
| state 1 | có chỗ nhập |  | có |
| state 2 | có chỗ nhập |  | có |
| tsj | cần người | T, S hay J | |
| recipient_name | cần người | file không có tên người nhận để so với client | |
| state 1 và 2 cùng lúc | bị từ chối | một dòng của bảng chỉ có một bang | |

### 1099div_full.json

| Box | Kết quả | Lý do hoặc ghi chú | Đã gõ thử |
|---|---|---|---|
| 1a | có chỗ nhập |  | có |
| 1b | có chỗ nhập | lớn hơn box tổng của nó: script hỏi lại | có |
| 2a | có chỗ nhập |  | có |
| 2b | có chỗ nhập | lớn hơn box tổng của nó: script hỏi lại | có |
| 2c | có chỗ nhập | lớn hơn box tổng của nó: script hỏi lại | có |
| 2d | có chỗ nhập | lớn hơn box tổng của nó: script hỏi lại | có |
| 2e | không gõ, chỉ báo | cá nhân ở Mỹ không cần, theo hướng dẫn của UltraTax; không chặn form |  |
| 2f | không gõ, chỉ báo | cá nhân ở Mỹ không cần, theo hướng dẫn của UltraTax; không chặn form |  |
| 3 | có chỗ nhập | vào bảng ghi nhận, không tự lên tờ khai: người so với basis | có |
| 4 | có chỗ nhập |  | có |
| 5 | có chỗ nhập | lớn hơn box tổng của nó: script hỏi lại | có |
| 6 | có chỗ nhập |  | có |
| 7 | cần người | phần thu nhập nước ngoài là bao nhiêu |  |
| 9 | có chỗ nhập | vào bảng ghi nhận, không tự lên tờ khai: người so với basis | có |
| 10 | có chỗ nhập | vào bảng ghi nhận, không tự lên tờ khai: người so với basis | có |
| 12 | có chỗ nhập | người điền phần thuộc bang của client | có |
| 13 | có chỗ nhập | lớn hơn box tổng của nó: script hỏi lại | có |
| 8 | không gõ, chỉ báo | tên quốc gia không gõ: màn hình chỉ có một ô chung |  |
| 11 | không gõ, chỉ báo | dấu FATCA không gõ |  |
| state 1 | có chỗ nhập |  | có |
| state 2 | có chỗ nhập |  | có |
| tsj | cần người | T, S hay J | |
| recipient_name | cần người | file không có tên người nhận để so với client | |
| state 1 và 2 cùng lúc | bị từ chối | một dòng của bảng chỉ có một bang | |

### 1099g_full.json

| Box | Kết quả | Lý do hoặc ghi chú | Đã gõ thử |
|---|---|---|---|
| 1 | có chỗ nhập |  | có |
| 2 | bị từ chối | box 3 ghi 2026; màn hình Refunds chỉ nhận hoàn thuế của năm 2025 |  |
| 4 | cần người | form có bốn khoản chi: box 4 khấu trừ từ khoản nào. Script chưa nhận câu trả lời này |  |
| 5 | có chỗ nhập |  | có |
| 6 | có chỗ nhập | vào other income; nếu là của business hoặc farm thì phải sang schedule đó | có |
| 7 | cần người | thuộc farm nào |  |
| 9 | cần người | thuộc farm nào |  |
| 3 | bị từ chối | box 3 ghi 2026; màn hình Refunds chỉ nhận hoàn thuế của năm 2025 |  |
| 8 | bị từ chối | box 3 ghi 2026; màn hình Refunds chỉ nhận hoàn thuế của năm 2025 |  |
| state 1 | bị từ chối | hai bảng của 1099-G không có cột State ID, hướng dẫn của hãng cũng không nhắc; ngoài ra phải biết thuế bang khấu trừ từ khoản nào |  |
| tsj | cần người | T hay S | |
| recipient_name | cần người | file không có tên người nhận để so với client | |

### 1099r_full.json

| Box | Kết quả | Lý do hoặc ghi chú | Đã gõ thử |
|---|---|---|---|
| 1 | có chỗ nhập |  | có |
| 2a | có chỗ nhập | lớn hơn box tổng của nó: script hỏi lại | có |
| 3 | có chỗ nhập |  | có |
| 4 | có chỗ nhập |  | có |
| 5 | có chỗ nhập | UltraTax không điều chỉnh gì theo box 5 | có |
| 6 | có chỗ nhập |  | có |
| 8 | có chỗ nhập |  | có |
| 9b | có chỗ nhập |  | có |
| 10 | có chỗ nhập |  | có |
| 7 | có chỗ nhập |  | có |
| 8_percent | có chỗ nhập |  | có |
| 9a | có chỗ nhập |  | có |
| 11 | có chỗ nhập |  | có |
| 13 | có chỗ nhập |  | có |
| 2b_not_determined | có chỗ nhập |  | có |
| 2b_total_distribution | có chỗ nhập |  | có |
| ira_sep_simple | có chỗ nhập | IRA: người xem có basis (Form 8606) không | có |
| 12_fatca | có chỗ nhập |  | có |
| state 1 | có chỗ nhập | tiền thuế và State ID có chỗ; box 16 không gõ, chỉ báo; ô State ở đầu màn hình để trống: người chọn bang | có |
| state 2 | có chỗ nhập | tiền thuế và State ID có chỗ; box 16 không gõ, chỉ báo; ô State ở đầu màn hình để trống: người chọn bang | có |
| local 1 | có chỗ nhập | tiền thuế và tên địa phương có chỗ; box 19 không gõ, chỉ báo | có |
| local 2 | có chỗ nhập | tiền thuế và tên địa phương có chỗ; box 19 không gõ, chỉ báo | có |
| tsj | cần người | T hay S | |
| recipient_name | cần người | file không có tên người nhận để so với client | |
| payer (tên, địa chỉ), account_number | có chỗ nhập |  | |
| box 16, distribution của state | không gõ, chỉ báo | ô màu xám, chỉ đọc; hướng dẫn chỉ nhắc đến với một số bang như Maine | |
| box 19, distribution của local | không gõ, chỉ báo | ô màu xám, chỉ đọc; hướng dẫn chỉ nhắc đến với Maryland | |

### 1099ssa_full.json

| Box | Kết quả | Lý do hoặc ghi chú | Đã gõ thử |
|---|---|---|---|
| 3 | có chỗ nhập |  | có |
| 4 | có chỗ nhập |  | có |
| 5 | có chỗ nhập |  | có |
| 6 | có chỗ nhập |  | có |
| tsj | cần người | T hay S | |
| claim_number | không gõ, chỉ báo | script không có ô cho số này | |

### consolidated_1099_full.json

| Box | Kết quả | Lý do hoặc ghi chú | Đã gõ thử |
|---|---|---|---|
| 1099-DIV 1a | có chỗ nhập |  | có |
| 1099-DIV 1b | có chỗ nhập | lớn hơn box tổng của nó: script hỏi lại | có |
| 1099-DIV 2a | có chỗ nhập |  | có |
| 1099-DIV 2b | có chỗ nhập | lớn hơn box tổng của nó: script hỏi lại | có |
| 1099-DIV 2c | có chỗ nhập | lớn hơn box tổng của nó: script hỏi lại | có |
| 1099-DIV 2d | có chỗ nhập | lớn hơn box tổng của nó: script hỏi lại | có |
| 1099-DIV 2e | không gõ, chỉ báo | cá nhân ở Mỹ không cần, theo hướng dẫn của UltraTax; không chặn form |  |
| 1099-DIV 2f | không gõ, chỉ báo | cá nhân ở Mỹ không cần, theo hướng dẫn của UltraTax; không chặn form |  |
| 1099-DIV 3 | có chỗ nhập | vào bảng ghi nhận, không tự lên tờ khai: người so với basis | có |
| 1099-DIV 4 | có chỗ nhập |  | có |
| 1099-DIV 5 | có chỗ nhập | lớn hơn box tổng của nó: script hỏi lại | có |
| 1099-DIV 6 | có chỗ nhập |  | có |
| 1099-DIV 7 | cần người | phần thu nhập nước ngoài là bao nhiêu |  |
| 1099-DIV 9 | có chỗ nhập | vào bảng ghi nhận, không tự lên tờ khai: người so với basis | có |
| 1099-DIV 10 | có chỗ nhập | vào bảng ghi nhận, không tự lên tờ khai: người so với basis | có |
| 1099-DIV 12 | có chỗ nhập | người điền phần thuộc bang của client | có |
| 1099-DIV 13 | có chỗ nhập | lớn hơn box tổng của nó: script hỏi lại | có |
| 1099-DIV 8 | không gõ, chỉ báo | tên quốc gia không gõ: màn hình chỉ có một ô chung |  |
| 1099-DIV 11 | không gõ, chỉ báo | dấu FATCA không gõ |  |
| 1099-DIV state 1 | bị từ chối | có cột State, State W/H, State ID No. trên màn hình; script chưa nhận |  |
| 1099-DIV state 2 | bị từ chối | có cột State, State W/H, State ID No. trên màn hình; script chưa nhận |  |
| 1099-INT 1 | có chỗ nhập |  | có |
| 1099-INT 2 | có chỗ nhập |  | có |
| 1099-INT 3 | có chỗ nhập |  | có |
| 1099-INT 4 | có chỗ nhập |  | có |
| 1099-INT 5 | có chỗ nhập |  | có |
| 1099-INT 6 | cần người | phần thu nhập nước ngoài là bao nhiêu |  |
| 1099-INT 8 | có chỗ nhập | người điền phần thuộc bang của client | có |
| 1099-INT 9 | có chỗ nhập | lớn hơn box tổng của nó: script hỏi lại | có |
| 1099-INT 10 | có chỗ nhập | cộng vào tiền lãi; người xem có phần miễn thuế không | có |
| 1099-INT 11 | có chỗ nhập | lớn hơn box tổng của nó: script hỏi lại; thành dòng thứ hai, mã 6; chưa xác nhận Schedule B trừ khoản này | có |
| 1099-INT 12 | có chỗ nhập | lớn hơn box tổng của nó: script hỏi lại; thành dòng thứ hai, mã 6; chưa xác nhận Schedule B trừ khoản này; người quyết định cách tính cho bang | có |
| 1099-INT 13 | bị từ chối | box 13 lớn hơn box 8 nên cả form bị từ chối |  |
| 1099-INT 7 | không gõ, chỉ báo | tên quốc gia không gõ: màn hình chỉ có một ô chung |  |
| 1099-INT 14 | không gõ, chỉ báo | số CUSIP không gõ |  |
| 1099-INT fatca | không gõ, chỉ báo | dấu FATCA không gõ |  |
| 1099-INT state 1 | bị từ chối | có cột State, State W/H, State ID No. trên màn hình; script chưa nhận |  |
| 1099-INT state 2 | bị từ chối | có cột State, State W/H, State ID No. trên màn hình; script chưa nhận |  |
| sale 1 | bị từ chối | market discount: Adj to G/L với Adj Code D (theo hãng; dấu và phần tiền lãi chưa rõ); thuế bang: có cột State W/H và State, không có State ID; script chưa nhận cả hai; thiếu ngày mua, ngày bán hoặc xác nhận đây là tổng nhóm |  |
| sale 2 | bị từ chối | market discount: Adj to G/L với Adj Code D (theo hãng; dấu và phần tiền lãi chưa rõ); thuế bang: có cột State W/H và State, không có State ID; script chưa nhận cả hai; thiếu ngày mua, ngày bán hoặc xác nhận đây là tổng nhóm |  |
| sale 3 | bị từ chối | market discount: Adj to G/L với Adj Code D (theo hãng; dấu và phần tiền lãi chưa rõ); thuế bang: có cột State W/H và State, không có State ID; script chưa nhận cả hai; thiếu ngày mua, ngày bán hoặc xác nhận đây là tổng nhóm |  |
| sale 4 | bị từ chối | market discount: Adj to G/L với Adj Code D (theo hãng; dấu và phần tiền lãi chưa rõ); thuế bang: có cột State W/H và State, không có State ID; script chưa nhận cả hai; thiếu ngày mua, ngày bán hoặc xác nhận đây là tổng nhóm |  |
| sale 5 | bị từ chối | market discount: Adj to G/L với Adj Code D (theo hãng; dấu và phần tiền lãi chưa rõ); thuế bang: có cột State W/H và State, không có State ID; script chưa nhận cả hai; thiếu ngày mua, ngày bán hoặc xác nhận đây là tổng nhóm; thiếu mã 8949; thiếu kỳ hạn |  |
| tsj | cần người | T, S hay J | |
| recipient_name | cần người | file không có tên người nhận để so với client | |

### k1_1065_full.json

| Box | Kết quả | Lý do hoặc ghi chú | Đã gõ thử |
|---|---|---|---|
| 1 | có chỗ nhập |  | có |
| 2 | có chỗ nhập |  | có |
| 3 | có chỗ nhập |  | có |
| 4a | có chỗ nhập |  | có |
| 4b | có chỗ nhập |  | có |
| 4c | không gõ, chỉ báo | tổng của 4a và 4b; K1-2 chỉ có hai ô 4a, 4b |  |
| 5 | có chỗ nhập |  | có |
| 6a | có chỗ nhập |  | có |
| 6b | có chỗ nhập |  | có |
| 6c | không gõ, chỉ báo | K1-2 không có ô; IRS: không báo cáo trên Form 1040 |  |
| 7 | có chỗ nhập |  | có |
| 8 | có chỗ nhập |  | có |
| 9a | có chỗ nhập |  | có |
| 9b | có chỗ nhập |  | có |
| 9c | có chỗ nhập |  | có |
| 10 | có chỗ nhập |  | có |
| 12 | có chỗ nhập |  | có |
| 11A | có chỗ nhập |  | có |
| 11B | cần người | ba ô: i, ii là **lỗ**, iii có lẽ là lãi. Số dương ở i, ii bị từ chối; lần gõ 2026-12-31 đã ngược dấu. Người dùng trả lời: coi số dương là lãi, tức là ô iii; chưa gõ thử |  |
| 13A | có chỗ nhập |  | có |
| 13B | có chỗ nhập |  | có |
| 14A | có chỗ nhập |  | có |
| 14B | có chỗ nhập |  | có |
| 15A | bị từ chối | UltraTax không có chỗ: credit điện hạt nhân (Form 7213) theo IRS bản 2025; danh sách credit của K-1 và bảy màn hình Cr-Bus đều không có. Người xử lý |  |
| 15B | bị từ chối | UltraTax không có chỗ: credit điện hạt nhân (Form 7213) theo IRS bản 2025; danh sách credit của K-1 và bảy màn hình Cr-Bus đều không có. Người xử lý |  |
| 17A | có chỗ nhập |  | có |
| 17B | cần người | UltraTax tách sáu ô: section 1231, section 1250, ordinary, short-term, long-term, 28% |  |
| 18A | có chỗ nhập | người xem phần private activity bond và phần của bang | có |
| 18B | có chỗ nhập |  | có |
| 19A | có chỗ nhập |  | có |
| 19B | có chỗ nhập |  | có |
| 20A | không gõ, chỉ báo | UltraTax tự tính; người so lại |  |
| 20B | có chỗ nhập |  | có |
| tsj | cần người | T, S hay J | |
| payer_name | bị từ chối | tên bị cắt, còn dấu "(" mà script không gõ | |
| địa chỉ entity | không gõ, chỉ báo | file không có | |
| state (bang của K-1) | cần người | file không có; UltraTax báo Critical khi thiếu | |
| passive_code, niit_code, partner_type | cần người | file không có | |

### k1_1120s_full.json

| Box | Kết quả | Lý do hoặc ghi chú | Đã gõ thử |
|---|---|---|---|
| 1 | có chỗ nhập |  | có |
| 2 | có chỗ nhập |  | có |
| 3 | có chỗ nhập |  | có |
| 4 | có chỗ nhập |  | có |
| 5a | có chỗ nhập |  | có |
| 5b | có chỗ nhập |  | có |
| 6 | có chỗ nhập |  | có |
| 7 | có chỗ nhập |  | có |
| 8a | có chỗ nhập |  | có |
| 8b | có chỗ nhập |  | có |
| 8c | có chỗ nhập |  | có |
| 9 | có chỗ nhập |  | có |
| 11 | có chỗ nhập |  | có |
| 10A | có chỗ nhập |  | có |
| 10B | cần người | ba ô: i, ii là **lỗ**, iii có lẽ là lãi. Số dương ở i, ii bị từ chối; lần gõ 2026-12-31 đã ngược dấu. Người dùng trả lời: coi số dương là lãi, tức là ô iii; chưa gõ thử |  |
| 12A | có chỗ nhập |  | có |
| 12B | có chỗ nhập |  | có |
| 13A | bị từ chối | UltraTax không có chỗ: credit điện hạt nhân (Form 7213) theo IRS bản 2025; danh sách credit của K-1 và bảy màn hình Cr-Bus đều không có. Người xử lý. Hướng dẫn của hãng còn ghi A, B là nhà ở thu nhập thấp, có lẽ theo mẫu cũ |  |
| 13B | bị từ chối | UltraTax không có chỗ: credit điện hạt nhân (Form 7213) theo IRS bản 2025; danh sách credit của K-1 và bảy màn hình Cr-Bus đều không có. Người xử lý. Hướng dẫn của hãng còn ghi A, B là nhà ở thu nhập thấp, có lẽ theo mẫu cũ |  |
| 15A | có chỗ nhập |  | có |
| 15B | cần người | UltraTax tách sáu ô: section 1231, section 1250, ordinary, short-term, long-term, 28% |  |
| 16A | có chỗ nhập | người xem phần private activity bond và phần của bang | có |
| 16B | có chỗ nhập |  | có |
| 17A | không gõ, chỉ báo | UltraTax tự tính; người so lại |  |
| 17B | có chỗ nhập |  | có |
| tsj | cần người | T, S hay J | |
| payer_name | bị từ chối | tên bị cắt, còn dấu "(" mà script không gõ | |
| địa chỉ entity | không gõ, chỉ báo | file không có | |
| state (bang của K-1) | cần người | file không có; UltraTax báo Critical khi thiếu | |
| passive_code, niit_code | cần người | K-1 không ghi | |

### k1_1041_full.json

| Box | Kết quả | Lý do hoặc ghi chú | Đã gõ thử |
|---|---|---|---|
| 1 | có chỗ nhập |  | có |
| 2a | có chỗ nhập |  | có |
| 2b | có chỗ nhập |  | có |
| 3 | có chỗ nhập |  | có |
| 4a | có chỗ nhập |  | có |
| 4b | có chỗ nhập |  | có |
| 4c | có chỗ nhập |  | có |
| 5 | có chỗ nhập |  | có |
| 6 | có chỗ nhập |  | có |
| 7 | có chỗ nhập |  | có |
| 8 | có chỗ nhập |  | có |
| 10 | có chỗ nhập |  | có |
| 9A | có chỗ nhập |  | có |
| 9B | có chỗ nhập |  | có |
| 11A | có chỗ nhập |  | có |
| 11B | có chỗ nhập |  | có |
| 12A | có chỗ nhập |  | có |
| 12B | có chỗ nhập |  | có |
| 13A | có chỗ nhập |  | có |
| 13B | có chỗ nhập |  | có |
| 14A | có chỗ nhập | người xem phần private activity bond và phần của bang | có |
| 14B | cần người | nước, loại thu nhập, ngày, tổng thu nhập nước ngoài |  |
| tsj | cần người | T, S hay J | |
| passive_code, niit_code | cần người | K-1 không ghi | |
| final_k1 | có chỗ nhập |  | |
| info, địa chỉ fiduciary | có chỗ nhập | dùng làm địa chỉ của entity | có |
| state (bang của K-1) | cần người | không lấy theo địa chỉ; UltraTax báo Critical khi thiếu | có |
| info, tên fiduciary và địa chỉ beneficiary | không gõ, chỉ báo | client đã có địa chỉ của beneficiary | |
