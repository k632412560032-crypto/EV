"""Phần DÙNG CHUNG của mọi module: mã việc, 19 kịch bản, cách tính giờ, trụ-giờ vượt 80%, trần thêm trụ, phiếu kiểm tra, bảng rộng. Không ai viết lại các hàm này trong module của mình."""
from pathlib import Path
import numpy as np, pandas as pd

OPEN = ('co_loi', 'chua_ro')                                        # phiếu chưa xử lý xong
# mã: (nhóm việc, trạm gặp vấn đề gì, nên làm gì, cần xác minh gì trước)
CODES = {
    'goi_y_duoc': ('giup_khach', 'Có lúc kín, gần đó có nơi nhận', 'Gợi ý trạm khác, hiện rõ khoảng cách và chênh lệch giá', 'Khách có chịu đổi trạm không'),
    'khong_goi_y_duoc': ('giup_khach', 'Có lúc kín, không có hoặc không rõ nơi nhận', 'Không khuyên đổi, báo lý do cho khách', 'Trạm gần có mất dữ liệu không'),
    'bat_thuong': ('kiem_tra', 'Trạng thái bận có dấu hiệu bất thường', 'Xác minh trước khi xét thêm trụ', 'Trạng thái thật của trụ'),
    'mat_tin_hieu': ('kiem_tra', 'Mất tín hiệu phần lớn tháng', 'Kiểm tra kết nối', 'Mất dữ liệu hay trạm ngừng chạy'),
    'chua_du_lich_su': ('kiem_tra', 'Chưa đủ dữ liệu lịch sử', 'Thu thêm dữ liệu, chỉ hiện trạng thái hiện tại', 'Ngày trạm bắt đầu hoạt động'),
    'thieu_theo_gio': ('kiem_tra', 'Thiếu dữ liệu lặp lại ở cùng khung giờ', 'Kiểm tra kết nối ở các giờ hay thiếu', 'Mất dữ liệu hay trạm ngừng chạy'),
    'tam_hoan': ('dai_han', 'Chưa đủ căn cứ để xét thêm trụ', 'Tạm hoãn xét thêm trụ', 'Xong việc ở nhóm kiểm tra, hoặc đủ dữ liệu'),
    'uu_tien_khao_sat': ('dai_han', 'Quá tải lặp lại, được chọn ở mọi kịch bản', 'Ưu tiên khảo sát thêm trụ', 'Mặt bằng, nguồn điện, chi phí'),
    'phu_thuoc_kich_ban': ('dai_han', 'Quá tải lặp lại, chỉ được chọn ở một số kịch bản', 'Theo dõi thêm một kỳ rồi mới khảo sát', 'Tỷ lệ khách chịu đổi trạm'),
    'chua_uu_tien': ('dai_han', 'Bận cao lặp lại nhưng chưa được chọn', 'Theo dõi', 'Kỳ sau còn bận cao không'),
    'theo_doi': ('dai_han', 'Bận cao ít ngày hoặc không có', 'Theo dõi', 'Không có'),
}

def scenarios(cfg):
    """19 kịch bản. Mã S00 đến S18 chỉ lấy từ đây."""
    R = [('S00', 'R0', 0., 'khong', 0, 0)]; n = 0
    for pol in ('R2', 'R3'):
        for a in cfg['accept_rates']:
            for k, s in enumerate(('ngan', 'vua', 'dai')): n += 1; R.append((f'S{n:02d}', pol, a, s, cfg['stay_h']['slow'][k], cfg['stay_h']['fast'][k]))
    return pd.DataFrame(R, columns=['scenario_id', 'policy', 'accept_rate', 'stay_level', 'stay_h_slow', 'stay_h_fast'])

def hourly(x, valid_marks=9):
    """Trung bình theo giờ của mảng (mốc 5 phút, trạm). Giờ thiếu quá nhiều mốc thì để trống. Giờ 08:00 gồm các mốc 08:00 đến 08:55."""
    y = x.reshape(-1, 12, x.shape[1]); ok = ~np.isnan(y); n = ok.sum(1)
    with np.errstate(invalid='ignore', divide='ignore'):
        return np.where(n >= valid_marks, np.where(ok, y, 0).sum(1) / n, np.nan)

def over(load, cap, high=.8):
    """Trụ-giờ vượt 80%. load: số trụ bận trung bình từng giờ của một trạm."""
    return float(np.nansum(np.clip(load - high * cap, 0, None)))
def cap_add(c, cfg): return int(np.floor(c * cfg['max_add_share'] + 1e-9))

