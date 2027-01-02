# EV ChargeFlow

Code chính thức của phần phân tích. Mọi số trong đặc tả, outline và slide lấy từ `ket_qua/`, không lấy từ nơi khác.

> **Trạng thái 02/01/2027:** đặc tả, config và data contract đã khóa. `ket_qua/` và `hinh/` đang có là kết quả TẠM THỜI của bản code trước, chạy trên 681 trạm. Phải chạy lại trên đủ 1.682 trạm rồi mới đưa số lên slide. Bảng mới (`hanh_dong`, `ban_kinh`, `duong_cong_so_tru`, `loc_tram`, `do_nhay_luot`) chỉ có sau lần chạy đó.

## Chạy

```bash
pip install -r requirements.txt
python run_all.py <thư mục UrbanEVDataset>                      # kết quả vào ket_qua/, hình vào hinh/, khoảng 1 đến 3 phút với 560 trạm, đủ trạm sẽ lâu hơn
python xuat_bang.py <thư mục UrbanEVDataset> .dem bang          # các bảng đúng data contract cho app
python tao_mau.py                                              # dữ liệu giả để dựng giao diện và test, vào mau/
python -m evchargeflow.contract mau                            # kiểm tra định dạng và kiểm tra chéo các bảng
python -m pytest -q                                            # test các luật nghiệp vụ
```

Cần Python từ 3.12. Dữ liệu UrbanEV không nằm trong repo. `<thư mục UrbanEVDataset>` là thư mục có chứa `20220901-20230228_station-raw`.

## Đổi tham số, cập nhật dữ liệu

- Ngưỡng và giả định nằm hết trong `config.yaml`. Sửa xong chạy lại `run_all.py`.
- Thêm tháng mới hoặc trạm mới: thêm file trạm theo đúng dạng gốc, thêm dòng trong `station_information.csv` và hàng, cột trong `station_distance.csv`, xóa thư mục đệm `.dem`, rồi chạy lại. Danh sách trạm và danh sách tháng tự lấy từ dữ liệu, không sửa code. Mọi file trạm phải cùng ngày đầu và ngày cuối, trạm mới thì để trống phần trước khi mở. Dự báo học trên hai tháng liền trước.
- Đổi số trụ của một trạm: sửa `charge_count` trong `station_information.csv` rồi chạy lại. Trong một lần chạy, số trụ của mỗi trạm là cố định.
- Khoảng thời gian lỗi cả mạng: thêm vào `drop_ranges` trong `config.yaml`.
- Trạm đã xác minh xong: thêm dòng `tháng,mã trạm,kết quả` vào `data/phieu_kiem_tra.csv` (kết quả là `binh_thuong`, `da_sua`, `co_loi` hoặc `chua_ro`). Chỉ `binh_thuong` cho trạm được xét mở rộng lại ngay. Trạm `da_sua` phải chờ một tháng sau đó không còn bị gắn cờ.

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
| `tools/kiem_ap_luc.py` | Kiểm áp lực còn lại có phụ thuộc tỷ lệ khách đồng ý không (đặc tả mục 4.4). Chạy sau `run_all.py` | D |
| `evchargeflow/contract.py`, `tables.py` | Data contract, kiểm tra chéo | A, mọi người dùng |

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
- Khi trạm nhận mất dữ liệu giữa chừng, phần tải đã chuyển không còn nhìn thấy. Kiểm tra chéo cho phép tối đa 1% tải đã chuyển.
