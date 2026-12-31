# Dữ liệu web portal cần gửi để nhập vào UltraTax 2026

Dành cho nhóm phát triển web portal. Tài liệu này nói mỗi form cần trường nào, định dạng ra sao, và khi nào portal phải hỏi
người dùng.

Áp dụng cho 10 form: W-2, 1099-INT, 1099-DIV, 1099-G, 1099-R, SSA-1099, consolidated 1099, K-1 1065, K-1 1120S, K-1 1041.

## 1. Portal gửi gì

Mỗi chứng từ gồm tối đa hai file JSON:

| File | Chứa gì | Ai cung cấp |
|---|---|---|
| `ten.json` | Những gì in trên chứng từ | Portal đọc từ chứng từ |
| `ten.answers.json` | Những gì chứng từ không ghi | Người làm thuế trả lời trên portal |

Nếu không có câu hỏi nào thì không cần file thứ hai. Mẫu của cả 10 form nằm trong [portal_examples/](portal_examples/); số
liệu trong đó là giả, và test của dự án kiểm tra rằng script nhận được chúng.

Kiểm tra một file trước khi gửi (lệnh này không chạm UltraTax):

```
python portal.py convert ten.json --answers ten.answers.json
```

- `ready for plan`: đủ dữ liệu theo các mục mà lệnh này kiểm tra. Script nhập vẫn kiểm tra thêm khi chạy.
- `a person has to say`: còn thiếu, portal cần hỏi người dùng.
- `no place`: script chưa nhập được phần này.
- `not typed`: script bỏ qua, không ảnh hưởng số thuế trên màn hình nhập.

## 2. Quy tắc chung

- **Tên trường phải đúng như tài liệu.** Gặp trường lạ, script từ chối cả form thay vì bỏ qua.
- **Box trống** thì không gửi, hoặc gửi `null`. Riêng 1099-R box 2a: chỉ gửi `0` khi chứng từ thật sự ghi 0.
- **Số tiền** là số, ví dụ `1555.54`. UltraTax giữ số nguyên, nên script làm tròn: từ 50 cent thì lên.
- **Chữ** chỉ gồm chữ cái không dấu, số, khoảng trắng và `. , ' & / # -`. Tên có dấu ngoặc đơn bị từ chối.
- **Không cắt ngắn tên.** Tên như `NAME OF PARTNERSHIP (PART I` là nhãn của ô, không phải tên thật.
- **SSN** gửi đủ 9 số. Bộ chuyển đổi chỉ giữ 4 số cuối để so với client; không khớp thì dừng, không cho bỏ qua.
- **EIN** đủ 9 số.
- **Form corrected** (`"corrected": true`) luôn bị từ chối: người phải tự sửa form cũ.

### Trường có ở hầu hết các form

| Trường | Bắt buộc | Ghi chú |
|---|---|---|
| `form` | Có | Ghi đúng tên ở mục 4 |
| `tax_year` | Có | Số, ví dụ `2026` |
| `tsj` | Có | `T`, `S` hoặc `J`. Để `null` nếu chưa biết, rồi hỏi người dùng. S và J chỉ được nhận khi client khai MFJ |
| `payer_name`, `payer_tin` | Có | W-2 dùng `employer`; SSA-1099 không có |
| `recipient_name`, `recipient_ssn` | Có | W-2 dùng `employee`. Tên cần có cả họ và tên |
| `account_number` | Nên có | Giúp phân biệt hai form của cùng một payer |
| `corrected` | Nên có | `true` hoặc `false` |
| `boxes` | Có | Từ khóa là số box, ví dụ `"1a"` |

## 3. Câu hỏi portal cần hiện cho người dùng

Chỉ hiện khi điều kiện đúng. Câu trả lời ghi vào file answers.

