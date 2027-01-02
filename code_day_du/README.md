# Code đầy đủ (bản đối chiếu)

Code đối chiếu của phần phân tích. Mọi số trong đặc tả, app và slide chỉ lấy từ `bang/` của một lần chạy duy nhất bằng `../khung/chay.py tat-ca`. Các phân tích phụ nằm ở `bang/phu/`, tính từ chính các bảng đó.

> **Trạng thái 02/01/2027:** đặc tả, config và data contract đã khóa. `../ban_cu/` là kết quả CŨ, chạy trên 681 trạm, chỉ giữ để xem lại. Không lấy số ở đó. Chưa có `bang/` của đủ 1.682 trạm.

Thư mục này là **bản đối chiếu**. Nhóm code từng phần trong bộ khung `../khung/`, không sửa ở đây. Hướng dẫn cho nhóm: https://claude.ai/artifact/P8Q3tAv83Zf7XCwBWhCBzN

## Chạy

Mọi lệnh chạy trong thư mục này: `cd code_day_du` trước.

```bash
pip install -r requirements.txt
python ../khung/chay.py tat-ca --goc <thư mục UrbanEVDataset> --code doi_chieu --ra bang   # 19 bảng chính thức bằng code đối chiếu. Bỏ --code để dùng code của nhóm
python tools/phan_tich_phu.py bang <thư mục UrbanEVDataset>     # phân tích phụ cho báo cáo, chạy sau khi lệnh trên báo ĐẠT, ghi vào bang/phu/
python run_all.py <thư mục UrbanEVDataset>                      # đường chạy cũ, chỉ để dò lỗi, không lấy số
python tools/dong_goi_khung.py ev_khung.zip                     # chép phần dùng chung vào ../khung/, nén để gửi nhóm
python tao_mau.py                                              # dữ liệu giả để dựng giao diện và test, vào ../khung/mau/ và mau_goc/
python -m evchargeflow.contract ../khung/mau                            # kiểm tra định dạng và kiểm tra chéo các bảng
python -m pytest -q                                            # test các luật nghiệp vụ
```

Cần Python từ 3.12. Dữ liệu UrbanEV không nằm trong repo. `<thư mục UrbanEVDataset>` là thư mục có chứa `20220901-20230228_station-raw`.

## Đổi tham số, cập nhật dữ liệu

- Ngưỡng và giả định nằm hết trong `config.yaml`. Sửa xong chạy lại `../khung/chay.py tat-ca`.
- Thêm tháng mới hoặc trạm mới: thêm file trạm theo đúng dạng gốc, thêm dòng trong `station_information.csv` và hàng, cột trong `station_distance.csv`, xóa thư mục đệm `.dem`, rồi chạy lại. Danh sách trạm và danh sách tháng tự lấy từ dữ liệu, không sửa code. Mọi file trạm phải cùng ngày đầu và ngày cuối, trạm mới thì để trống phần trước khi mở. Dự báo học trên hai tháng liền trước. Tháng thứ ba của dữ liệu là tháng chọn ngưỡng: nếu nó chọn mức khác `p_advise`, lệnh chạy dừng và báo mức cần ghi vào `config.yaml`.
- Đổi số trụ của một trạm: sửa `charge_count` trong `station_information.csv` rồi chạy lại. Trong một lần chạy, số trụ của mỗi trạm là cố định.
- Khoảng thời gian lỗi cả mạng: thêm vào `drop_ranges` trong `config.yaml`.
- Trạm đã xác minh xong: thêm dòng `tháng,mã trạm,kết quả` vào `data/phieu_kiem_tra.csv` (kết quả là `binh_thuong`, `da_sua`, `co_loi` hoặc `chua_ro`). Chỉ `binh_thuong` cho trạm được xét mở rộng lại ngay. Trạm `da_sua` phải chờ một tháng sau đó không còn bị gắn cờ. Phiếu `co_loi` và `chua_ro` giữ hiệu lực sang các tháng sau tới khi có dòng kết quả mới.

## File nào làm gì

