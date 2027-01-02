# EV ChargeFlow

Code chính thức của phần phân tích. Mọi số trong đặc tả, outline và slide lấy từ `ket_qua/`, không lấy từ nơi khác.

## Chạy

```bash
pip install -r requirements.txt
python run_all.py <thư mục UrbanEVDataset>                      # kết quả vào ket_qua/, hình vào hinh/, khoảng 1 đến 3 phút
python xuat_bang.py <thư mục UrbanEVDataset> .dem bang          # các bảng đúng data contract cho app
python tao_mau.py                                              # dữ liệu giả để dựng giao diện và test, vào mau/
python -m evchargeflow.contract mau                            # kiểm tra định dạng và kiểm tra chéo các bảng
python -m pytest -q                                            # test các luật nghiệp vụ
```

Cần Python từ 3.12. Dữ liệu UrbanEV không nằm trong repo. `<thư mục UrbanEVDataset>` là thư mục có chứa `20220901-20230228_station-raw`.

## Đổi tham số, cập nhật dữ liệu

- Ngưỡng và giả định nằm hết trong `config.yaml`. Sửa xong chạy lại `run_all.py`.
- Thêm tháng mới hoặc trạm mới: thêm file trạm theo đúng dạng gốc, cập nhật `data/tram_da_nap.csv` và `MONTHS` trong `data.py`, rồi chạy lại. Dự báo tự học trên hai tháng liền trước.
- Trạm đã xác minh xong: truyền `verified={mã trạm: 'binh_thuong' | 'da_sua' | 'co_loi' | 'chua_ro'}` vào `diagnose.label_month`. Hai giá trị đầu cho trạm được xét mở rộng lại.

## File nào làm gì

| File | Module | Vai phụ trách |
|---|---|---|
| `evchargeflow/data.py` | M1 đọc và làm sạch dữ liệu gốc 5 phút | A |
| `evchargeflow/diagnose.py` | M2 gán nhãn trạm, luật BR-02 | A |
| `evchargeflow/forecast.py` | M3 dự báo trạm còn kín khi khách đến | B |
| `evchargeflow/suggest.py` | M4 hàm gợi ý dùng chung và suất đề xuất | B |
| `evchargeflow/optimize.py` | M5 chia trụ | C |
| `evchargeflow/simulate.py` | M6 mô phỏng, gọi lại đúng hàm gợi ý của M4 | C (code), D (kịch bản) |
| `evchargeflow/evaluate.py`, `report.py` | Các phép đánh giá, hình, bảng tổng hợp | D |
| `evchargeflow/contract.py`, `tables.py` | Data contract, kiểm tra chéo | A, mọi người dùng |

## Ba mức bằng chứng

- **Lịch sử:** đo trực tiếp trên dữ liệu UrbanEV, như nhãn trạm, chất lượng lời khuyên.
- **Mô phỏng:** giữ nguyên tải lịch sử rồi giả định khách đổi trạm hoặc có thêm trụ. Đây là ước tính, không phải hiệu quả thật.
- **Chưa kiểm chứng:** khách có chịu đổi trạm không, trạm bị gắn cờ có lỗi thật không, thêm trụ phục vụ thêm bao nhiêu khách, có lãi không.

## Giới hạn cần biết

- `charging` suy ra từ `duration × 12`, là số trụ đang sạc ước tính.
- Lượt ứng viên điều phối là số lần trụ bận tăng, không phải số khách.
- Chạy trên 681 trạm trong `data/tram_da_nap.csv`, gồm trạm cần xét và các trạm lân cận gần nhất. Trạm nhận chỉ tìm trong số này.
- Khoảng cách giữa hai trạm là đường chim bay.
- Sau khi thêm trụ, việc gợi ý được xét lại theo sức chứa mới, nhưng xác suất dự báo vẫn học trên sức chứa cũ.
- Khi trạm nhận mất dữ liệu giữa chừng, phần tải đã chuyển không còn nhìn thấy. Kiểm tra chéo cho phép tối đa 1% tải đã chuyển.