| Khi nào | Hỏi gì | Ghi vào |
|---|---|---|
| Mọi form chưa có `tsj` | Của taxpayer, spouse hay cả hai? | `"recipient": "T"` |
| Chứng từ không đọc được tên | Tên người nhận | `"person_name": "..."` |
| 1099-INT có box 6, 1099-DIV có box 7 | Nước nào (mã và tên), hay là từ quỹ (RIC)? UltraTax báo thiếu nếu không có. Màn hình B&D chỉ có một nước cho mọi payer; Broker một nước cho mỗi tài khoản. Màn hình đang ghi nước khác thì script dừng | `"country_code": "FR"` (hai chữ cái) |
| 1099-INT có box 6 | Bao nhiêu tiền lãi là từ nước ngoài? | `"foreign_income": "all"` hoặc `{"interest": 150}` |
| 1099-DIV có box 7 | Bao nhiêu cổ tức là từ nước ngoài? | `"foreign_income": "all"` hoặc `{"ordinary": 120, "qualified": 120, "capital_gain": 0}` |
| Consolidated có thuế nước ngoài | Như trên, tách INT và DIV | `"foreign_income": {"int": "all", "div": {"ordinary": 120}}` |
| 1099-G có box 4 hoặc thuế bang, và có nhiều khoản chi | Tiền được khấu trừ từ khoản nào? | `"withheld_from": "1"` (số box của khoản đó: 1, 5 hoặc 6) |
| 1099-G có box 7 hoặc 9 | Thuộc farm nào? | `"farm": "tên farm đúng như trong UltraTax"` |
| W-2 box 12 có mã TP | Bao nhiêu tip đủ điều kiện, nghề nào? | `"qualified_tips": [{"ttoc": "102", "amount": 2600}]` |
| Mọi K-1 | K-1 này thuộc bang nào? | `"state": "NC"` |
| Mọi K-1 | Hoạt động có passive không? | `"passive_code"`, xem dưới |
| Mọi K-1 | Có tính net investment income tax không? | `"niit_code": "1"` (có) hoặc `"2"` (không) |
| K-1 1065 | General hay limited partner? | `"partner_type": "1"` (general) hoặc `"2"` (limited) |
| K-1 có mã mà UltraTax tách nhỏ | Số này là loại nào? | `"box_kinds": {"17b": "17b ordinary"}`, xem mục 4 |
| K-1 có thuế nước ngoài | Chi tiết từ K-3 hoặc bảng kê | `"foreign": {...}`, xem mục 4 |

`passive_code`: `1` passive khác, `2` cho thuê có active participation, `3` không passive, `4` real estate professional.

**Portal không nên tự chọn sẵn đáp án.** Đây là quyết định về thuế. T/S/J, passive và NIIT chọn sai thì form vẫn nhập được,
nên không có gì báo lỗi về sau.

### Người làm thuế phải xem, nhưng chưa có chỗ gửi câu trả lời

| Form | Cần xem |
|---|---|
| 1099-R đánh dấu "taxable amount not determined", hoặc box 2a trống | Số chịu thuế là bao nhiêu |
| 1099-R của IRA | Có basis (Form 8606) không |
| 1099-R có bang | Khoản này thuộc tờ khai bang nào |
| 1099-DIV box 3, 9, 10 | So với basis; phần vượt là capital gain |

## 4. Từng form

"Bị từ chối" nghĩa là cả form không được nhập.

### W-2 — `"form": "W-2"` — [mẫu](portal_examples/w2.json)

| Trường | Bắt buộc | Định dạng |
|---|---|---|
| `employer` | Có | `ein`, `name`, `address`, `city`, `state`, `zip`; thiếu một phần là bị từ chối |
| `employee` | Có | `ssn`, `first`, `last` |
| Box 1–8, 10, 11 | Khi có | Số tiền |
| Box 12 | Khi có | `[{"code": "D", "amount": 2000}]`. Mã thật, một hoặc hai chữ cái; không trùng mã |
| Box 13 | Khi có | `{"statutory": false, "retirement": true, "third_party_sick": false}` |
| Box 14 | Khi có | `[{"desc": "UNION DUES", "amount": 300}]` |
| `states` | Khi có | Tối đa 4 dòng: `state`, `state_id` (tối đa 16 ký tự), `wages`, `withholding`, `local_wages`, `local_withholding`, `locality` |
| `control_number` | Không | |

### 1099-INT — `"form": "1099-INT"` — [mẫu](portal_examples/1099int.json)

- **Nhập được:** box 1–6, 8–13 và nhiều dòng bang (`state`, `state_id`, `withholding`); mỗi bang thêm thành một dòng riêng cùng payer.
- **Chỉ báo, không gõ:** box 7 (tên nước), box 14 (CUSIP), `fatca`.
- **Điều kiện:** box 13 không được lớn hơn box 8.

### 1099-DIV — `"form": "1099-DIV"` — [mẫu](portal_examples/1099div.json)

- **Nhập được:** box 1a, 1b, 2a–2d, 3–7, 9, 10, 12, 13 và nhiều dòng bang, như 1099-INT.
- **Chỉ báo, không gõ:** 2e, 2f, box 8 (tên nước), box 11 (FATCA).

