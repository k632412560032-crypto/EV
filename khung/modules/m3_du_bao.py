"""M3. Dự báo: khi khách đến sau 30 phút, trạm có kín không. Đặc tả: 5.2, 6.2.

NHẬN   vao['stations'], vao['panel_5min'], vao['labels_monthly'].
TRẢ    forecast dạng Wide: Wide(p_full=bảng rộng). Hàng là thời điểm DỰ BÁO (made_at), cột là mã trạm, giá trị là xác suất trạm KÍN lúc made_at + travel_min phút, từ 0 đến 1.
LUẬT
- Dự báo các tháng cfg['ky']['du_bao'], mỗi tháng học lại trên HAI tháng liền trước (dữ liệu mẫu chỉ có một tháng thì học một tháng).
- Trạm để học: trạm được xét ở tháng liền trước (nhãn ban_cao_lap_lai hoặc đã xác minh bình thường, đủ min_piles, coverage >= survey_coverage). Không dùng nhãn của tháng đang dự báo.
- Trạm phải dự báo: MỌI trạm một loại trụ, từ min_piles trụ. Đủ MỌI mốc 5 phút có dữ liệu, vì mô phỏng cần.
- Biến chỉ dùng dữ liệu tới lúc made_at. Bỏ các mẫu học ở 30 phút cuối, vì đáp án của chúng nằm trong tháng dự báo.
- Model LightGBM, cố định random_state. Tham số đặt sẵn, không dò trên tháng 12, 1, 2.
CHAY.PY KIỂM  đủ trạm, đủ mốc, và xóa dữ liệu tương lai thì dự báo không đổi. Không có đáp án mẫu vì mỗi model ra xác suất hơi khác nhau.

Dùng lại, KHÔNG viết lại: dung_chung/common.py (kịch bản, tính giờ, trụ-giờ vượt 80%, trần thêm trụ, phiếu, trạm còn nghi vấn) và dung_chung/suggest.py (chọn trạm B, giữ suất, quyết định lời khuyên).
Mọi mốc số lấy từ cfg, không gõ số vào code. Kỳ chạy lấy từ cfg['ky'] (xem ky_mau.yaml), không gõ tháng.
Xong thì chạy:  python chay.py m3   và sửa tới khi hiện chữ ĐẠT."""
from dung_chung.common import *


def run(vao, cfg):
    raise NotImplementedError('M3 chưa làm')
    # return dict(forecast=Wide(p_full=...))