def read_checks(path):
    """Phiếu kiểm tra đã đóng: month, station_id, status. Trả về {tháng: {trạm: kết quả}}."""
    q = pd.read_csv(path, dtype={'month': str}); return {m: dict(zip(g.station_id.astype(int), g.status)) for m, g in q.groupby('month')}

def carry(done, months):
    """Phiếu có lỗi chưa sửa hoặc chưa rõ giữ hiệu lực sang các tháng sau, tới khi có kết quả mới. Trạm bị gắn cờ mà chưa có phiếu thì chỉ tính trong tháng đó."""
    R, cur = {}, {}
    for m in months: cur = {k: v for k, v in cur.items() if v in OPEN} | done.get(m, {}); R[m] = cur
    return R

def doubtful(T):
    """Trạm còn nghi vấn ở cuối tháng: bị gắn cờ mà chưa xác minh, hoặc phiếu chưa xử lý xong. Không được xét thêm trụ, và tháng SAU không được nhận khách (BR-06)."""
    return ((T.label == 'can_kiem_tra') & ~T.verified.isin(['binh_thuong', 'da_sua'])) | T.verified.isin(OPEN)

def eligible(T, cfg, typ=None, busy_days=None):
    """Trạm được xét thêm trụ. busy_days: số ngày bận cao sau khi xét điều phối của một kịch bản (mặc định: chưa điều phối).
    Trạm đã sửa thì tháng có lỗi không được dùng làm bằng chứng nhu cầu. Trạm được xét lại khi một tháng sau đó không còn bị gắn cờ."""
    bd = T.busy_days if busy_days is None else busy_days
    clear = ~T.verified.isin(OPEN + ('da_sua',)) & ((T.label == 'ban_cao_lap_lai') | ((T.label == 'can_kiem_tra') & (T.verified == 'binh_thuong')))
    e = clear & (T.type != 'mixed') & (T.capacity >= cfg['min_piles']) & (T.coverage >= cfg['survey_coverage']) & (bd >= cfg['repeat_days'])
    return e & (T.type == typ) if typ else e

def duoc_xet(nhan, stations, cfg, loai=None):
    """Mã các trạm được xét ở MỘT tháng, theo thứ tự trong stations. nhan: các dòng labels_monthly của tháng đó. loai: 'slow', 'fast', hoặc bỏ trống là cả hai.
    M3 (trạm để học), M4 (trạm nguồn): đưa nhãn tháng TRƯỚC. M5, M6 (trạm nguồn): đưa nhãn tháng lập kế hoạch, M6b giữ nguyên danh sách đó khi đo ở tháng sau."""
    T = stations[['station_id', 'type', 'capacity']].merge(nhan, on='station_id'); return T.station_id[eligible(T, cfg, loai)].astype(int).tolist()

class Wide:
    """Dữ liệu 5 phút dạng rộng: mỗi cột số là một bảng (hàng là thời gian, cột là mã trạm). Dùng thay bảng dài vì đủ trạm là gần 90 triệu dòng.
    w['busy'] là bảng đủ thời gian; w.cut('busy', '2022-12') là một tháng; w.cut('busy', '2022-10', '2022-11') là hai tháng. Ô trống là không có dữ liệu."""
    def __init__(self, **k): self.k = {n: v.astype(float).round(4) if n == 'p_full' else v.astype('float32') for n, v in k.items()}      # p_full giữ số thực đủ dài, vì 0,7 dạng float32 nhỏ hơn 0,7
    def __getitem__(self, n): return self.k[n]
    def cut(self, n, first, last=None): x = self.k[n]; return x[(x.index >= pd.Timestamp(first)) & (x.index < pd.Timestamp(last or first) + pd.offsets.MonthBegin())]
    def long(self, months=None, stations=None):
        R = {}
        for n, x in self.k.items():
            if months is not None: x = x[x.index.strftime('%Y-%m').isin(months)]
            if stations is not None: x = x[[c for c in x if c in set(stations)]]
            R[n] = x.to_numpy().ravel(); i, c = x.index, x.columns
        return pd.DataFrame(dict(time=np.repeat(i, len(c)), station_id=np.tile(np.asarray(c, int), len(i)), **R))
    @classmethod
    def of(cls, df, names, time='time'): return cls(**{n: df.pivot(index=time, columns='station_id', values=n) for n in names})
    def save(self, f): a = next(iter(self.k.values())); np.savez_compressed(f, _t=a.index.values.astype('datetime64[ns]'), _s=a.columns.to_numpy(int), **{n: v.reindex(index=a.index, columns=a.columns).to_numpy() for n, v in self.k.items()})
    @classmethod
    def load(cls, f): z = np.load(f); return cls(**{n: pd.DataFrame(z[n], pd.DatetimeIndex(z['_t']), z['_s']) for n in z.files if n[0] != '_'})
