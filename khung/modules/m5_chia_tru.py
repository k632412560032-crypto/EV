"""M5. Chia K trụ và lập bảng hành động. Đặc tả: 4.4, 4.5, 5.4.

NHẬN   vao['stations'], vao['panel_hourly'], vao['labels_monthly'], vao['load_after'], vao['alt_radius'], vao['scenarios'].
TRẢ    shortlist, allocation, stability, k_curve, actions.
LUẬT
- Trạm nguồn: duoc_xet(nhãn tháng lập kế hoạch, stations, cfg, loại sạc).
- shortlist: mỗi kịch bản một lần. busy_days_after và eligible tính từ load_after của ĐÚNG kịch bản đó, không dùng tải gốc. load_after đã làm tròn 4 số, nên khi so với high_busy x capacity ở đây chừa 1e-4, không phải 1e-9.
- allocation: riêng từng loại sạc, từng kịch bản, từng K trong k_grid. Mỗi trụ vào trạm giảm được nhiều nhất trụ-giờ vượt 80%. Bằng nhau thì trạm đứng trước trong stations. Lợi ích bằng 0 thì dừng, dù chưa hết K. Trần mỗi trạm là cap_add.
- Hai cách đơn giản: ban_nhat (busy_mean trung bình / capacity), hay_ban_nhat (số giờ bận cao). Mỗi trạm một trụ theo thứ hạng, hết danh sách mà còn trụ thì quay lại vòng hai.
- stability: đếm từ allocation, method toi_uu, K = k_default. Đủ 19/19 là uu_tien_khao_sat, từ 1 là phu_thuoc_kich_ban, 0 là chua_uu_tien.
- k_curve: các vòng cfg['ky']['vong_tru'], tải gốc trong panel_hourly, K từ 0 đến k_curve_max. Chia bằng tháng lập kế hoạch, đo bằng tháng sau.
- actions: câu chữ lấy từ CODES. Luôn dùng K = k_default. Lập cho mọi trạm một loại trụ từ min_piles trụ. Mỗi trạm có thể có nhiều việc, mỗi việc một dòng:
  giup_khach: trạm có trong alt_radius thì goi_y_duoc nếu rate_any ở bán kính radius_km > 0, ngược lại khong_goi_y_duoc. Trạm không có lúc nào kín thì không có dòng này.
  kiem_tra: bat_thuong nếu nhãn can_kiem_tra mà verified khác binh_thuong, hoặc phiếu còn mở (OPEN). Không thì mat_tin_hieu, chua_du_lich_su theo nhãn. Thêm thieu_theo_gio nếu có gap_hours mà nhãn không phải hai loại vừa nêu.
  dai_han, đúng MỘT dòng, xét lần lượt: tam_hoan nếu có bat_thuong, mat_tin_hieu, chua_du_lich_su, da_sua, hoặc busy_days >= repeat_days mà coverage < survey_coverage. Rồi tới nhóm trong stability nếu trạm có ở đó. Còn lại: theo_doi.
  x_add_min, x_add_max: số trụ ít nhất và nhiều nhất trong các kịch bản trạm ĐƯỢC chọn, không chọn lần nào thì để trống. selected_prev: kỳ trước có được chọn không.
  evidence: câu có số liệu. Với trạm được xét, ghi số ngày bận cao và trụ-giờ vượt 80% trước (S00) và sau điều phối (thấp nhất đến cao nhất), số kịch bản được chọn, độ phủ. Máy không so câu chữ nên tự đọc lại vài dòng.

Dùng lại, KHÔNG viết lại: dung_chung/common.py (kịch bản, tính giờ, trụ-giờ vượt 80%, trần thêm trụ, phiếu, trạm được xét, trạm còn nghi vấn) và dung_chung/suggest.py (chọn trạm B, giữ suất, quyết định lời khuyên).
Mọi mốc số lấy từ cfg, không gõ số vào code. Kỳ chạy lấy từ cfg['ky'] (xem ky_mau.yaml), không gõ tháng.
Xong thì chạy:  python chay.py m5   và sửa tới khi hiện chữ ĐẠT."""
from dung_chung.common import *


def run(vao, cfg):
    raise NotImplementedError('M5 chưa làm')
    # return dict(shortlist=..., allocation=..., stability=..., k_curve=..., actions=...)
