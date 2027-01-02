# Bộ khung EV ChargeFlow

Khung này cố định luật, tham số và các bảng bàn giao, để mỗi người code một phần cùng lúc mà ghép lại vẫn khớp.

Mới bắt đầu thì đọc [hướng dẫn triển khai](https://claude.ai/artifact/P8Q3tAv83Zf7XCwBWhCBzN): đọc đặc tả thế nào, dùng GitHub ra sao, làm từng phần với AI.

## Cài và thử

```bash
pip install -r requirements.txt        # Python từ 3.12
python chay.py m5                      # thay m5 bằng phần của bạn. Lúc đầu sẽ báo "chưa làm"
```

## Trong khung có gì

| Chỗ | Là gì | Ai được sửa |
|---|---|---|
| `modules/m?_....py` | Phần của từng người. Đầu file ghi sẵn nhận gì, trả gì, luật nào | Người phụ trách |
| `eda.ipynb` | Notebook EDA theo 4 bước của đề, có sẵn câu hỏi và một hình làm mẫu. Mở bằng `jupyter notebook eda.ipynb` | Người làm M1 |
| `app.py` | App Streamlit, đọc bảng trong `mau/`, sau đổi sang `bang/` | Người làm app |
| `dung_chung/`, `config.yaml`, `ky_mau.yaml`, `chay.py` | Hàm, tham số, định dạng bảng, lệnh kiểm tra dùng chung | Chỉ nhóm trưởng |
| `mau/` | Dữ liệu giả, có sẵn đầu vào và đáp án của mọi phần | Không ai |
| `ca_kho/` | Đáp án của các tình huống lạ: thiếu dữ liệu giữa chừng, hai trạm bằng nhau, phiếu cũ còn mở. `chay.py` tự chạy thêm, không cần làm gì | Không ai |
| `mau_goc/` | Dữ liệu gốc giả, để thử M1 | Không ai |
| `du_lieu_that/` | Bảng thật của 560 trạm, để chạy thử | Không ai |
| `bang_nhom/`, `ket_qua/` | Kết quả chạy thử trên dữ liệu thật. Đẩy lên GitHub | Tự sinh |
| `bang/` | Kết quả chính thức của lần chạy ghép. Người ghép đẩy lên | Tự sinh |
| `ra/` | Kết quả trên dữ liệu mẫu, không đẩy lên | Tự sinh |
| `.github/` | Để GitHub tự kiểm mỗi khi có người đẩy code | Không ai |

## Ai nhận gì, trả gì

| Phần | Nhận | Trả |
|---|---|---|
| M1 | dữ liệu gốc | `stations`, `neighbors`, `panel_5min`, `panel_hourly` |
| M2 | `stations`, `panel_5min`, `panel_hourly`, phiếu kiểm tra | `labels_monthly` |
| M3 | `stations`, `panel_5min`, `labels_monthly` | `forecast` |
| M4 | `stations`, `neighbors`, `panel_5min`, `labels_monthly`, `forecast` | `chon_nguong`, `loi_khuyen`, `suggestions`, `alt_radius`, `nhieu_khach` |
| M6a | `stations`, `neighbors`, `panel_5min`, `labels_monthly`, `forecast`, `scenarios` | `load_after` |
| M5 | `stations`, `panel_hourly`, `labels_monthly`, `load_after`, `alt_radius`, `scenarios` | `shortlist`, `allocation`, `stability`, `k_curve`, `actions` |
| M6b | như M6a, thêm `allocation` | `sim_result` |
| App | mọi bảng, trừ `panel_5min` và `forecast` | ba trang |

Tên cột, kiểu dữ liệu và khoảng giá trị nằm trong `SCHEMA` ở `dung_chung/contract.py`.

## Năm quy ước

1. **Đơn vị.** Cột tên `..._pct`, `sim_result.value` của hai mức giảm và `cut_pct` là %, từ 0 đến 100. Mọi tỷ lệ khác từ 0 đến 1. Khoảng cách là km. Giá theo đơn vị gốc của UrbanEV.
2. **Thời gian.** Giờ 08:00 là 08:00 đến 08:59. Tháng ghi dạng `2022-12`. Nhãn để ra quyết định trong tháng là nhãn của tháng trước.
3. **Ô trống** là không có dữ liệu, không phải 0.
4. **So với mốc số** luôn chừa 1e-9, ví dụ `busy >= 0.8 * cap - 1e-9`.
5. **Hai bảng dài** `panel_5min` và `forecast` trong code ở dạng rộng (`Wide`): `vao['panel_5min'].cut('busy', '2022-12')` trả về bảng có hàng là thời gian, cột là mã trạm.

## Chạy dữ liệu thật và chuyển kết quả cho người sau

Thư mục `du_lieu_that/` có sẵn bảng thật của 560 trạm. Khi phần của bạn đã ĐẠT trên dữ liệu mẫu:

```bash
python chay.py m5 --that                                      # đầu vào là bảng có sẵn, không phải chờ ai
python chay.py m5 --noi                                       # đầu vào là bảng các bạn khác đã đẩy lên, nếu có
python chay.py m1 --that --goc "D:/.../UrbanEVDataset"        # riêng M1 cần dữ liệu gốc
```

Lệnh ghi hai thứ, đẩy cả hai lên GitHub cùng code:

| Chỗ | Là gì |
|---|---|
| `bang_nhom/` | Bảng bạn chạy ra. Người làm phần sau kéo về rồi chạy `--noi` là dùng được |
| `ket_qua/m5.md` | Tóm tắt: số chính, chỗ lệch so với bản đối chiếu. Bạn viết thêm nhận xét ở cuối |

M3 không so từng số. Nhìn điểm dự báo ở nhóm "trạm được xét", phải cao hơn dòng "đoán giữ nguyên".

Các bảng này là dữ liệu thật, nên repo nhóm phải để Private. Bộ UrbanEV gốc khoảng 2,3 GB thì để trên Drive, không đưa lên GitHub.

## Ghép và chạy thật

Chỉ một người chạy, trên một máy, sau khi mọi phần đã ĐẠT:

```bash
python chay.py tat-ca --goc "D:/.../UrbanEVDataset"        # ghi vào bang/
python chay.py tat-ca --goc "D:/.../UrbanEVDataset" --tu m4 # sửa từ M4 trở đi thì chạy tiếp từ M4
```

Nếu tháng 11 chọn mức khuyên đổi khác `p_advise`, lệnh sẽ dừng và báo. Nhóm trưởng sửa `config.yaml` rồi chạy lại từ `m4`. Số trong slide, báo cáo và app chỉ lấy từ `bang/` của lần chạy này.

Các phân tích phụ cho báo cáo (có và không có sàng lọc, độ nhạy, kịch bản thuận lợi, cảnh báo khi trạm còn chỗ) do nhóm trưởng chạy từ chính `bang/` này, kết quả ở `bang/phu/`. Không ai phải code thêm.
