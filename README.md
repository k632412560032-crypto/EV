# EV ChargeFlow

Hệ thống giúp quản lý trạm sạc chọn cách xử lý cho từng trạm báo bận: theo dõi, gợi ý khách sang trạm gần, kiểm tra trạm, hay khảo sát thêm trụ.

## Mở thư mục nào?

| Thư mục | Là gì | Ai cần mở |
|---|---|---|
| **[`khung/`](khung)** | Bộ khung để nhóm code: file trống cho từng phần, dữ liệu mẫu, lệnh kiểm tra, notebook EDA, app | **Cả nhóm. Bắt đầu ở đây** |
| [`code_day_du/`](code_day_du) | Code đã viết xong mọi phần, dùng để so khi kết quả bị lệch hoặc thay phần không kịp | Nhóm trưởng |
| [`ban_cu/`](ban_cu) | Kết quả và hình của lần chạy cũ, 681 trạm. **Không lấy số ở đây** | Không cần mở |

`ev_khung.zip` gửi cho nhóm là thư mục `khung/`, kèm thêm `du_lieu_that/`: bảng thật của 560 trạm để chạy thử. Repo này công khai nên không để thư mục đó ở đây.

## Hai thư mục khớp nhau thế nào?

`khung/modules/` là đề, `code_day_du/doi_chieu/` là lời giải. Tên file giống hệt nhau, nhận và trả cùng một loại bảng. File lời giải ngắn vì phần tính toán chính nằm trong `code_day_du/evchargeflow/`.

| Phần | Đề: `khung/modules/` | Lời giải: `code_day_du/doi_chieu/` | Phần tính chính: `code_day_du/evchargeflow/` |
|---|---|---|---|
| M1 Làm sạch dữ liệu | `m1_du_lieu.py` | `m1_du_lieu.py` | `data.py` |
| M2 Nhãn trạm | `m2_nhan_tram.py` | `m2_nhan_tram.py` | `diagnose.py` |
| M3 Dự báo | `m3_du_bao.py` | `m3_du_bao.py` | `forecast.py` |
| M4 Gợi ý trạm | `m4_goi_y.py` | `m4_goi_y.py` | `suggest.py` và `evaluate.py` |
| M5 Chia trụ | `m5_chia_tru.py` | `m5_chia_tru.py` | `optimize.py` và `actions.py` |
| M6 Mô phỏng | `m6_mo_phong.py` | `m6_mo_phong.py` | `simulate.py` |
| EDA | `khung/eda.ipynb` | chưa có | |
| App | `khung/app.py` | chưa có | |

Chỉ `khung/` có: dữ liệu mẫu (`mau/`, `mau_goc/`), tình huống khó (`ca_kho/`), lệnh chạy và kiểm tra (`chay.py`). Chỉ `code_day_du/` có: test (`tests/`), công cụ của nhóm trưởng (`tools/`, `tao_mau.py`), đường chạy cũ để dò lỗi (`run_all.py`).

## Tài liệu

- [Đặc tả](https://claude.ai/artifact/FEomhCuzKpEg9f9gQR8E2a): luật, công thức, KPI
- [Hướng dẫn triển khai](https://claude.ai/artifact/P8Q3tAv83Zf7XCwBWhCBzN): đọc đặc tả, dùng GitHub, code từng phần với AI

## Lấy số ở đâu?

Chỉ lấy từ thư mục `bang/`, tạo ra khi chạy đủ 1.682 trạm. Hiện **chưa có**, nên chưa có số nào được đưa lên slide.
