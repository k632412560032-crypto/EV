"""M1. Làm sạch dữ liệu. Đặc tả: 2.1, 3.1, 3.2, 3.3.

NHẬN   goc: thư mục UrbanEVDataset (bản thử là mau_goc/, cùng dạng). moc_loi.csv: 326 mốc lỗi cả mạng.
TRẢ    stations, neighbors, panel_5min (dạng Wide: busy, charging, price), panel_hourly.
LUẬT
- charging = duration x 12. price = e_price + s_price. capacity = charge_count.
- type: fast_count = 0 là slow, slow_count = 0 là fast, có cả hai là mixed.
- Mốc trong moc_loi.csv và trong cfg['drop_ranges'] (từ mốc đầu, không gồm mốc cuối): busy, charging, price đều để trống.
- charging < -charging_tol hoặc > busy + charging_tol: để trống charging, giữ busy.
- Giờ 08:00 là trung bình các mốc 08:00 đến 08:55, cần ít nhất valid_marks mốc. Dùng hàm hourly().
- busy_rate = busy_mean / capacity. charge_ratio = charging_mean / busy_mean, trống khi busy_mean = 0.
- neighbors: cùng type, không phải mixed, cách nhau tối đa radius_km, km = mét / 1000, làm tròn 3 số. Xếp theo km, bằng nhau thì trạm đứng trước trong file trước.
- stations: mọi trạm có trong station_information.csv, giữ thứ tự của file đó, kèm lat, lon. cap_add = hàm cap_add(capacity, cfg).
- Trạm có trong station_information.csv mà thiếu file số liệu, hoặc file có mốc thời gian khác các file còn lại: dừng và báo mã trạm, không tự bỏ qua.
- Không lấp ô trống. Ô trống là không có dữ liệu, không phải 0.
LƯU Ý  file gốc 1.682 trạm x 52.128 mốc: đọc từng file chỉ lấy cột cần, dùng float32.

Dùng lại, KHÔNG viết lại: dung_chung/common.py (kịch bản, tính giờ, trụ-giờ vượt 80%, trần thêm trụ, phiếu, trạm được xét, trạm còn nghi vấn) và dung_chung/suggest.py (chọn trạm B, giữ suất, quyết định lời khuyên).
Mọi mốc số lấy từ cfg, không gõ số vào code. Kỳ chạy lấy từ cfg['ky'] (xem ky_mau.yaml), không gõ tháng.
Xong thì chạy:  python chay.py m1   và sửa tới khi hiện chữ ĐẠT."""
from dung_chung.common import *


def run(goc, cfg):
    raise NotImplementedError('M1 chưa làm')
    # return dict(stations=..., neighbors=..., panel_5min=Wide(busy=..., charging=..., price=...), panel_hourly=...)
