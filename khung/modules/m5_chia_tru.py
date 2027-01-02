"""M5. Chia K trụ và lập bảng hành động. Đặc tả: 4.4, 4.5, 5.4.

NHẬN   vao['stations'], vao['panel_hourly'], vao['labels_monthly'], vao['load_after'], vao['alt_radius'], vao['scenarios'].
TRẢ    shortlist, allocation, stability, k_curve, actions.
LUẬT
- Trạm nguồn của tháng lập kế hoạch: nhãn ban_cao_lap_lai (hoặc can_kiem_tra đã xác minh binh_thuong), verified không phải co_loi, chua_ro, da_sua, một loại trụ, >= min_piles, coverage >= survey_coverage, busy_days >= repeat_days.
- shortlist: mỗi kịch bản một lần. busy_days_after và eligible tính từ load_after của ĐÚNG kịch bản đó, không dùng tải gốc.
- allocation: riêng từng loại sạc, từng kịch bản, từng K trong k_grid. Mỗi trụ vào trạm giảm được nhiều nhất trụ-giờ vượt 80%. Bằng nhau thì trạm đứng trước trong stations. Lợi ích bằng 0 thì dừng, dù chưa hết K. Trần mỗi trạm là cap_add.
- Hai cách đơn giản: ban_nhat (busy_mean trung bình / capacity), hay_ban_nhat (số giờ bận cao). Mỗi trạm một trụ theo thứ hạng, hết danh sách mà còn trụ thì quay lại vòng hai.
- stability: đếm từ allocation, method toi_uu, K = k_default. Đủ 19/19 là uu_tien_khao_sat, từ 1 là phu_thuoc_kich_ban, 0 là chua_uu_tien.
- k_curve: các vòng cfg['ky']['vong_tru'], tải gốc trong panel_hourly, K từ 0 đến k_curve_max. Chia bằng tháng lập kế hoạch, đo bằng tháng sau.
- actions: câu chữ lấy từ CODES. Luôn dùng K = k_default. Mỗi trạm có đúng một việc nhóm dai_han.

Dùng lại, KHÔNG viết lại: dung_chung/common.py (kịch bản, tính giờ, trụ-giờ vượt 80%, trần thêm trụ, phiếu, trạm còn nghi vấn) và dung_chung/suggest.py (chọn trạm B, giữ suất, quyết định lời khuyên).
Mọi mốc số lấy từ cfg, không gõ số vào code. Kỳ chạy lấy từ cfg['ky'] (xem ky_mau.yaml), không gõ tháng.
Xong thì chạy:  python chay.py m5   và sửa tới khi hiện chữ ĐẠT."""
from dung_chung.common import *


def run(vao, cfg):
    raise NotImplementedError('M5 chưa làm')
    # return dict(shortlist=..., allocation=..., stability=..., k_curve=..., actions=...)
