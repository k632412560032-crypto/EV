"""M2. Gán một nhãn cho mỗi trạm mỗi tháng (BR-01 đến BR-05) và lập danh sách được xét thêm trụ (BR-11, BR-12)."""
import numpy as np, pandas as pd
from .data import month
from .common import OPEN, read_checks, carry, doubtful

def frozen_hours(busy, cap, high):
    """Chuỗi dài nhất (giờ) mà số trụ bận giữ nguyên một số và từ mức bận cao. Xét trên mốc 5 phút; ô thiếu hoặc mốc lỗi làm ngắt chuỗi."""
    best = np.zeros(busy.shape[1]); run = np.zeros(busy.shape[1]); prev = np.full(busy.shape[1], np.nan)
    for x in busy:
        hi = x >= high * cap - 1e-9                      # ô thiếu cho False nên chuỗi bị ngắt
        run = np.where(hi, np.where(x == prev, run + 1, 1), 0); best = np.maximum(best, run); prev = x
    return best / 12

def any_day(x): return x.reshape(-1, 24, x.shape[1]).any(1).sum(0)

def label_month(d, m, cfg, verified=None):
    """verified: {station_id: 'binh_thuong' | 'da_sua' | 'co_loi' | 'chua_ro'} lấy từ carry(): phiếu của tháng m và phiếu cũ chưa xử lý xong."""
    s, s5 = month(m), month(m, 1); seen = (~np.isnan(d.busy[:s5.start])).any(0); b, q = d.h_busy[s], d.h_charge[s]; verified = verified or {}
    with np.errstate(invalid='ignore', divide='ignore'):
        hi = b >= cfg['high_busy'] * d.cap - 1e-9; low = hi & (q < cfg['low_charge'] * b); ok = ~np.isnan(b); okq = ok & ~np.isnan(q); n = ok.sum(0)
        T = pd.DataFrame(dict(month=m, station_id=d.ids, type=d.typ, capacity=d.cap.astype(int), coverage=ok.mean(0), busy_rate=np.nansum(b, 0) / np.maximum(n, 1) / d.cap,
             charge_ratio=np.where(okq, q, 0).sum(0) / np.where((bq := np.where(okq, b, 0).sum(0)) > 0, bq, np.nan), busy_days=any_day(hi), busy_hours=hi.sum(0), low_charge_days=any_day(low),
             longest_frozen_h=frozen_hours(d.busy[s5], d.cap, cfg['high_busy']), idle_busy_ph=np.nansum(np.clip(b - q, 0, None), 0)))
    byh = ok.reshape(-1, 24, ok.shape[1]).mean(0); T['gap_hours'] = [' '.join(str(h) for h in np.flatnonzero(byh[:, k] < cfg['hour_gap'])) for k in range(len(T))]
    lab, grp, why, ver = [], [], [], []
    for n, r in enumerate(T.itertuples()):
        few, froz = r.low_charge_days >= cfg['repeat_days'], r.longest_frozen_h >= cfg['frozen_h']; g = None
        if r.coverage < cfg['min_coverage']: L, w = ('mat_tin_hieu', f'chỉ có {r.coverage:.0%} số giờ có dữ liệu') if seen[n] else ('chua_du_lich_su', f'chỉ có {r.coverage:.0%} số giờ có dữ liệu, trước tháng này chưa từng có dữ liệu')
        elif few or froz:
            L = 'can_kiem_tra'; g = 'gan_nhu_khong_sac' if r.charge_ratio < cfg['almost_none'] else 'van_co_sac'
            w = '; '.join(x for x in (few and f'{r.low_charge_days} ngày bận cao mà ít sạc', froz and f'số trụ bận giữ nguyên {r.longest_frozen_h:.0f} giờ liền') if x)
        elif r.busy_days >= cfg['repeat_days']: L, w = 'ban_cao_lap_lai', f'{r.busy_days} ngày bận cao'
        elif r.busy_days: L, w = 'theo_doi', f'{r.busy_days} ngày bận cao, chưa lặp lại'
        else: L, w = 'binh_thuong', 'không có giờ nào bận cao'
        lab.append(L); grp.append(g); why.append(w); ver.append(verified.get(r.station_id, 'chua_xac_minh' if L == 'can_kiem_tra' else 'chua_can'))
    T['label'], T['check_group'], T['reason'], T['verified'] = lab, grp, why, ver
    return T

def eligible(T, cfg, typ=None, busy_days=None):
    """Trạm được xét thêm trụ. busy_days: số ngày bận cao sau khi xét điều phối của một kịch bản (mặc định: chưa điều phối).
    Trạm đã sửa thì tháng có lỗi không được dùng làm bằng chứng nhu cầu. Trạm được xét lại khi một tháng sau đó không còn bị gắn cờ."""
    bd = T.busy_days if busy_days is None else busy_days
    clear = ~T.verified.isin(OPEN + ('da_sua',)) & ((T.label == 'ban_cao_lap_lai') | ((T.label == 'can_kiem_tra') & (T.verified == 'binh_thuong')))
    e = clear & (T.type != 'mixed') & (T.capacity >= cfg['min_piles']) & (T.coverage >= cfg['survey_coverage']) & (bd >= cfg['repeat_days'])
    return e & (T.type == typ) if typ else e

def block(d, LAB):
    """BR-06: trong tháng m, bỏ trạm còn nghi vấn theo nhãn của tháng TRƯỚC khỏi danh sách trạm nhận. Không dùng nhãn của chính tháng m vì lúc gợi ý chưa có."""
    M = list(LAB); d.near_by_month = {}
    for l, m in zip(M, M[1:]):
        bad = np.flatnonzero(doubtful(LAB[l]).values); d.near_by_month[m] = {i: (j[k], q[k]) for i, (j, q) in d.nb.items() for k in [~np.isin(j, bad)]}
    return d

def funnel(LAB, cfg):
    """Số trạm còn lại sau từng bước lọc, theo tháng (đặc tả mục 2.1)."""
    R = []
    for m, T in LAB.items():
        one = T.type != 'mixed'; big = one & (T.capacity >= cfg['min_piles']); cov = big & (T.coverage >= cfg['survey_coverage']); busy = cov & (T.busy_days >= cfg['repeat_days']); ok = eligible(T, cfg)
        for n, (name, e) in enumerate((('co_file_du_lieu', T.type == T.type), ('mot_loai_tru', one), ('tu_5_tru', big), ('do_phu_tu_90', cov), ('tu_8_ngay_ban_cao', busy), ('khong_con_nghi_van', ok))): R.append(dict(month=m, step=n, name=name, stations=int(e.sum()), slow=int((e & (T.type == 'slow')).sum()), fast=int((e & (T.type == 'fast')).sum())))
    return pd.DataFrame(R)
