"""Xuất các bảng chính thức theo data contract cho app: python xuat_bang.py <UrbanEVDataset> <thư mục đệm của run_all.py> <thư mục ra>
Kế hoạch lập từ tháng áp chót của dữ liệu, đánh giá trên tháng cuối. Chạy sau run_all.py."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
import run_all as ra
from evchargeflow import tables as tb, evaluate as ev, diagnose
from evchargeflow.contract import check, check_links
from evchargeflow import data
from evchargeflow.data import month
CFG, out = ra.CFG, Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True); ra.init(); d = ra.d; l, m = ra.pairs()[-1]; K = lambda f: pd.read_csv(ra.OUT / f'{f}.csv', dtype={'gap_hours': str})
t = dict(stations=tb.stations(d, CFG), neighbors=tb.neighbors(d), labels_monthly=K('nhan_theo_thang')[tb.LABEL_COLS], scenarios=ev.scenarios(CFG), stability=K('on_dinh')); S0 = lambda x: x[x.scenario_id.str.match(r'^S\d\d$')]
t['shortlist'], t['allocation'] = S0(K('ds_xet')), S0(K('phan_bo')); t['sim_result'] = tb.sim_result(K('kich_ban')); t['k_curve'], t['alt_radius'], t['actions'] = K('duong_cong_so_tru'), K('ban_kinh').round(4), K('hanh_dong'); F, G = [], []
for x in (l, m):
    P = ra.getp(x)[0]; s = month(x, 1); B = d.busy[s]; S = [k for k in ra.both(ra.LAB[data.MONTHS[data.MONTHS.index(x) - 1]])]; q = np.flatnonzero(data.TIME[s].minute % 15 == 0)
    for k in S:
        p = P[k][q]; w = ~np.isnan(p); F.append(pd.DataFrame(dict(made_at=data.TIME[s][q][w], arrive_at=data.TIME[s][q][w] + pd.Timedelta(minutes=CFG['travel_min']), station_id=d.ids[k], full_now=B[q, k][w] >= d.cap[k], p_full=p[w].round(4), model=f'lightgbm_{x}')))
    G.append(tb.suggestions(d, s, S, P, CFG))
t['forecast'], t['suggestions'] = pd.concat(F, ignore_index=True), pd.concat(G, ignore_index=True)
t['load_after'] = pd.concat([pd.read_csv(Path(ra.CACHE) / f'bang/load_after_{l}_{y}.csv.gz', parse_dates=['time']) for y in ('slow', 'fast')], ignore_index=True)
s = slice(month(ra.pairs()[0][0], 1).start, len(data.TIME)); t['panel_hourly'] = tb.panel_hourly(d, slice(s.start // 12, None))
for n, x in t.items():
    check(n, x); big = len(x) > 50000; x.to_csv(out / f'{n}.csv{".gz" if big else ""}', index=False); print('đạt ', n, len(x))
# kiểm tra chéo trên tháng lập kế hoạch
s = month(l, 1); u = dict(t); ok = lambda c, x: x[pd.to_datetime(x[c]).between(data.TIME[s.start], data.TIME[s.stop - 1])]; u |= dict(panel_5min=tb.panel_5min(d, s), panel_hourly=ok('time', t['panel_hourly']), suggestions=ok('time', t['suggestions']), forecast=ok('made_at', t['forecast'])); u |= {n: t[n][t[n].month == l] for n in ('labels_monthly', 'shortlist', 'allocation', 'stability', 'alt_radius', 'actions')}
e = check_links(u); print('kiểm tra chéo:', e or 'đạt'); z = u['load_after'].groupby(['scenario_id', 'time']).busy_mean.sum().unstack(0); print('lệch tổng tải lớn nhất (trụ)', round(float(z.sub(z['S00'], axis=0).abs().max().max()), 3), 'trên tổng', round(float(z.S00.mean())))
