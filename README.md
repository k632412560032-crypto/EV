# EV ChargeFlow

Hệ thống giúp quản lý trạm sạc chọn cách xử lý cho từng trạm báo bận: theo dõi, gợi ý khách sang trạm gần, kiểm tra trạm, hay khảo sát thêm trụ.

## Mở thư mục nào?

| Thư mục | Là gì | Ai cần mở |
|---|---|---|
| **[`khung/`](khung)** | Bộ khung để nhóm code: file trống cho từng phần, dữ liệu mẫu, lệnh kiểm tra, notebook EDA, app | **Cả nhóm. Bắt đầu ở đây** |
| [`code_day_du/`](code_day_du) | Code đã viết xong mọi phần, dùng để so khi kết quả bị lệch hoặc thay phần không kịp | Nhóm trưởng |
| [`ban_cu/`](ban_cu) | Kết quả và hình của lần chạy cũ, 681 trạm. **Không lấy số ở đây** | Không cần mở |

`ev_khung.zip` gửi cho nhóm chính là thư mục `khung/`.

## Mỗi phần nằm ở đâu?

| Phần | Nhóm code vào | Code đầy đủ để so |
|---|---|---|
| EDA | `khung/eda.ipynb` | không có |
| M1 Làm sạch dữ liệu | `khung/modules/m1_du_lieu.py` | `code_day_du/evchargeflow/data.py` |
| M2 Nhãn trạm | `khung/modules/m2_nhan_tram.py` | `code_day_du/evchargeflow/diagnose.py` |
| M3 Dự báo | `khung/modules/m3_du_bao.py` | `code_day_du/evchargeflow/forecast.py` |
| M4 Gợi ý trạm | `khung/modules/m4_goi_y.py` | `code_day_du/evchargeflow/suggest.py` |
| M5 Chia trụ | `khung/modules/m5_chia_tru.py` | `code_day_du/evchargeflow/optimize.py` |
| M6 Mô phỏng | `khung/modules/m6_mo_phong.py` | `code_day_du/evchargeflow/simulate.py` |
| App | `khung/app.py` | chưa có |

## Tài liệu

- [Đặc tả](https://claude.ai/artifact/FEomhCuzKpEg9f9gQR8E2a): luật, công thức, KPI
- [Hướng dẫn triển khai](https://claude.ai/artifact/P8Q3tAv83Zf7XCwBWhCBzN): đọc đặc tả, dùng GitHub, code từng phần với AI

## Lấy số ở đâu?

Chỉ lấy từ thư mục `bang/`, tạo ra khi chạy đủ 1.682 trạm. Hiện **chưa có**, nên chưa có số nào được đưa lên slide.