### 1099-G — `"form": "1099-G"` — [mẫu](portal_examples/1099g.json)

- **Nhập được:** box 1, 2, 4, 5, 6, 7, 9 và thuế bang. Người nhận là T hoặc S, không nhận J.
- **Box 3:** năm thuế của khoản hoàn, dạng `"2025"`. Bắt buộc khi có box 2, và phải là năm ngay trước `tax_year`.
- **Box 8:** `true` hoặc `false`; chỉ dùng cùng box 2.
- **Box 2** cần có `state`.
- **`state_id`** chỉ được báo, không gõ: màn hình không có cột này.
- **Bị từ chối:** box 10 của mẫu tháng 12/2026 (family leave).

### 1099-R — `"form": "1099-R"` — [mẫu](portal_examples/1099r.json)

Đã gõ thử hai form giả trên UltraTax. **Chưa gõ thử:** mã kèm `D`/`L`, box 2a bằng 0, người nhận là S. Người nhận là T hoặc S.

| Trường | Định dạng |
|---|---|
| Box 1, 2a, 3, 4, 5, 6, 8, 9b, 10 | Số tiền |
| Box 7 | Bắt buộc. Một mã, hoặc một mã kèm `D` hoặc `L`, ví dụ `"7"`, `"1D"`. Cặp khác bị từ chối |
| `8_percent`, `9a` | Phần trăm, `"25"` |
| Box 11 / 13 | Năm `"2026"` / ngày `"12/31/2026"` |
| `2b_not_determined`, `2b_total_distribution`, `ira_sep_simple`, `12_fatca` | `true` hoặc `false` |
| `states` | Tối đa 2 dòng: `state`, `state_id`, `withholding`, `distribution` |
| `locals` | Tối đa 2 dòng: `locality`, `withholding`, `distribution` |
| `payer_address`, `payer_city`, `payer_state`, `payer_zip` | Nên có; có city thì phải có state và zip |

`distribution` của bang và địa phương (box 16, 19) chỉ được báo, không gõ, vì UltraTax để hai ô này chỉ đọc.

### SSA-1099 — `"form": "SSA-1099"` — [mẫu](portal_examples/1099ssa.json)

- **Nhập được:** box 3, 4, 5, 6. Người nhận là T hoặc S.
- **Chỉ báo:** `claim_number`.
- Portal nên cảnh báo khi box 5 khác box 3 trừ box 4.

### Consolidated 1099 — `"form": "1099 Consolidated"` — [mẫu](portal_examples/consolidated_1099.json)

`sections` chứa `1099-INT` và `1099-DIV`, mỗi phần có `boxes` như form riêng. Mỗi dòng trong `sales` là một giao dịch:

| Trường | Bắt buộc | Định dạng |
|---|---|---|
| `description` | Có | |
| `date_acquired` | Có | `MM/DD/YYYY` hoặc `"VARIOUS"` |
| `date_sold` | Có | `MM/DD/YYYY`, trong năm thuế |
| `proceeds`, `cost` | Có | Số tiền |
| `box_8949` | Có | `A`, `B`, `D` hoặc `E` |
| `term` | Có | `"1"` ngắn hạn, `"2"` dài hạn; phải khớp với ngày |
| `wash_sale`, `fed_wh` | Khi có | Số tiền |

**Câu trả lời cho sales** (trong file answers): `"sales": {"1": {"date_acquired": "02/02/2026", "date_sold": "06/01/2026"}}` theo số thứ tự dòng, có thể thêm `box_8949` và `term`; chỉ bổ sung chỗ trống, không đổi số trong file. Có `state_wh` thì cần `"sales_state": "CO"`.

**Không gõ được:** `market_discount`. Ghi `"person_handles": ["market_discount"]` để nhập phần còn lại và để người xử lý box này; không ghi thì cả form bị từ chối. Dòng sale không có mã 8949, kể cả trong câu trả lời, cũng bị từ chối.
**Chưa chốt:** portal gửi tổng theo nhóm hay từng giao dịch. Hiện hãy gửi từng giao dịch.

### K-1 1065 — `"form": "K-1 1065"` — [mẫu](portal_examples/k1_1065.json)

`boxes` chứa các box chỉ có một số; `codes` chứa các box có mã, dạng `"13": "A 300.00; B 90.00"`. Mã đi kèm bảng kê
(`STMT`) phải được thay bằng số thật.

