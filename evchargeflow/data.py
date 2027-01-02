"""M1. Đọc file gốc UrbanEV cấp trạm, đánh dấu mốc lỗi, tính theo giờ. Không lấp ô thiếu."""
import os
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
import numpy as np, pandas as pd
from . import ROOT

TIME = pd.date_range('2022-09-01', '2023-02-28 23:55', freq='5min')
MONTHS = ['2022-09', '2022-10', '2022-11', '2022-12', '2023-01', '2023-02']

def bad_marks(drop_0912=True):
    """Mốc cả mạng đột ngột báo kín (data/moc_loi.csv) và 9h30-14h ngày 09/12/2022."""
    b = TIME.isin(pd.to_datetime(pd.read_csv(ROOT / 'data/moc_loi.csv').time))
    return b | ((TIME >= '2022-12-09 09:30') & (TIME < '2022-12-09 14:00')) if drop_0912 else b

def hourly(x, valid_marks=9):
    """Trung bình theo giờ của mảng (mốc 5 phút, trạm). Giờ thiếu quá nhiều mốc thì để trống."""
    y = x.reshape(-1, 12, x.shape[1]); ok = ~np.isnan(y); n = ok.sum(1)
    with np.errstate(invalid='ignore', divide='ignore'):
        return np.where(n >= valid_marks, np.where(ok, y, 0).sum(1) / n, np.nan)

def load(src, cfg, cache, drop_0912=True):
    """Trả về mọi thứ các module sau cần. Mảng có chiều (thời gian, trạm), trạm theo thứ tự d.ids."""
    R = f'{src}/20220901-20230228_station-raw/'
    info = pd.read_csv(R + 'station_information.csv').set_index('station_id')
    ids = [int(i) for i in pd.read_csv(ROOT / 'data/tram_da_nap.csv').station_id if i in info.index]
    f = f'{cache}/goc.npz'
    if not os.path.exists(f):
        def rd(i):
            q = pd.read_csv(f'{R}charge_5min/{i}.csv', usecols=['time', 'busy', 'duration', 'e_price', 's_price'])
            assert len(q) == len(TIME) and pd.Timestamp(q.time.iloc[0]) == TIME[0] and pd.Timestamp(q.time.iloc[-1]) == TIME[-1], i
            return q.busy.values, q.duration.clip(lower=0).values * 12, (q.e_price + q.s_price).values
        with ThreadPoolExecutor(8) as e: L = list(e.map(rd, ids))
        os.makedirs(cache, exist_ok=True)
        np.savez(f, **{k: np.column_stack([x[n] for x in L]).astype('float32') for n, k in enumerate(('busy', 'charging', 'price'))})
    z = np.load(f); busy, charging, price = z['busy'].astype(float), z['charging'], z['price']
    bad = bad_marks(drop_0912); busy[bad] = np.nan; charging[np.isnan(busy)] = np.nan
    info = info.loc[ids]; typ = np.where(info.fast_count == 0, 'slow', np.where(info.slow_count == 0, 'fast', 'mixed'))
    D = pd.read_csv(R + 'station_distance.csv', index_col=0); D.index = D.index.astype(int); D.columns = D.columns.astype(int)
    full = pd.read_csv(R + 'station_information.csv').set_index('station_id'); pos = {i: n for n, i in enumerate(ids)}; nb = {}; unloaded = {}
    ftyp = pd.Series(np.where(full.fast_count == 0, 'slow', np.where(full.slow_count == 0, 'fast', 'mixed')), full.index)
    for n, i in enumerate(ids):
        if typ[n] == 'mixed': continue
        r = D.loc[i]; r = r[(r <= cfg['radius_km'] * 1000) & (r.index != i)]; r = r[ftyp.reindex(r.index) == typ[n]].sort_values(kind='stable')
        have = [j for j in r.index if j in pos]; nb[n] = (np.array([pos[j] for j in have], int), r[have].values / 1000); unloaded[n] = len(r) - len(have)
    return SimpleNamespace(ids=np.array(ids), pos=pos, cap=info.charge_count.values.astype(float), typ=typ, info=info, busy=busy, charging=charging, price=price,
                           h_busy=hourly(busy, cfg['valid_marks']), h_charge=hourly(charging, cfg['valid_marks']), hours=TIME[::12], nb=nb, unloaded=unloaded)

def month(m, step=12):
    """Lát cắt của một tháng: step=12 cho mảng giờ, step=1 cho mảng 5 phút."""
    t = TIME[::step]; a = t.searchsorted(pd.Timestamp(m)); return slice(a, t.searchsorted(pd.Timestamp(m) + pd.offsets.MonthBegin()))
