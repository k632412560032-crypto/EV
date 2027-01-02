"""M6. Mô phỏng điều phối và so P0 đến P3. Đặc tả: 2.3, 4.4, 5.5.

M6a    chạy TRƯỚC M5, trên tháng lập kế hoạch.   NHẬN stations, neighbors, panel_5min, labels_monthly, forecast, scenarios.   TRẢ load_after.
M6b    chạy SAU M5, trên tháng đánh giá.          NHẬN như M6a, thêm allocation.   TRẢ sim_result.
LUẬT MỘT LƯỢT KHÁCH, cả hai phần dùng CHUNG một hàm mô phỏng
1. Lượt ứng viên ở trạm A tại mốc t: busy[t] - busy[t-1] nếu dương, lấy từ tải GỐC. Thiếu một trong hai mốc thì không đếm.
2. Quyết định tại u = t - travel_min phút. R2: A kín lúc u và p_full[u] >= p_advise. Không có dự báo thì dùng R1. R3: A bận từ high_busy.
3. Chọn trạm B lúc u bằng recommend_station, với tải ĐÃ cộng các lượt chuyển trước đó. Giữ một suất trọn vẹn (Quota).
4. Từ t tới t + thời gian chiếm trụ (cắt ở cuối tháng): mỗi mốc trừ ở A min(tải còn lại của A, tỷ lệ đồng ý), cộng đúng lượng đó vào B. Mốc nào A HOẶC B thiếu dữ liệu thì không chuyển.
5. Các lượt xử lý theo thời gian, cùng mốc thì theo thứ tự trạm trong stations. Mỗi loại sạc mô phỏng riêng.
- Trạm nguồn: duoc_xet(nhãn tháng lập kế hoạch, stations, cfg, loại sạc). M6b đo ở tháng sau nhưng vẫn giữ danh sách này. Trạm còn nghi vấn theo nhãn tháng TRƯỚC không được nhận khách: doubtful(nhãn).
- load_after: trung bình giờ sau khi chuyển, mọi trạm nguồn và mọi trạm có tải thay đổi ở ít nhất một kịch bản. S00 là tải gốc.
- sim_result: ba metric. giam_... = % trụ-giờ vượt 80% giảm ở trạm nguồn so với P0. giam_rong_... = đã trừ quá tải mới ở các trạm khác cùng loại. luot_ung_vien = số lượt.
- P2 dùng allocation của S00. P3 dùng allocation của đúng kịch bản và chạy LẠI gợi ý với số trụ mới. Cả hai lấy method toi_uu. Mẫu số luôn là P0, bằng 0 thì ghi 0.

Dùng lại, KHÔNG viết lại: dung_chung/common.py (kịch bản, tính giờ, trụ-giờ vượt 80%, trần thêm trụ, phiếu, trạm được xét, trạm còn nghi vấn) và dung_chung/suggest.py (chọn trạm B, giữ suất, quyết định lời khuyên).
Mọi mốc số lấy từ cfg, không gõ số vào code. Kỳ chạy lấy từ cfg['ky'] (xem ky_mau.yaml), không gõ tháng.
Xong thì chạy:  python chay.py m6a  và  python chay.py m6b   và sửa tới khi hiện chữ ĐẠT."""
from dung_chung.common import *
from dung_chung.suggest import decide_action, recommend_station, Quota

def mo_phong(*a, **k):
    """Viết một hàm dùng chung cho M6a và M6b."""
    raise NotImplementedError('M6 chưa làm')

def run_m6a(vao, cfg):
    raise NotImplementedError('M6a chưa làm')
    # return dict(load_after=...)

def run_m6b(vao, cfg):
    raise NotImplementedError('M6b chưa làm')
    # return dict(sim_result=...)
