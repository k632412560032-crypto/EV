"""M2. Gán nhãn trạm mỗi tháng. Đặc tả: 4.1, 4.2, 5.1.

NHẬN   vao['stations'], vao['panel_5min'], vao['panel_hourly'], vao['phieu'] ({tháng: {trạm: kết quả}}).
TRẢ    labels_monthly cho các tháng cfg['ky']['nhan'], đủ mọi trạm.
LUẬT, xét theo đúng thứ tự này
1. coverage < min_coverage: mat_tin_hieu. Nếu trước tháng đó trạm chưa từng có dữ liệu thì là chua_du_lich_su.
2. low_charge_days >= repeat_days, hoặc longest_frozen_h >= frozen_h: can_kiem_tra.
3. busy_days >= repeat_days: ban_cao_lap_lai.   4. busy_days > 0: theo_doi.   5. Còn lại: binh_thuong.
- busy_days: số ngày có ít nhất một giờ busy_rate >= high_busy. low_charge_days: số ngày có giờ vừa bận cao vừa charging_mean < low_charge x busy_mean. Thiếu charging thì không tính là ít sạc.
- longest_frozen_h: chuỗi mốc 5 phút dài nhất mà busy giữ nguyên MỘT số và busy >= high_busy x capacity. Thiếu một mốc là đứt chuỗi.
- check_group (chỉ cho can_kiem_tra): charge_ratio cả tháng < almost_none là gan_nhu_khong_sac, còn lại van_co_sac.
- verified: lấy từ carry(vao['phieu'], tháng). Không có phiếu thì chua_xac_minh nếu bị gắn cờ, chua_can nếu không.
- So sánh với mốc số luôn chừa sai số 1e-9, vì 0,8 x 10 trong máy không đúng bằng 8.

Dùng lại, KHÔNG viết lại: dung_chung/common.py (kịch bản, tính giờ, trụ-giờ vượt 80%, trần thêm trụ, phiếu, trạm còn nghi vấn) và dung_chung/suggest.py (chọn trạm B, giữ suất, quyết định lời khuyên).
Mọi mốc số lấy từ cfg, không gõ số vào code. Kỳ chạy lấy từ cfg['ky'] (xem ky_mau.yaml), không gõ tháng.
Xong thì chạy:  python chay.py m2   và sửa tới khi hiện chữ ĐẠT."""
from dung_chung.common import *


def run(vao, cfg):
    raise NotImplementedError('M2 chưa làm')
    # return dict(labels_monthly=...)
