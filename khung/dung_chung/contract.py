"""Định dạng bảng chung (data contract), kiểm tra từng bảng và kiểm tra chéo giữa các bảng.
Trong code: from evchargeflow.contract import check; check('forecast', df)
Cả thư mục:  python -m evchargeflow.contract mau"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
from . import load_config
from .common import CODES, over, scenarios, doubtful

LABELS = {'mat_tin_hieu', 'chua_du_lich_su', 'can_kiem_tra', 'ban_cao_lap_lai', 'theo_doi', 'binh_thuong'}
VERIFIED = {'chua_can', 'chua_xac_minh', 'binh_thuong', 'da_sua', 'co_loi', 'chua_ro'}
ACTIONS = {'binh_thuong', 'hien_nguy_co', 'khuyen_doi', 'co_the_co_cho'}
STATUS = {'available', 'unavailable', 'unknown', 'not_required'}
POLICIES = {'R0', 'R1', 'R2', 'R3'}          # R2 = chính sách của app
METHODS = {'ban_nhat', 'hay_ban_nhat', 'toi_uu'}
TYPES = {'fast', 'slow', 'mixed'}
METRICS = {'giam_tru_gio_vuot_80_pct', 'giam_rong_tru_gio_vuot_80_pct', 'luot_ung_vien'}      # hai mức giảm là %, từ 0 đến 100. luot_ung_vien là số lượt
# cột: (kiểu, nhỏ nhất, lớn nhất, được trống)
T, I, F, S, B = 'time', 'int', 'float', 'text', 'bool'
ID, MON, TYP, TIM = (I, 0, None, 0), (S, 0, 0, 0), (TYPES, 0, 0, 0), (T, 0, 0, 0)
SCHEMA = {
    'stations': (['station_id'], dict(station_id=ID, capacity=(I, 1, None, 0), type=TYP, lat=(F, -90, 90, 0), lon=(F, -180, 180, 0), cap_add=(I, 0, None, 0))),
    'neighbors': (['station_id', 'neighbor_id'], dict(station_id=ID, neighbor_id=ID, km=(F, 0, 3, 0))),
    'panel_5min': (['time', 'station_id'], dict(time=TIM, station_id=ID, busy=(F, 0, None, 1), charging=(F, 0, None, 1), price=(F, 0, None, 1), valid=(B, 0, 0, 0))),
    'panel_hourly': (['time', 'station_id'], dict(time=TIM, station_id=ID, busy_mean=(F, 0, None, 1), charging_mean=(F, 0, None, 1), busy_rate=(F, 0, None, 1), charge_ratio=(F, 0, None, 1), valid=(B, 0, 0, 0))),
    'labels_monthly': (['month', 'station_id'], dict(month=MON, station_id=ID, label=(LABELS, 0, 0, 0), check_group=({'gan_nhu_khong_sac', 'van_co_sac'}, 0, 0, 1), verified=(VERIFIED, 0, 0, 0), coverage=(F, 0, 1, 0), gap_hours=(S, 0, 0, 1),
                       busy_rate=(F, 0, None, 0), charge_ratio=(F, 0, None, 1), busy_days=(I, 0, 31, 0), busy_hours=(I, 0, 744, 0), low_charge_days=(I, 0, 31, 0), longest_frozen_h=(F, 0, None, 0), idle_busy_ph=(F, 0, None, 0), reason=MON)),
    'forecast': (['made_at', 'station_id'], dict(made_at=TIM, arrive_at=TIM, station_id=ID, full_now=(B, 0, 0, 0), p_full=(F, 0, 1, 0), model=MON)),
    'suggestions': (['time', 'station_id', 'policy'], dict(time=TIM, station_id=ID, policy=(POLICIES, 0, 0, 0), action=(ACTIONS, 0, 0, 0), receiver_status=(STATUS, 0, 0, 0), receiver_id=(I, 0, None, 1), km=(F, 0, 3, 1), price_diff=(F, None, None, 1), receiver_free=(I, 0, None, 1))),
    'scenarios': (['scenario_id'], dict(scenario_id=MON, policy=(POLICIES, 0, 0, 0), accept_rate=(F, 0, 1, 0), stay_level=({'khong', 'ngan', 'vua', 'dai'}, 0, 0, 0), stay_h_slow=(F, 0, None, 0), stay_h_fast=(F, 0, None, 0))),
    'load_after': (['scenario_id', 'time', 'station_id'], dict(scenario_id=MON, time=TIM, station_id=ID, busy_mean=(F, 0, None, 1))),
    'shortlist': (['month', 'scenario_id', 'station_id'], dict(month=MON, scenario_id=MON, station_id=ID, type=TYP, eligible=(B, 0, 0, 0), busy_days_after=(I, 0, 31, 0), reason=MON)),
    'allocation': (['month', 'scenario_id', 'k_total', 'method', 'station_id'], dict(month=MON, scenario_id=MON, type=TYP, k_total=(I, 0, None, 0), method=(METHODS, 0, 0, 0), station_id=ID, x_add=(I, 1, None, 0))),
    'stability': (['month', 'station_id'], dict(month=MON, station_id=ID, type=TYP, k_total=(I, 0, None, 0), times_selected=(I, 0, None, 0), n_scenarios=(I, 1, None, 0), group=({'uu_tien_khao_sat', 'phu_thuoc_kich_ban', 'chua_uu_tien'}, 0, 0, 0))),
    'sim_result': (['eval_month', 'type', 'scenario_id', 'plan', 'k_total', 'metric'], dict(plan_month=MON, eval_month=MON, type=TYP, scenario_id=MON, plan=({'P0', 'P1', 'P2', 'P3'}, 0, 0, 0), k_total=(I, 0, None, 0), metric=(METRICS, 0, 0, 0), value=(F, None, None, 0), evidence=({'mo_phong', 'lich_su'}, 0, 0, 0))),
    'k_curve': (['eval_month', 'type', 'k_total', 'method'], dict(plan_month=MON, eval_month=MON, type=TYP, k_total=(I, 0, None, 0), method=(METHODS, 0, 0, 0), cut=(F, None, None, 0), cut_pct=(F, None, None, 0), evidence=({'mo_phong'}, 0, 0, 0))),
    'alt_radius': (['month', 'station_id', 'radius_km'], dict(month=MON, station_id=ID, radius_km=(F, 0, None, 0), n_full=(I, 1, None, 0), rate_any=(F, 0, 1, 0), rate_not_dearer=(F, 0, 1, 0), rate_unknown=(F, 0, 1, 0))),
    'chon_nguong': (['month', 'goal'], dict(month=MON, type=TYP, goal=(F, 0, 1, 0), in_use=(B, 0, 0, 0), p_advise=(F, 0, 1, 0), minutes_full=(F, 0, None, 0), full_times=(I, 0, None, 0), right_total=(I, 0, None, 0))),
    'loi_khuyen': (['month', 'type', 'scope', 'rule', 'threshold'], dict(month=MON, type=TYP, role=({'chon_nguong', 'danh_gia'}, 0, 0, 0), scope=({'tram_xet_mo_rong', 'tram_theo_doi'}, 0, 0, 0), rule=({'R1_cu_kin_la_khuyen', 'Forecasting', 'Kin_cang_lau'}, 0, 0, 0), threshold=(F, 0, None, 1), advised=(I, 0, None, 0), right=(I, 0, None, 0), excess=(I, 0, None, 0), precision_pct=(F, 0, 100, 1), keep_right_pct=(F, 0, 100, 1), cut_excess_pct=(F, 0, 100, 1),
                    success_pct=(F, 0, 100, 1), b_full_times=(I, 0, None, 0), b_unknown=(I, 0, None, 0), right_total=(I, 0, None, 0), excess_total=(I, 0, None, 0), no_forecast=(I, 0, None, 0))),
    'nhieu_khach': (['month', 'guests_per_station', 'method'], dict(month=MON, guests_per_station=(I, 1, None, 0), method=({'gan_nhat', 'xep_hang_khong_tru', 'xep_hang_co_tru', 'toi_uu'}, 0, 0, 0), asked=(I, 0, None, 0), has_receiver_pct=(F, 0, 100, 0), arrive_with_space_pct=(F, 0, 100, 0), receiver_below80_pct=(F, 0, 100, 0), pricier_pct=(F, 0, 100, 0))),
    'actions': (['month', 'station_id', 'group', 'code'], dict(month=MON, station_id=ID, type=TYP, group=({'giup_khach', 'kiem_tra', 'dai_han'}, 0, 0, 0), code=(set(CODES), 0, 0, 0), problem=MON, evidence=MON, action=MON, verify_first=MON, k_total=(I, 0, None, 1),
                x_add_min=(I, 1, None, 1), x_add_max=(I, 1, None, 1), selected_prev=({'co', 'khong', 'chua_co_ky_truoc'}, 0, 0, 1))),
}

def check(name, df):
    """Dừng và nói rõ lỗi nếu bảng sai định dạng. Đúng thì trả lại df."""
    key, cols = SCHEMA[name]; err = []
    if miss := [c for c in cols if c not in df]: raise ValueError(f'{name}: thiếu cột {miss}')
    if extra := [c for c in df if c not in cols]: err.append(f'cột lạ {extra}')
    if df.duplicated(key).any(): err.append(f'trùng khóa {key}')
    for c, (kind, lo, hi, null) in cols.items():
        v = df[c].dropna()
        if not null and len(v) < len(df): err.append(f'{c} có ô trống')
        if isinstance(kind, set):
            if bad := set(v) - kind: err.append(f'{c} có giá trị lạ {bad}')
        elif kind == T:
            if pd.to_datetime(v, errors='coerce').isna().any(): err.append(f'{c} không phải thời gian')
        elif kind == B:
            if not pd.api.types.is_bool_dtype(v): err.append(f'{c} phải là True/False')
        elif kind in (I, F):
            if not pd.api.types.is_numeric_dtype(v): err.append(f'{c} phải là số'); continue
            if kind == I and (v % 1 != 0).any(): err.append(f'{c} phải là số nguyên')
            if lo is not None and (v < lo).any(): err.append(f'{c} nhỏ hơn {lo}')
            if hi is not None and (v > hi).any(): err.append(f'{c} lớn hơn {hi}')
    if name == 'forecast' and not (pd.to_datetime(df.made_at) < pd.to_datetime(df.arrive_at)).all(): err.append('made_at phải trước arrive_at')
    if err: raise ValueError(f'{name}: ' + '; '.join(err))
    return df

def check_links(t, cfg=None):
    """Kiểm tra chéo. t: {tên bảng: DataFrame}. Trả về danh sách lỗi, rỗng là đạt."""
    cfg = cfg or load_config(); e = []; t = {n: x.assign(**{c: pd.to_datetime(x[c]) for c in ('time', 'made_at', 'arrive_at') if c in x}) for n, x in t.items()}; st = t['stations'].set_index('station_id'); cap, high = st.capacity, cfg['high_busy']
    def bad(ok, msg):
        if not ok: e.append(msg)
    n = t['neighbors']; bad((n.station_id.map(st.type).values == n.neighbor_id.map(st.type).values).all(), 'neighbors: có cặp khác loại sạc')
    p = t['panel_5min'].assign(hour=lambda x: pd.to_datetime(x.time).dt.floor('h')); g = p[p.valid].groupby(['hour', 'station_id']).busy.agg(['mean', 'count']); g = g[g['count'] >= cfg['valid_marks']]['mean']
    h = t['panel_hourly'].assign(time=lambda x: pd.to_datetime(x.time)); hv = h[h.valid].set_index(['time', 'station_id']).busy_mean; bad(len(g) == len(hv) and np.allclose(g.sort_index(), hv.sort_index(), atol=1e-3), 'panel_hourly: không khớp panel_5min')
    L = t['labels_monthly']; hi = h[h.valid & (h.busy_rate >= high - 1e-9)]; bd = hi.groupby([hi.time.dt.strftime('%Y-%m'), 'station_id']).time.apply(lambda x: x.dt.date.nunique()).to_dict()
    w = [int(r.station_id) for r in L.itertuples() if bd.get((r.month, r.station_id), 0) != r.busy_days]; bad(not w, f'labels_monthly: busy_days không khớp panel_hourly ở trạm {w}')
    s = t['suggestions']; has = s.receiver_id.notna(); bad((has == (s.receiver_status == 'available')).all() and (has == s.km.notna()).all() and (has == s.receiver_free.notna()).all(), 'suggestions: receiver_id, km, receiver_free và receiver_status không khớp nhau')
    bad(((s.action == 'binh_thuong') == (s.receiver_status == 'not_required')).all(), 'suggestions: trạm bình thường phải là not_required, và ngược lại')
    b = p.set_index(['time', 'station_id']).busy; q = s[has].groupby(['policy', 'time', 'receiver_id']).size()
    w = [(x[1], int(x[2])) for x, v in q.items() if not b[(x[1], int(x[2]))] + v <= cfg['receiver_cap'] * cap[int(x[2])] + 1e-9]; bad(not w, f'suggestions: {len(w)} lần vượt hạn mức trạm nhận, ví dụ {w[:1]}')
    f = t['forecast'].set_index(['made_at', 'station_id']).p_full; r2 = s[(s.policy == 'R2') & s.action.isin(['khuyen_doi', 'co_the_co_cho'])]; pf = np.array([f.get((r.time, r.station_id), np.nan) for r in r2.itertuples()]); bad(((pf >= cfg['p_advise']) == (r2.action == 'khuyen_doi').values).all(), 'suggestions: hành động không khớp ngưỡng dự báo')
    la = t['load_after']; g = la.groupby(['scenario_id', 'time']).busy_mean; z = g.sum().unstack(0); dz = z.sub(z['S00'], axis=0)
    n5 = p[p.valid & p.station_id.isin(la.station_id)].groupby(['hour', 'station_id']).size().unstack().reindex(columns=la.station_id.unique()); part = ((n5 < 12) | n5.isna()).any(axis=1).reindex(pd.to_datetime(dz.index), fill_value=True).values
    # mốc 5 phút luôn bảo toàn tải. Trung bình giờ chỉ lệch khi trong giờ đó có trạm thiếu vài mốc (chia cho số mốc khác nhau): chấp nhận tổng lệch tới 1% tải đã chuyển
    v = la.pivot_table(index=['time', 'station_id'], columns='scenario_id', values='busy_mean'); moved = v.rsub(v['S00'], axis=0).clip(lower=0).sum()
    bad((dz[~part].abs() < .02).all().all() and (dz.where(dz.abs() > .02).abs().sum() <= .01 * moved + .02).all(), 'load_after: tổng tải sau khi chuyển khác trước khi chuyển')
    A, sl, k = t['allocation'], t['shortlist'], ['month', 'scenario_id', 'station_id']; j = A.merge(sl[k + ['eligible']], on=k, how='left'); bad(j.eligible.eq(True).all(), 'allocation: có trạm không đủ điều kiện')
    bad((A.groupby(['month', 'type', 'scenario_id', 'method', 'k_total']).x_add.sum().reset_index().eval('x_add <= k_total')).all(), 'allocation: tổng trụ vượt K'); bad((A.x_add <= A.station_id.map(st.cap_add)).all(), 'allocation: có trạm vượt trần')
    j = sl[sl.eligible].merge(L, on=['month', 'station_id']); bad(((j.label.eq('ban_cao_lap_lai') | j.verified.eq('binh_thuong')) & ~j.verified.isin(['co_loi', 'chua_ro', 'da_sua'])).all() and (j.coverage >= cfg['survey_coverage']).all(), 'shortlist: có trạm chưa xác minh hoặc thiếu dữ liệu'); bad((sl.eligible <= (sl.busy_days_after >= cfg['repeat_days'])).all(), 'shortlist: trạm đủ điều kiện mà dưới mức lặp lại')
    m = A[(A.method == 'toi_uu')].groupby(['month', 'station_id', 'k_total']).scenario_id.nunique(); y = t['stability']; w = [int(r.station_id) for r in y.itertuples() if m.get((r.month, r.station_id, r.k_total), 0) != r.times_selected]; bad(not w, f'stability: times_selected không khớp allocation ở trạm {w}'); bad((y.n_scenarios == len(t['scenarios'])).all(), 'stability: n_scenarios khác số kịch bản')
    w = p[p.charging > p.busy + cfg['charging_tol'] + 1e-3]; bad(w.empty, f'panel_5min: {len(w)} mốc có charging lớn hơn busy')
    ac, ar = t['actions'], t['alt_radius']; z = ac[ac.group == 'dai_han']; bad(not z.duplicated(['month', 'station_id']).any() and set(ac.station_id) == set(z.station_id), 'actions: mỗi trạm phải có đúng một việc dài hạn')
    j = z.merge(y, on=['month', 'station_id'], suffixes=('', '_s')); g = ['uu_tien_khao_sat', 'phu_thuoc_kich_ban']; bad((j.code == j['group_s']).all() and set(z[z.code.isin(g)].station_id) <= set(y.station_id), 'actions: việc dài hạn không khớp stability')
    bad(y.k_total.nunique() <= 1 and set(z.k_total) <= set(y.k_total), 'actions: K khác K của stability'); j = z.merge(L, on=['month', 'station_id']); bad((j.code.eq('tam_hoan') | ~(j.label.isin(['mat_tin_hieu', 'chua_du_lich_su']) | j.verified.isin(['co_loi', 'chua_ro', 'da_sua']) | (j.label.eq('can_kiem_tra') & j.verified.ne('binh_thuong')))).all(), 'actions: trạm cần xác minh mà không tạm hoãn')
    bad((ar.rate_not_dearer <= ar.rate_any + 1e-6).all() and (ar.rate_any + ar.rate_unknown <= 1 + 1e-4).all() and ar.sort_values('radius_km').groupby(['month', 'station_id']).rate_any.apply(lambda v: v.is_monotonic_increasing).all(), 'alt_radius: các tỷ lệ không hợp lý'); bad(set(ac[ac.group == 'giup_khach'].station_id) <= set(ar.station_id), 'actions: có trạm không có trong alt_radius')
    return e + deep_links(t, cfg)

def deep_links(t, cfg):
    """Bắt các lỗi đúng cột nhưng sai nghĩa: lệch đơn vị, lệch tháng, đổi mã kịch bản, dùng tải trước điều phối thay cho sau điều phối."""
    e = []; st = t['stations'].set_index('station_id'); cap, typ, hb = st.capacity, st.type, cfg['high_busy']; rows = lambda x: sorted({int(i) for i in x})[:5]
    def bad(ok, msg):
        if not ok: e.append(msg)
    h = t['panel_hourly'].assign(time=lambda x: pd.to_datetime(x.time)); h = h[h.valid]; c = h.station_id.map(cap); w = (h.busy_rate - h.busy_mean / c).abs() > 2e-3; bad(not w.any(), f'panel_hourly: busy_rate khác busy_mean chia capacity ở trạm {rows(h.station_id[w])}'); w = h.busy_mean > c + 1e-6; bad(not w.any(), f'stations: số trụ bận nhiều hơn capacity ở trạm {rows(h.station_id[w])}')
    L = t['labels_monthly']; lo = h[(h.busy_rate >= hb - 1e-9) & (h.charging_mean < cfg['low_charge'] * h.busy_mean - 1e-4)]; lo = lo.groupby([lo.time.dt.strftime('%Y-%m'), 'station_id']).time.apply(lambda x: x.dt.date.nunique()).to_dict()
    w = [r.station_id for r in L.itertuples() if lo.get((r.month, r.station_id), 0) != r.low_charge_days]; bad(not w, f'labels_monthly: low_charge_days không khớp panel_hourly ở trạm {rows(w)}')
    few, flag = L.coverage < cfg['min_coverage'] - 1e-4, (L.low_charge_days >= cfg['repeat_days']) | (L.longest_frozen_h >= cfg['frozen_h']); want = np.select([few, flag, L.busy_days >= cfg['repeat_days'], L.busy_days > 0], ['it_du_lieu', 'can_kiem_tra', 'ban_cao_lap_lai', 'theo_doi'], 'binh_thuong')
    w = L.label.replace({'mat_tin_hieu': 'it_du_lieu', 'chua_du_lich_su': 'it_du_lieu'}) != want; bad(not w.any(), f'labels_monthly: nhãn không đúng thứ tự BR-01 đến BR-05 ở trạm {rows(L.station_id[w])}')
    n = t['neighbors']; km = n.set_index(['station_id', 'neighbor_id']).km; la, lo = np.radians(n.station_id.map(st.lat)), np.radians(n.station_id.map(st.lon)); lb, lp = np.radians(n.neighbor_id.map(st.lat)), np.radians(n.neighbor_id.map(st.lon)); g = 12742 * np.arcsin(np.sqrt(np.sin((lb - la) / 2) ** 2 + np.cos(la) * np.cos(lb) * np.sin((lp - lo) / 2) ** 2)); k = g > .2
    bad(not k.any() or .5 < (n.km[k] / g[k]).median() < 2, 'neighbors: km không khớp tọa độ, có thể sai đơn vị')
    p = t['panel_5min'].assign(time=lambda x: pd.to_datetime(x.time)).set_index(['time', 'station_id']); f = t['forecast'].assign(made_at=lambda x: pd.to_datetime(x.made_at), arrive_at=lambda x: pd.to_datetime(x.arrive_at)); bad((f.arrive_at - f.made_at == pd.Timedelta(minutes=cfg['travel_min'])).all(), 'forecast: arrive_at phải sau made_at đúng travel_min phút')
    b = p.busy.reindex(pd.MultiIndex.from_frame(f[['made_at', 'station_id']])).values; c = f.station_id.map(cap).values; k = ~np.isnan(b); bad(((b >= c - 1e-9) == f.full_now.values)[k].all(), 'forecast: full_now không khớp panel_5min'); S = set(t['shortlist'].station_id); mo = set(t['shortlist'].month)
    q = p.busy[p.index.get_level_values(1).isin(S)].dropna(); q = q[q.index.get_level_values(0).strftime('%Y-%m').isin(mo)]; z = q.index.difference(pd.MultiIndex.from_frame(f[['made_at', 'station_id']])); bad(not len(z), f'forecast: thiếu {len(z)} mốc 5 phút mà mô phỏng cần, ví dụ {z[0] if len(z) else ""}')
    s = t['suggestions'].assign(time=lambda x: pd.to_datetime(x.time)); s = s[s.receiver_id.notna()]; r = s.receiver_id.astype(int).values; d = km.reindex(pd.MultiIndex.from_arrays([s.station_id, r])).values; bad((np.abs(d - s.km.values) < 2e-3).all(), 'suggestions: trạm nhận không có trong neighbors, hoặc km không khớp')
    pr = lambda x: p.price.reindex(pd.MultiIndex.from_arrays([s.time, x])).values; d = pr(r) - pr(s.station_id.values) - s.price_diff.values.astype(float); bad((np.abs(d[~np.isnan(d)]) < 3e-3).all(), 'suggestions: price_diff phải bằng giá trạm nhận trừ giá trạm nguồn')
    fr = np.array([cap[i] for i in r]) - p.busy.reindex(pd.MultiIndex.from_arrays([s.time, r])).values; bad((np.abs(fr - s.receiver_free.values.astype(float)) < 1e-3).all(), 'suggestions: receiver_free phải bằng số trụ trừ số trụ bận của trạm nhận lúc gợi ý, chưa trừ suất đang giữ')
    D = {(m, i) for m, i in L[doubtful(L)][['month', 'station_id']].itertuples(index=False)}; pm = (s.time.dt.to_period('M') - 1).astype(str); w = [i for m, i in zip(pm, r) if (m, i) in D]; bad(not w, f'suggestions: gợi ý tới trạm còn nghi vấn theo nhãn tháng trước {rows(w)}')
    la = t['load_after'].assign(time=lambda x: pd.to_datetime(x.time)); v = la.pivot(index=['time', 'station_id'], columns='scenario_id', values='busy_mean'); o = h.set_index(['time', 'station_id']).busy_mean.reindex(v.index); bad(np.allclose(v['S00'], o, atol=2e-3, equal_nan=True), 'load_after: S00 phải là tải gốc trong panel_hourly')
    sc = t['scenarios']; mv = v.sub(v['S00'], axis=0).abs().sum(); w = sc[sc.policy != 'R0'].assign(mv=lambda x: x.scenario_id.map(mv)).sort_values('accept_rate').groupby(['policy', 'stay_level']).mv.apply(lambda x: x.is_monotonic_increasing); bad(w.all() and sc.set_index('scenario_id').policy.to_dict() == scenarios(cfg).set_index('scenario_id').policy.to_dict() and np.allclose(sc.accept_rate, scenarios(cfg).accept_rate), 'load_after, scenarios: mã kịch bản không khớp bảng scenarios dùng chung (tỷ lệ đồng ý cao hơn thì tải chuyển đi phải nhiều hơn)')
    u = t['shortlist']; y = la[la.station_id.isin(S)]; y = y[y.busy_mean >= hb * y.station_id.map(cap) - 1e-4]; y = y.groupby([y.time.dt.strftime('%Y-%m'), 'scenario_id', 'station_id']).time.apply(lambda x: x.dt.date.nunique()).to_dict(); w = [r.station_id for r in u.itertuples() if y.get((r.month, r.scenario_id, r.station_id), 0) != r.busy_days_after]; bad(not w, f'shortlist: busy_days_after phải tính từ load_after của đúng kịch bản, sai ở trạm {rows(w)}')
    A = t['allocation']; H = {(m, sid, i): (g.busy_mean.values, cap[i]) for (m, sid, i), g in la[la.station_id.isin(S)].groupby([la.time.dt.strftime('%Y-%m'), 'scenario_id', 'station_id'])}; cut = A.assign(c=[over(*H[(r.month, r.scenario_id, r.station_id)], hb) - over(H[(r.month, r.scenario_id, r.station_id)][0], cap[r.station_id] + r.x_add, hb) if (r.month, r.scenario_id, r.station_id) in H else np.nan for r in A.itertuples()]).pivot_table(index=['month', 'type', 'scenario_id', 'k_total'], columns='method', values='c', aggfunc='sum')
    bad(all((cut['toi_uu'] >= cut[c].fillna(0) - .05).all() for c in cut if c != 'toi_uu'), 'allocation: toi_uu giảm ít hơn cách đơn giản, có thể chia theo tải trước điều phối')
    R = t['sim_result']; R = R.assign(pre=R.metric.ne('luot_ung_vien')); z = R[R.pre]; x = z[z.metric == 'giam_tru_gio_vuot_80_pct'].set_index(['plan_month', 'eval_month', 'type', 'plan', 'scenario_id', 'k_total']).value.to_dict(); zero = z[(z.plan == 'P0') | ((z.plan == 'P1') & (z.scenario_id == 'S00'))]; bad((zero.value.abs() < .01).all() and (z.value <= 100).all(), 'sim_result: P0, và P1 khi không ai đổi trạm, phải bằng 0. Mức giảm là %, không quá 100')
    bad((R.k_total[R.plan.isin(['P0', 'P1'])] == 0).all() and set(R.k_total[R.plan.isin(['P2', 'P3'])]) <= set(A.k_total), 'sim_result: k_total không khớp allocation'); w = [k for k, q in x.items() if k[3] == 'P3' and k[4] == 'S00' and abs(q - x.get((*k[:3], 'P2', *k[4:]), q)) > .05]; bad(not w, 'sim_result: không ai đổi trạm thì P3 phải bằng P2')
    hm = h[h.station_id.isin(S)].assign(month=lambda x: x.time.dt.strftime('%Y-%m')); G = {k: g.busy_mean.values for k, g in hm.groupby(['month', 'station_id'])}; w = []
    for (l, m, ty, k), _ in R[R.plan == 'P2'].groupby(['plan_month', 'eval_month', 'type', 'k_total']):
        I = [i for i in u[(u.month == l) & (u.type == ty)].station_id.unique() if (m, i) in G]; add = A[(A.month == l) & (A.type == ty) & (A.scenario_id == 'S00') & (A.k_total == k) & (A.method == 'toi_uu')].set_index('station_id').x_add
        if not I: continue
        t0 = sum(over(G[(m, i)], cap[i], hb) for i in I); c = 100 * (1 - sum(over(G[(m, i)], cap[i] + add.get(i, 0), hb) for i in I) / t0) if t0 else 0.; w += [(l, ty, int(k))] if abs(c - x.get((l, m, ty, 'P2', 'S00', k), np.nan)) > .1 else []
    bad(not w, f'sim_result: P2 không khớp allocation và tải gốc tháng đánh giá, ví dụ {w[:1]}. Kiểm đơn vị % và tháng')
    K = t['k_curve'].sort_values('k_total'); bad((K.cut_pct >= -1e-6).all() and (K.cut_pct[K.k_total == 0] == 0).all(), 'k_curve: thêm trụ không thể làm mức giảm âm, K = 0 phải bằng 0')
    ar = t['alt_radius']; bad((ar.groupby(['month', 'station_id']).radius_km.apply(lambda v: set(np.round(v, 3)) == set(cfg['radius_grid']))).all(), 'alt_radius: mỗi trạm phải có đủ các bán kính trong config'); ac = t['actions']; z = ac[(ac.group == 'dai_han') & ac.x_add_max.notna()]
    mm = A[A.method == 'toi_uu'].groupby(['month', 'station_id', 'k_total']).x_add.agg(['min', 'max']); w = [r.station_id for r in z.itertuples() if (r.month, r.station_id, r.k_total) not in mm.index or tuple(mm.loc[(r.month, r.station_id, r.k_total)]) != (r.x_add_min, r.x_add_max)]; bad(not w, f'actions: x_add_min, x_add_max không khớp allocation ở trạm {rows(w)}')
    return e

def read_table(folder, n): f = Path(folder) / f'{n}.csv'; return pd.read_csv(f if f.exists() else f'{f}.gz', dtype={'gap_hours': str})
def read_folder(folder): return {n: read_table(folder, n) for n in SCHEMA}
if __name__ == '__main__':
    t = read_folder(sys.argv[1] if len(sys.argv) > 1 else 'mau'); err = []
    for n, d in t.items():
        try: check(n, d); print('đạt ', n, len(d), 'dòng')
        except ValueError as x: err.append(str(x))
    err += check_links(t) if not err else []
    print('\n'.join('LỖI  ' + x for x in err) or 'đạt  kiểm tra chéo giữa các bảng'); sys.exit(bool(err))
