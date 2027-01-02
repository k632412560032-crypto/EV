"""M4. Gợi ý trạm B, chọn ngưỡng khuyên đổi, đo chất lượng lời khuyên. Đặc tả: 4.3, 5.3, 6.2, 6.6.

NHẬN   vao['stations'], vao['neighbors'], vao['panel_5min'], vao['labels_monthly'], vao['forecast'].
TRẢ    chon_nguong, loi_khuyen, suggestions, alt_radius, nhieu_khach.
LUẬT CHUNG
- Bỏ khỏi danh sách trạm nhận mọi trạm còn nghi vấn theo nhãn tháng TRƯỚC: doubtful(nhãn). Tháng đầu không có tháng trước thì không bỏ trạm nào.
- Trạm được xét: như M3, lấy theo nhãn tháng trước, và busy_days >= repeat_days. Dữ liệu mẫu không có tháng trước của tháng đầu thì dùng chính tháng đó.
- Đo lời khuyên ở mốc 15 phút (phút 0, 15, 30, 45), chỉ tính lúc trạm A kín, có trạm B và có dữ liệu A lúc khách đến. Chưa trừ suất.
TỪNG BẢNG
- chon_nguong: dùng tháng cfg['ky']['chon_nguong'], sạc chậm. Với mỗi mục tiêu trong goal_grid, lấy mức cao nhất trong advise_grid còn giữ được ít nhất từng đó phần lời khuyên phù hợp của R1. Không mức nào đạt thì ghi 0, tức là dùng R1. minutes_full: cùng quy tắc cho luật "kín càng lâu", thử mọi số phút đã kín có trong dữ liệu. Số phút đã kín tính cả mốc hiện tại là 5.
- loi_khuyen: tháng chọn ngưỡng và các tháng danh_gia. Ba luật: R1, Forecasting ở mọi mức trong advise_grid, kín càng lâu với minutes_full đã chọn. KHÔNG chọn lại mốc nào bằng tháng đánh giá.
- suggestions: mỗi 15 phút mỗi trạm nguồn có một khách hỏi, xử lý theo thời gian rồi theo thứ tự trạm trong stations. receiver_free là số trụ trống của trạm B lúc đó (số trụ trừ số trụ bận), app hiện cho khách (BR-10), không trừ suất đang giữ. R1 và R2 có hạn mức suất riêng. Dùng Quota(số trạm, travel_min // 5).
- alt_radius: các mốc 15 phút trạm đang kín, bao nhiêu phần có nơi nhận trong từng bán kính. Chưa trừ suất.
- nhieu_khach: 1, 2, 3, 5, 10 khách cùng hỏi ở mỗi trạm đang kín, so bốn cách. Không so đáp án vì có lấy mẫu ngẫu nhiên.

Dùng lại, KHÔNG viết lại: dung_chung/common.py (kịch bản, tính giờ, trụ-giờ vượt 80%, trần thêm trụ, phiếu, trạm còn nghi vấn) và dung_chung/suggest.py (chọn trạm B, giữ suất, quyết định lời khuyên).
Mọi mốc số lấy từ cfg, không gõ số vào code. Kỳ chạy lấy từ cfg['ky'] (xem ky_mau.yaml), không gõ tháng.
Xong thì chạy:  python chay.py m4   và sửa tới khi hiện chữ ĐẠT."""
from dung_chung.common import *
from dung_chung.suggest import decide_action, recommend_station, Quota

def run(vao, cfg):
    raise NotImplementedError('M4 chưa làm')
    # return dict(chon_nguong=..., loi_khuyen=..., suggestions=..., alt_radius=..., nhieu_khach=...)
