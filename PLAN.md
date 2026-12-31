# Kế hoạch: nhập đủ 9 loại form vào UltraTax 2026

Soạn 2026-12-30. Chỉ dùng client thử và số liệu giả. Mỗi lần gõ vào UltraTax cần người duyệt riêng và có bản sao lưu.

## Hiện trạng

| # | Form | Màn hình | Đã có | Còn thiếu |
|---|---|---|---|---|
| 1 | W-2 | Income > W2 | Nhập 3 W-2 giả, 1 lần chạy một mạch; chống trùng; code điền unit năm trước | Gõ thật vào unit năm trước; S (vợ/chồng); tip và overtime (OtherAdj) |
| 2 | 1099-INT | B&D > statement Interest | Nhập thật 1 form vào dòng có sẵn (box 1, 2, 4, 5) | Thêm dòng mới; box 3, 6, 8, 9, 11-13, tiểu bang |
| 3 | 1099-DIV | B&D > statement Dividend | Bản đồ 25 cột | Code; box 2e, 2f, 3, 7, 9, 10 chưa rõ nhập ở đâu |
| 4 | SSA-1099 | Retirement > SSA-1099 | Bản đồ các ô Tab đi tới | Code; ô T/S; chưa thấy khi có dữ liệu |
| 5 | 1099-G | chưa biết (đoán: Refunds cho box 2, Income cho box 1) | Chưa có gì | Tìm màn hình, lập bản đồ, code |
| 6 | 1099 consolidated | Income > Broker | Bản đồ màn hình và bảng giao dịch | Code; mã 8949 Box và Type; ô T/S/J; statement Interest, Dividend |
| 7 | K-1 1065 | K1 1065, 1120S > K1, K1-2, K1-3 ... | Bản đồ 96 ô, khớp giữa hai unit | K1-4 đến K1-7, K1QBI, basis; các ô có sẵn bị Tab bỏ qua |
| 8 | K-1 1120S | như trên | như trên | như trên; ô nào khác giữa 1065 và 1120S |
| 9 | K-1 1041 | K1 1041 | Chưa có gì | Bấm vào thư mục trống có thể tạo unit |

## Các bước giống nhau cho mỗi form

| Bước | Việc | Chạm vào UltraTax |
|---|---|---|
| A. Đọc | Mọi ô và statement của form có id, loại, chỗ nhập từng box | Chỉ xem |
| B. Viết | Form giả, code, kiểm tra EIN và chống trùng, test trên màn hình giả lập | Không |
| C. `plan` | Đọc những gì đã có, in ra sẽ gõ gì | Chỉ xem |
| D. `type` | Nhập form giả, đọc lại từng ô | Gõ, cần duyệt và sao lưu |
| E. Biến thể | Các trường hợp thử bên dưới | Gõ, cần duyệt |

Một form **đạt** khi đủ cả sáu điều:

1. Ba form giả khác nhau vào trọn, mỗi form một lần chạy, không phải `resume`.
2. Đọc lại khớp từng ô, và còn nguyên sau khi rời màn hình rồi mở lại.
3. Nhập lại form đó bị chặn, bởi nhật ký và bởi dữ liệu trong UltraTax.
4. Dòng hay unit năm trước được điền vào, không tạo thêm.
5. Box chưa biết chỗ nhập thì cả form bị từ chối, không bỏ sót âm thầm.
6. Người xem Form View xác nhận số lên đúng dòng của tờ khai.

## Thứ tự và các trường hợp thử

**Đợt 0. Dọn client thử.** Xóa unit W-2 số 3 (dở dang, 55,000), sao lưu làm mốc.

**Đợt 1. Hoàn tất W-2.** Điền unit năm trước (form giả đã soạn, `plan` đã qua); W-2 của S; tip và overtime trên OtherAdj; client chưa có W-2 nào.

**Đợt 2. 1099-INT và 1099-DIV.** Cùng loại bảng nên dùng chung code.
- INT: payer mới (thêm dòng); lãi trái phiếu chính phủ (box 3); lãi miễn thuế kèm AMT (box 8, 9); số lẻ.
- DIV: ordinary và qualified; capital gain (2a, 2b); thuế nước ngoài (box 7); miễn thuế (box 12, 13).
- Hai bảng này không có cột EIN: chống trùng dựa vào tên, TSJ và số tiền.