- **Bang của K-1 (bắt buộc, cả ba loại K-1):** `state` trong file answers, hai chữ cái như `NC`. Đó là bang mà K-1 thuộc về, có thể khác
  bang trong địa chỉ, nên phải hỏi người làm thuế; bộ chuyển đổi không lấy bang của địa chỉ thay vào. UltraTax báo Critical
  ("Postal code is required entry") khi thiếu.
- **Địa chỉ của entity (nên có, không chặn form):** `payer_address`, `payer_city`, `payer_state`, `payer_zip`. Phải đủ cả bốn thì mới được
  gõ; thiếu phần nào thì cả địa chỉ không được gõ và script báo lại.
- **Cần chọn loại (`box_kinds`):**
  - `11b`: `i`, `ii`, `iii`. Gửi **số có dấu** và **lãi hay lỗ**, lấy từ bảng kê kèm K-1:
    - lãi, số dương: `iii` (suy ra từ cột của Form 4684 dòng 34, chưa gõ thử);
    - lỗ, số âm: `i` nếu tài sản dùng cho trade, business, rental hoặc royalty; `ii` nếu là tài sản tạo thu nhập khác.
    Script từ chối số dương ở `i` và `ii`, vì UltraTax coi hai ô đó là lỗ.
  - `17b`: `section 1231`, `section 1250`, `ordinary`, `short-term`, `long-term`, `28%`
- **20A** không gõ: UltraTax tự tính, người so lại.
- **Bị từ chối:** 4c, 6c, 15A, 15B và các mã chưa có chỗ nhập.
- **Box 21 (thuế nước ngoài)** cần `foreign`: `category` (A–G, theo danh sách trên màn hình 1116), `country_code`, `country`,
  `date` (`MM/DD/YY`), `gross_income`, và thuế chia theo `tax_dividends`, `tax_interest`, `tax_rents`, `tax_other`. Tổng thuế
  phải bằng số trên box.

### K-1 1120S — `"form": "K-1 1120S"` — [mẫu](portal_examples/k1_1120s.json)

Giống 1065, nhưng không có `partner_type`.

- **Cần chọn loại:** `10b` như 11b, và `15b` như 17b của 1065.
- **17A** không gõ, người so lại.
- **Bị từ chối:** 13A, 13B và các mã chưa có chỗ nhập.
- **16F (thuế nước ngoài)** cần `foreign`.

### K-1 1041 — `"form": "K-1 1041"` — [mẫu](portal_examples/k1_1041.json)

- **Nhập được từ file mẫu của portal:** box 1–8, 10 và mã A, B của box 9, 11, 12, 13, 14.
- **14B (thuế nước ngoài)** cần `foreign`.
- **14E** không gõ, người so lại.
- `final_k1` là `true` hoặc `false`. Địa chỉ entity lấy từ `payer_address`...; nếu không có thì từ
  `fiduciary_address`, `fiduciary_city`, `fiduciary_state`, `fiduciary_zip` trong `info`. Không ghép hai nguồn. Địa chỉ beneficiary không được gõ.

Với mọi K-1, chạy `portal.py boxes FILE` để xem từng mã trong một file có chỗ nhập không.

## 5. Danh sách việc cho nhóm portal

1. Gửi tên người nhận trên 1099-INT, DIV, G, R và consolidated.
2. Gửi tên đầy đủ của partnership và corporation trên K-1.
3. Gửi ngày mua và ngày bán của từng giao dịch.
4. Thêm các câu hỏi ở mục 3 và ghi câu trả lời vào file answers.
5. Chạy `portal.py convert` ngay khi nhận form, để hỏi lại người dùng khi còn thiếu.
6. Nếu chứng từ có, gửi địa chỉ đầy đủ của entity trên K-1: `payer_address`, `payer_city`, `payer_state`, `payer_zip`.
7. Dùng mã và số hợp lý trong dữ liệu thử: W-2 box 12 với mã thật, INT box 13 không lớn hơn box 8, 1099-G box 3 là 2025.

## 6. Giới hạn hiện tại

- Bảng kết quả với 10 file thử của portal nằm trong [BANG-PORTAL.md](BANG-PORTAL.md).
- Cả mười file đã được gõ vào UltraTax trên client thử, sau khi người bổ sung và thay các chỗ ghi trong BANG-PORTAL.md. Chưa ai đối chiếu số trên tờ khai.
- K-1: UltraTax tự điền tên entity theo EIN đã có trong client. Nếu tên đó khác tên trên K-1 thì script dừng để người xem, nên mỗi payer trong dữ liệu thử cần một EIN riêng.
- Chỉ dùng với client thử và dữ liệu giả cho đến khi hai việc trên xong.
