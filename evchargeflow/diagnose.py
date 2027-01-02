"""M2. Gán một nhãn cho mỗi trạm mỗi tháng (BR-01 đến BR-05) và lập danh sách được xét thêm trụ (BR-11, BR-12)."""
import numpy as np, pandas as pd
from .data import month, TIME

def frozen_hours(busy, cap, high):
    """Chuỗi dài nhất (giờ) mà số trụ bận giữ nguyên một số và từ mức bận cao. Xét trên mốc 5 phút; ô thiếu hoặc mốc lỗi làm ngắt chuỗi."""
    best = np.zeros(busy.shape[1]); run = np.zeros(busy.shape[1]); prev = np.full(busy.shape[1], np.nan)
    for x in busy:
        hi = x >= high * cap - 1e-9                      # ô thiếu cho False nên chuỗi bị ngắt
        run = np.where(hi, np.where(x == prev, run + 1, 1), 0); best = np.maximum(best, run); prev = x
    return best / 12

def any_day(x): return x.reshape(-1, 24, x.shape[1]).any(1).sum(0)

def label_month(d, m, cfg, verified=None):
    """verified: {station_id: 'binh_thuong' | 'da_sua' | 'co_loi' | 'chua_ro'} lấy từ phiếu kiểm tra đã đóng."""
    s, s5 = month(m), month(m, 1); b, q = d.h_busy[s], d.h_charge[s]; verified = verified or {}
    with np.errstate(invalid='ignore', divide='ignore'):
        hi = b >= cfg['high_busy'] * d.cap - 1e-9; low = hi & (q < cfg['low_charge'] * b); ok = ~np.isnan(b); n = ok.sum(0)
        T = pd.DataFrame(dict(month=m, station_id=d.ids, type=d.typ, capacity=d.cap.astype(int), coverage=ok.mean(0), busy_rate=np.nansum(b, 0) / np.maximum(n, 1) / d.cap,
             charge_ratio=np.nansum(np.where(ok, q, 0), 0) / np.where(np.nansum(b, 0) > 0, np.nansum(b, 0), np.nan), busy_days=any_day(hi), busy_hours=hi.sum(0), low_charge_days=any_day(low),
             longest_frozen_h=frozen_hours(d.busy[s5], d.cap, cfg['high_busy']), idle_busy_ph=np.nansum(np.clip(b - q, 0, None), 0)))
    byh = ok.reshape(-1, 24, ok.shape[1]).mean(0); T['gap_hours'] = [' '.join(str(h) for h in np.flatnonzero(byh[:, k] < cfg['hour_gap'])) for k in range(len(T))]
    lab, grp, why, ver = [], [], [], []
    for r in T.itertuples():
        few, froz = r.low_charge_days >= cfg['repeat_days'], r.longest_frozen_h >= cfg['frozen_h']; g = None
        if r.coverage < cfg['min_coverage']: L, w = 'mat_tin_hieu', f'chỉ có {r.coverage:.0%} số giờ có dữ liệu'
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
    """Trạm được xét thêm trụ. busy_days: số ngày bận cao sau khi xét điều phối của một kịch bản (mặc định: chưa điều phối)."""
    bd = T.busy_days if busy_days is None else busy_days
    clear = (T.label == 'ban_cao_lap_lai') | ((T.label == 'can_kiem_tra') & T.verified.isin(['binh_thuong', 'da_sua']))
    e = clear & (T.type != 'mixed') & (T.capacity >= cfg['min_piles']) & (T.coverage >= cfg['survey_coverage']) & (bd >= cfg['repeat_days'])
    return e & (T.type == typ) if typ else e