**Đợt 3. SSA-1099.** Không có EIN của payer. Thử T, S, có Medicare premium, có thuế khấu trừ (box 6), có box 4.

**Đợt 4. 1099-G.** Tìm màn hình trước. Thử trợ cấp thất nghiệp (box 1, 4), hoàn thuế tiểu bang (box 2, 3), cả hai trên một form.

**Đợt 5. 1099 consolidated.** Cần xong đợt 2.
- Chỉ INT và DIV; thêm giao dịch covered; noncovered; wash sale; hai tài khoản cùng broker.
- So tổng lãi/lỗ của UltraTax với tổng trên form.
- Cùng payer đã nhập ở B&D thì phải dừng.

**Đợt 6. K-1 1065 và 1120S.** Nhiều ô và nhiều quyết định thuế nhất.
- Đọc K1-4 đến K1-7, K1QBI và các màn hình basis.
- 1065: kinh doanh, guaranteed payment, self-employment, box 20 mã Z. 1120S: kinh doanh, box 16 mã D, box 17 mã V.
- Unit có sẵn thì điền vào; cùng EIN nhiều hoạt động thì hỏi người.
- Code không tự chọn passive, at-risk, basis hay loại hoạt động: phải có sẵn trong form đầu vào.

**Đợt 7. K-1 1041.** Người tạo unit đầu tiên, rồi mới lập bản đồ. Thử thu nhập thường, cổ tức, năm cuối (box 11).

**Đợt 8. Chạy chung.** Một client thử mới, nhập cả 9 loại liên tiếp, so với một bảng kết quả làm tay.

## Quyết định cần người trả lời

| Trước đợt | Câu hỏi |
|---|---|
| 5 | 1099-B nhập từng giao dịch hay tổng theo nhóm? Mã nào cho 8949 Box và Type? |
| 6 | Ai cung cấp passive, at-risk, basis và loại hoạt động của từng K-1? |
| 7 | Có được tạo một unit K1 1041 trong client thử không? |

## Chưa nằm trong kế hoạch

Đọc số từ PDF; form corrected; 1098, 1099-NEC, 1099-MISC; dùng trên client thật.

## Kết quả nhập thử, 2026-12-30

| Form | Số form giả đã nhập và đọc lại khớp | Chạy một mạch |
|---|---|---|
| W-2 | 7 unit mới, 1 unit năm trước | 2 |
| Tip và overtime (OtherAdj) | 1 | 0 (dừng một lần ở thông báo Overrule) |
| 1099-INT | 5 (hai form cuối có box 3, 6, 8 đến 13) | có |
| 1099-DIV | 3 (một form có box 3, 7, 9, 10, 12, 13) | có |
| 1099-G | 7 (box 1 hai form, box 2 ba form, box 5 đến 9 và box 12 mẫu mới) | 5; hai form có box 8 và box 7, 9 phải dừng |
| SSA-1099 | 3 (T, S, và file của portal; hai form đầu đã xóa) | 2 |
| 1099-R | 3 (đều của T, form thứ ba là file của portal; đọc lại khớp cả sau khi đóng và mở lại client) | 3 |
| 1099 consolidated | 6 (3, 1, 2, 0, 0 và 3 giao dịch; form thứ sáu có thêm hai tổng theo nhóm, ngày "various" và tài sản số; form thứ tư có thuế nước ngoài và lãi miễn thuế, form thứ năm có DIV box 3, 9, 10) | 2 |
| K-1 1065 | 7 (form thứ sáu có thuế nước ngoài và basis, form cuối có at-risk) | 4 |
| K-1 1120S | 6 (form cuối có box 16E) | 4 |
| K-1 1041 | 5 (form cuối có thuế nước ngoài) | 3 |

Ngoài các form trên, cả mười file của portal đã được gõ ngày 2026-12-31: xem [BANG-PORTAL.md](BANG-PORTAL.md).

Chưa form nào được người đối chiếu trên Form View. Người nhận là S mới thử với SSA-1099, trên client Single.