| File | Module | Vai phụ trách |
|---|---|---|
| `evchargeflow/data.py` | M1 đọc và làm sạch dữ liệu gốc 5 phút | A |
| `evchargeflow/diagnose.py` | M2 gán nhãn trạm, luật BR-02 | A |
| `evchargeflow/forecast.py` | M3 dự báo trạm còn kín khi khách đến | B |
| `evchargeflow/suggest.py` | M4 hàm gợi ý dùng chung và suất đề xuất | B |
| `evchargeflow/optimize.py` | M5 chia trụ | C |
| `evchargeflow/actions.py` | Bảng khả năng thay thế theo bán kính (M4), bảng hành động (M5) | B, C |
| `evchargeflow/simulate.py` | M6 mô phỏng, gọi lại đúng hàm gợi ý của M4 | C (code), D (kịch bản) |
| `evchargeflow/evaluate.py`, `report.py` | Các phép đánh giá, hình, bảng tổng hợp | D |
| `tools/kiem_ap_luc.py` | Phân tích độ nhạy của áp lực còn lại theo tỷ lệ khách đồng ý (đặc tả mục 4.4). `tools/phan_tich_phu.py` tự gọi | D |
| `tools/phan_tich_phu.py` | Có và không có sàng lọc, độ nhạy, cảnh báo khi trạm còn chỗ, kịch bản thuận lợi, so R1 với R2 | Nhóm trưởng |
| `evchargeflow/contract.py`, `tables.py` | Data contract, kiểm tra chéo | A, mọi người dùng |
| `evchargeflow/common.py` | Hàm dùng chung: kịch bản, tính giờ, phần vượt 80%, trần thêm trụ, phiếu | Nhóm trưởng |
| `../khung/` | Bộ khung gửi nhóm: file trống cho từng module, dữ liệu mẫu, lệnh kiểm tra | Nhóm trưởng |
| `doi_chieu/` | Code đối chiếu viết theo đúng bảng bàn giao của khung | Nhóm trưởng |

## Ba mức bằng chứng

- **Lịch sử:** đo trực tiếp trên dữ liệu UrbanEV, như nhãn trạm, chất lượng lời khuyên.
- **Mô phỏng:** giữ nguyên tải lịch sử rồi giả định khách đổi trạm hoặc có thêm trụ. Đây là ước tính, không phải hiệu quả thật.
- **Chưa kiểm chứng:** khách có chịu đổi trạm không, trạm bị gắn cờ có lỗi thật không, thêm trụ phục vụ thêm bao nhiêu khách, có lãi không.

## Giới hạn cần biết

- `charging` suy ra từ `duration × 12`, là số trụ đang sạc ước tính.
- Lượt ứng viên điều phối là số lần trụ bận tăng, không phải số khách. Số trụ bận đôi khi nhảy vọt rồi tụt lại trong 15 phút, nên số lượt có thể cao hơn thực tế. Giới hạn 3 lượt mỗi mốc đã bỏ vì không có căn cứ.
- Mốc nào `charging` lớn hơn `busy` quá 0,01 trụ hoặc âm thì bị bỏ khỏi các chỉ số sạc, số trụ bận vẫn giữ.
- Thiếu file của trạm nào thì trạm đó không được xét. Code in cảnh báo khi chưa đủ file.
- Khoảng cách giữa hai trạm là đường chim bay.
- Mức giảm ở trạm nguồn (`cut`) và mức giảm ròng (`net`, đã trừ quá tải mới ở trạm nhận) là hai số khác nhau. Khi nói hiệu quả cả mạng thì dùng số ròng.
- Sau khi thêm trụ, việc gợi ý được xét lại theo sức chứa mới, nhưng xác suất dự báo vẫn học trên sức chứa cũ.
- Khách chỉ được chuyển ở những mốc mà cả hai trạm đều có dữ liệu. Tổng tải mốc 5 phút vì vậy giữ nguyên. Trung bình giờ có thể lệch nhẹ khi một trạm thiếu vài mốc trong giờ, kiểm tra chéo cho phép tối đa 1% tải đã chuyển.
- Trạm bị gắn cờ tháng trước mà chưa xác minh, hoặc còn phiếu chưa xử lý xong, thì không được nhận khách. Luật này dùng nhãn tháng trước vì lúc gợi ý chưa có nhãn tháng này.
- UrbanEV không có phiếu kiểm tra. Khi chạy lại lịch sử, trạm từng bị gắn cờ mà tháng sau hết dấu hiệu thì được xét thêm trụ lại. Khi vận hành thật, phiếu còn mở sẽ giữ trạm ở trạng thái tạm hoãn.
- Không có dự báo mà trạm đang kín thì dùng cách đơn giản (R1). Cột `no_forecast` đếm riêng các lượt này.
- Mức 60% chọn trên tháng 11/2022 theo mục tiêu giữ 90% lời khuyên phù hợp, xem `bang/chon_nguong.csv`. 90% là lựa chọn quản trị, 60% không phải mức tối ưu theo chi phí. Kết quả tháng 12 đến tháng 2 là đánh giá hồi cứu, nhóm đã xem các tháng này trong lúc phát triển.
