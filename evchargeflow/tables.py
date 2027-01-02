"""Đổi kết quả của các module sang các bảng chung."""
import numpy as np, pandas as pd
from . import data
from .data import month
from .optimize import cap_add
from .suggest import decide_action, recommend_station, Quota

LABEL_COLS = ['month', 'station_id', 'label', 'check_group', 'verified', 'coverage', 'gap_hours', 'busy_rate', 'charge_ratio', 'busy_days', 'busy_hours', 'low_charge_days', 'longest_frozen_h', 'idle_busy_ph', 'reason']
def stations(d, cfg): return pd.DataFrame(dict(station_id=d.ids, capacity=d.cap.astype(int), type=d.typ, lat=d.info.latitude.values, lon=d.info.longitude.values, cap_add=[cap_add(c, cfg) for c in d.cap]))
def neighbors(d): return pd.DataFrame([(d.ids[i], d.ids[j], round(k, 3)) for i, (J, Q) in d.nb.items() for j, k in zip(J, Q)], columns=['station_id', 'neighbor_id', 'km'])
def panel_5min(d, s):
    n = len(d.ids); b = d.busy[s]; return pd.DataFrame(dict(time=np.repeat(data.TIME[s], n), station_id=np.tile(d.ids, len(b)), busy=b.ravel(), charging=d.charging[s].ravel().round(3), price=np.where(np.isnan(b), np.nan, d.price[s]).ravel().round(3), valid=~np.isnan(b).ravel()))
def panel_hourly(d, s):
    n = len(d.ids); b, q = d.h_busy[s], d.h_charge[s]
    with np.errstate(invalid='ignore', divide='ignore'): r = np.where(b > 0, q / b, np.nan)
    return pd.DataFrame(dict(time=np.repeat(d.hours[s], n), station_id=np.tile(d.ids, len(b)), busy_mean=b.ravel(), charging_mean=q.ravel(), busy_rate=(b / d.cap).ravel(), charge_ratio=r.ravel(), valid=~np.isnan(b).ravel())).round({c: 5 for c in ('busy_mean', 'charging_mean', 'busy_rate', 'charge_ratio')})
def suggestions(d, s, src, P, cfg, policies=('R1', 'R2')):
    """Mỗi 15 phút, mỗi trạm nguồn có một khách hỏi. Cùng một hạn mức cho mọi trạm nguồn trong một chính sách."""
    R = []; B, pr = d.busy[s], d.price[s]; L = cfg['travel_min'] // 5
    for pol in policies:
        Q = Quota(len(d.cap), L)
        for u in np.flatnonzero(data.TIME[s].minute % 15 == 0):
            Q.tick(u)
            for i in src:
                if np.isnan(B[u, i]): continue
                act = decide_action(B[u, i] >= d.cap[i] - 1e-9, np.nan if pol == 'R1' else P[i][u], cfg); j, st, km = -1, 'not_required', np.nan
                if act != 'binh_thuong':
                    j, st, km = recommend_station(i, B[u], pr[u], Q.held, d.cap, d.nb[i], cfg, d.unloaded[i])
                    if j >= 0: Q.take(u, j)
                R.append((data.TIME[s][u], d.ids[i], pol, act, st, d.ids[j] if j >= 0 else None, round(km, 3) if j >= 0 else None, round(pr[u, j] - pr[u, i], 3) if j >= 0 else None))
    return pd.DataFrame(R, columns=['time', 'station_id', 'policy', 'action', 'receiver_status', 'receiver_id', 'km', 'price_diff']).astype({'receiver_id': 'Int64'})
def load_after(la, d, l, keep):
    s = month(l); return pd.concat([pd.DataFrame(dict(scenario_id=i, time=np.repeat(d.hours[s], len(keep)), station_id=np.tile(d.ids[keep], len(h)), busy_mean=h[:, keep].ravel().round(4))) for i, h in la if i[0] == 'S'], ignore_index=True)
METRIC = {'cut': 'giam_tru_gio_vuot_80_pct', 'net': 'giam_rong_tru_gio_vuot_80_pct'}          # net: đã trừ quá tải mới phát sinh ở trạm nhận
def sim_result(res):
    """P0 và P1 không thêm trụ nên ghi một lần với k_total = 0. P2 và P3 có một dòng cho mỗi K."""
    r = res[res.scenario_id.str.match(r'^S\d\d$')].assign(P0_cut_pct=0., P0_net_pct=0.); x = r.melt(['plan_month', 'eval_month', 'type', 'scenario_id', 'k'], [f'P{n}_{v}_pct' for n in range(4) for v in METRIC]); x['plan'] = x.variable.str[:2]; x['metric'] = x.variable.str[3:6].map(METRIC)
    x['k_total'] = np.where(x.plan.isin(['P0', 'P1']), 0, x.k); c = ['plan_month', 'eval_month', 'type', 'scenario_id', 'plan', 'k_total', 'metric', 'value', 'evidence']; return x.assign(evidence='mo_phong')[c].drop_duplicates(c[:-2], ignore_index=True)
def k_curve(rounds): return pd.DataFrame(rounds).rename(columns={'k': 'k_total'})[['plan_month', 'eval_month', 'type', 'k_total', 'method', 'cut', 'cut_pct']].assign(evidence='mo_phong')
