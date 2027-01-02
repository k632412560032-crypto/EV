"""M3. Một model LightGBM chung: khi khách đến sau 30 phút, trạm có kín không?"""
import numpy as np, pandas as pd, lightgbm as lgb
from . import data
from .data import month

def features(d, st, L, a=0, b=None):
    """Mọi biến chỉ dùng dữ liệu tới lúc dự báo. Tính trên các mốc a đến b. Trả về dict mảng (thời gian, trạm)."""
    T = data.TIME[a:b]; X = pd.DataFrame(d.busy[a:b][:, st]); C = d.cap[st]; r = X / C; f = (X >= C).where(X.notna()).astype(float); z = f.fillna(0).values; run = np.zeros_like(z)
    for k in range(1, len(z)): run[k] = (run[k - 1] + 1) * z[k]
    F = dict(r=r, free=C - X, d15=r - r.shift(3), d30=r - r.shift(6), d60=r - r.shift(12), hr=r.rolling(12, min_periods=6).mean(), fd=f.shift(288 - L), fw=f.shift(2016 - L),
             rd=r.shift(288 - L), rw=r.shift(2016 - L), f7=f.rolling(2016, min_periods=500).mean(), run=pd.DataFrame(run * 5), now=f)
    F = {k: v.values.astype('float32') for k, v in F.items()}; n = len(st); one = np.ones(n)
    F |= dict(h=np.outer(T.hour, one), wd=np.outer(T.weekday, one), cap=np.broadcast_to(C, X.shape), fast=np.broadcast_to((d.typ[st] == 'fast').astype(float), X.shape))
    return F, f.shift(-L).values

def fit_predict(d, m, train_st, pred_st, cfg):
    """Học 2 tháng trước tháng m trên train_st, dự báo cả tháng m cho pred_st. Trả về (xác suất kín, số phút đã kín), chiều (mốc 5 phút, trạm)."""
    L = cfg['travel_min'] // 5; M = pd.Timestamp(m); train_st, pred_st = np.asarray(train_st), np.asarray(pred_st); s = month(m, 1); back = 2016 + 12      # cần lùi 1 tuần để có biến tuần trước
    a = data.TIME.searchsorted(M - pd.DateOffset(months=2)); a0 = max(0, a - back); F, y = features(d, train_st, L, a0, s.start)       # y của 30 phút cuối bị bỏ nên không chạm vào tháng m
    t = np.arange(a0, s.start); tr = (t >= a) & (t < s.start - L) & (data.TIME[t].minute % 15 == 0); A = pd.DataFrame({k: v[tr].ravel() for k, v in F.items()}); y = y[tr].ravel(); ok = ~np.isnan(y) & A.now.notna().values
    md = lgb.LGBMClassifier(n_estimators=200, num_leaves=15, learning_rate=.05, min_child_samples=100, n_jobs=2, verbose=-1, random_state=0, deterministic=True, force_row_wise=True).fit(A[ok], y[ok]); del F, A
    b0 = s.start - back - 288 * 60 if s.start > back + 288 * 60 else 0; k0 = s.start - b0; Ps, Rs = [], []      # lùi thêm 60 ngày để đếm số phút đã kín
    for st in np.array_split(pred_st, len(pred_st) // 150 + 1):                # chia nhóm trạm cho đỡ tốn bộ nhớ, không đổi kết quả
        G, _ = features(d, st, L, b0, s.stop); B = pd.DataFrame({k: v[k0:].ravel() for k, v in G.items()}); p = md.predict_proba(B)[:, 1]; p[B.now.isna()] = np.nan; Ps.append(p.reshape(-1, len(st))); Rs.append(G['run'][k0:])
    return np.hstack(Ps), np.hstack(Rs)
