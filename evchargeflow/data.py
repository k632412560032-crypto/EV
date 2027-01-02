"""M1. Đọc file gốc UrbanEV cấp trạm, đánh dấu mốc lỗi, tính theo giờ. Không lấp ô thiếu."""
import os, glob
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
import numpy as np, pandas as pd
from . import ROOT

TIME, MONTHS = None, None                                          # khung thời gian của dữ liệu đang nạp. Ở module khác luôn viết data.TIME, data.MONTHS

def set_period(start, end):
    """Đặt khung thời gian, mốc 5 phút. load() tự gọi theo ngày đầu và ngày cuối của dữ liệu."""
    global TIME, MONTHS
    TIME = pd.date_range(start, end, freq='5min'); MONTHS = sorted(set(TIME.strftime('%Y-%m')))

def bad_marks(cfg, drop_ranges=True):
    """Mốc cả mạng đột ngột báo kín (data/moc_loi.csv) và các khoảng lỗi ghi trong config (drop_ranges)."""
    b = TIME.isin(pd.to_datetime(pd.read_csv(ROOT / 'data/moc_loi.csv').time))
    for lo, hi in (cfg['drop_ranges'] or []) if drop_ranges else []: b |= (TIME >= lo) & (TIME < hi)
    return b

def clean_charging(busy, charging, tol):
    """Số trụ đang sạc không thể âm hay lớn hơn số trụ bận. Mốc như vậy là bản ghi bất nhất: bỏ khỏi chỉ số sạc, vẫn giữ số trụ bận."""
    with np.errstate(invalid='ignore'): return np.where((charging < -tol) | (charging > busy + tol), np.nan, charging)

def hourly(x, valid_marks=9):
    """Trung bình theo giờ của mảng (mốc 5 phút, trạm). Giờ thiếu quá nhiều mốc thì để trống."""
    y = x.reshape(-1, 12, x.shape[1]); ok = ~np.isnan(y); n = ok.sum(1)
    with np.errstate(invalid='ignore', divide='ignore'):
        return np.where(n >= valid_marks, np.where(ok, y, 0).sum(1) / n, np.nan)

def load(src, cfg, cache, drop_ranges=True):
    """Trả về mọi thứ các module sau cần. Mảng có chiều (thời gian, trạm), trạm theo thứ tự d.ids."""
    R = f'{src}/20220901-20230228_station-raw/'
    info = pd.read_csv(R + 'station_information.csv').set_index('station_id')
    files = {int(os.path.basename(p)[:-4]) for p in glob.glob(R + 'charge_5min/*.csv')}; ids = [int(i) for i in info.index if i in files]
    if len(ids) < len(info): print(f'CẢNH BÁO: có file của {len(ids)}/{len(info)} trạm. Trạm thiếu file không được xét, và trạm ở gần chúng có thể ra "không rõ". Kết quả này chưa phải kết quả chính thức.', flush=True)
    t = pd.read_csv(f'{R}charge_5min/{ids[0]}.csv', usecols=['time']).time; set_period(t.iloc[0], t.iloc[-1]); f = f'{cache}/goc_{len(ids)}_{MONTHS[0]}_{MONTHS[-1]}.npz'
    if not os.path.exists(f):
        def rd(i):
            q = pd.read_csv(f'{R}charge_5min/{i}.csv', usecols=['time', 'busy', 'duration', 'e_price', 's_price'])
            assert len(q) == len(TIME) and pd.Timestamp(q.time.iloc[0]) == TIME[0] and pd.Timestamp(q.time.iloc[-1]) == TIME[-1], i
            return q.busy.values, q.duration.values * 12, (q.e_price + q.s_price).values
        with ThreadPoolExecutor(8) as e: L = list(e.map(rd, ids))
        os.makedirs(cache, exist_ok=True)
        np.savez(f, **{k: np.column_stack([x[n] for x in L]).astype('float32') for n, k in enumerate(('busy', 'charging', 'price'))})
    z = np.load(f); busy, charging, price = z['busy'].astype(float), z['charging'], z['price']
    busy[bad_marks(cfg, drop_ranges)] = np.nan; charging = clean_charging(busy, charging, cfg['charging_tol']).astype('float32'); charging[np.isnan(busy)] = np.nan
    full = info; info = info.loc[ids]; typ = np.where(info.fast_count == 0, 'slow', np.where(info.slow_count == 0, 'fast', 'mixed'))
    D = pd.read_csv(R + 'station_distance.csv', index_col=0); D.index = D.index.astype(int); D.columns = D.columns.astype(int)
    pos = {i: n for n, i in enumerate(ids)}; nb = {}; unloaded = {}
    ftyp = pd.Series(np.where(full.fast_count == 0, 'slow', np.where(full.slow_count == 0, 'fast', 'mixed')), full.index)
    for n, i in enumerate(ids):
        if typ[n] == 'mixed': continue
        r = D.loc[i]; r = r[(r <= cfg['radius_km'] * 1000) & (r.index != i)]; r = r[ftyp.reindex(r.index) == typ[n]].sort_values(kind='stable')
        have = [j for j in r.index if j in pos]; nb[n] = (np.array([pos[j] for j in have], int), r[have].values / 1000); unloaded[n] = r[[j for j in r.index if j not in pos]].values / 1000
    return SimpleNamespace(ids=np.array(ids), pos=pos, cap=info.charge_count.values.astype(float), typ=typ, info=info, busy=busy, charging=charging, price=price,
                           h_busy=hourly(busy, cfg['valid_marks']), h_charge=hourly(charging, cfg['valid_marks']), hours=TIME[::12], nb=nb, unloaded=unloaded)

def month(m, step=12):
    """Lát cắt của một tháng: step=12 cho mảng giờ, step=1 cho mảng 5 phút."""
    t = TIME[::step]; a = t.searchsorted(pd.Timestamp(m)); return slice(a, t.searchsorted(pd.Timestamp(m) + pd.offsets.MonthBegin()))
