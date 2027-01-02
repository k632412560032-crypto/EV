"""Định dạng bảng chung (data contract), kiểm tra từng bảng và kiểm tra chéo giữa các bảng.
Trong code: from evchargeflow.contract import check; check('forecast', df)
Cả thư mục:  python -m evchargeflow.contract mau"""
import sys
from pathlib import Path
import numpy as np, pandas as pd
from . import load_config
from .actions import CODES

LABELS = {'mat_tin_hieu', 'chua_du_lich_su', 'can_kiem_tra', 'ban_cao_lap_lai', 'theo_doi', 'binh_thuong'}
VERIFIED = {'chua_can', 'chua_xac_minh', 'binh_thuong', 'da_sua', 'co_loi', 'chua_ro'}
ACTIONS = {'binh_thuong', 'hien_nguy_co', 'khuyen_doi', 'co_the_co_cho'}
STATUS = {'available', 'unavailable', 'unknown', 'not_required'}
POLICIES = {'R0', 'R1', 'R2', 'R3'}          # R2 = chính sách của app
METHODS = {'ban_nhat', 'hay_ban_nhat', 'toi_uu'}
TYPES = {'fast', 'slow', 'mixed'}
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
    'suggestions': (['time', 'station_id', 'policy'], dict(time=TIM, station_id=ID, policy=(POLICIES, 0, 0, 0), action=(ACTIONS, 0, 0, 0), receiver_status=(STATUS, 0, 0, 0), receiver_id=(I, 0, None, 1), km=(F, 0, 3, 1), price_diff=(F, None, None, 1))),
    'scenarios': (['scenario_id'], dict(scenario_id=MON, policy=(POLICIES, 0, 0, 0), accept_rate=(F, 0, 1, 0), stay_level=({'khong', 'ngan', 'vua', 'dai'}, 0, 0, 0), stay_h_slow=(F, 0, None, 0), stay_h_fast=(F, 0, None, 0))),
    'load_after': (['scenario_id', 'time', 'station_id'], dict(scenario_id=MON, time=TIM, station_id=ID, busy_mean=(F, 0, None, 1))),
    'shortlist': (['month', 'scenario_id', 'station_id'], dict(month=MON, scenario_id=MON, station_id=ID, type=TYP, eligible=(B, 0, 0, 0), busy_days_after=(I, 0, 31, 0), reason=MON)),
    'allocation': (['month', 'scenario_id', 'k_total', 'method', 'station_id'], dict(month=MON, scenario_id=MON, type=TYP, k_total=(I, 0, None, 0), method=(METHODS, 0, 0, 0), station_id=ID, x_add=(I, 1, None, 0))),
    'stability': (['month', 'station_id'], dict(month=MON, station_id=ID, type=TYP, k_total=(I, 0, None, 0), times_selected=(I, 0, None, 0), n_scenarios=(I, 1, None, 0), group=({'uu_tien_khao_sat', 'phu_thuoc_kich_ban', 'chua_uu_tien'}, 0, 0, 0))),
    'sim_result': (['eval_month', 'type', 'scenario_id', 'plan', 'k_total', 'metric'], dict(plan_month=MON, eval_month=MON, type=TYP, scenario_id=MON, plan=({'P0', 'P1', 'P2', 'P3'}, 0, 0, 0), k_total=(I, 0, None, 0), metric=MON, value=(F, None, None, 0), evidence=({'mo_phong', 'lich_su'}, 0, 0, 0))),
    'k_curve': (['eval_month', 'type', 'k_total', 'method'], dict(plan_month=MON, eval_month=MON, type=TYP, k_total=(I, 0, None, 0), method=(METHODS, 0, 0, 0), cut=(F, None, None, 0), cut_pct=(F, None, None, 0), evidence=({'mo_phong'}, 0, 0, 0))),
    'alt_radius': (['month', 'station_id', 'radius_km'], dict(month=MON, station_id=ID, radius_km=(F, 0, None, 0), n_full=(I, 1, None, 0), rate_any=(F, 0, 1, 0), rate_not_dearer=(F, 0, 1, 0), rate_unknown=(F, 0, 1, 0))),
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
    cfg = cfg or load_config(); e = []; t = dict(t); st = t['stations'].set_index('station_id'); cap, high = st.capacity, cfg['high_busy']
    def bad(ok, msg):
        if not ok: e.append(msg)
    n = t['neighbors']; bad((n.station_id.map(st.type).values == n.neighbor_id.map(st.type).values).all(), 'neighbors: có cặp khác loại sạc')
    p = t['panel_5min'].assign(hour=lambda x: pd.to_datetime(x.time).dt.floor('h')); g = p[p.valid].groupby(['hour', 'station_id']).busy.agg(['mean', 'count']); g = g[g['count'] >= cfg['valid_marks']]['mean']
    h = t['panel_hourly'].assign(time=lambda x: pd.to_datetime(x.time)); hv = h[h.valid].set_index(['time', 'station_id']).busy_mean; bad(len(g) == len(hv) and np.allclose(g.sort_index(), hv.sort_index(), atol=1e-3), 'panel_hourly: không khớp panel_5min')
    L = t['labels_monthly']; hi = h[h.valid & (h.busy_rate >= high - 1e-9)]; bd = hi.groupby([hi.time.dt.strftime('%Y-%m'), 'station_id']).time.apply(lambda x: x.dt.date.nunique()).to_dict()
    w = [int(r.station_id) for r in L.itertuples() if bd.get((r.month, r.station_id), 0) != r.busy_days]; bad(not w, f'labels_monthly: busy_days không khớp panel_hourly ở trạm {w}')
    s = t['suggestions']; has = s.receiver_id.notna(); bad((has == (s.receiver_status == 'available')).all() and (has == s.km.notna()).all(), 'suggestions: receiver_id, km và receiver_status không khớp nhau')
    bad(((s.action == 'binh_thuong') == (s.receiver_status == 'not_required')).all(), 'suggestions: trạm bình thường phải là not_required, và ngược lại')
    b = p.set_index(['time', 'station_id']).busy; q = s[has].groupby(['policy', 'time', 'receiver_id']).size()
    w = [(x[1], int(x[2])) for x, v in q.items() if not b[(x[1], int(x[2]))] + v <= cfg['receiver_cap'] * cap[int(x[2])] + 1e-9]; bad(not w, f'suggestions: {len(w)} lần vượt hạn mức trạm nhận, ví dụ {w[:1]}')
    f = t['forecast'].set_index(['made_at', 'station_id']).p_full; r2 = s[(s.policy == 'R2') & s.action.isin(['khuyen_doi', 'co_the_co_cho'])]; pf = np.array([f.get((r.time, r.station_id), np.nan) for r in r2.itertuples()]); bad(((pf >= cfg['p_advise']) == (r2.action == 'khuyen_doi').values).all(), 'suggestions: hành động không khớp ngưỡng dự báo')
    la = t['load_after']; g = la.groupby(['scenario_id', 'time']).busy_mean; z = g.sum().unstack(0); dz = z.sub(z['S00'], axis=0); gap = la.busy_mean.isna().groupby([la.scenario_id, la.time]).any().unstack(0)
    # trạm nhận mất dữ liệu giữa chừng thì phần tải đã chuyển không còn nhìn thấy: chỉ chấp nhận khi giờ đó có trạm thiếu dữ liệu, và dưới 1% tải đã chuyển
    v = la.pivot_table(index=['time', 'station_id'], columns='scenario_id', values='busy_mean'); moved = v.rsub(v['S00'], axis=0).clip(lower=0).sum()
    bad((dz < .02).all().all() and ((dz > -.02) | gap).all().all() and (dz.where(dz < -.02).sum().abs() <= .01 * moved + .02).all(), 'load_after: tổng tải sau khi chuyển khác trước khi chuyển')
    A, sl, k = t['allocation'], t['shortlist'], ['month', 'scenario_id', 'station_id']; j = A.merge(sl[k + ['eligible']], on=k, how='left'); bad(j.eligible.eq(True).all(), 'allocation: có trạm không đủ điều kiện')
    bad((A.groupby(['month', 'type', 'scenario_id', 'method', 'k_total']).x_add.sum().reset_index().eval('x_add <= k_total')).all(), 'allocation: tổng trụ vượt K'); bad((A.x_add <= A.station_id.map(st.cap_add)).all(), 'allocation: có trạm vượt trần')
    j = sl[sl.eligible].merge(L, on=['month', 'station_id']); bad((j.label.eq('ban_cao_lap_lai') | j.verified.eq('binh_thuong')).all() and (j.coverage >= cfg['survey_coverage']).all(), 'shortlist: có trạm chưa xác minh hoặc thiếu dữ liệu'); bad((sl.eligible <= (sl.busy_days_after >= cfg['repeat_days'])).all(), 'shortlist: trạm đủ điều kiện mà dưới mức lặp lại')
    m = A[(A.method == 'toi_uu')].groupby(['month', 'station_id', 'k_total']).scenario_id.nunique(); y = t['stability']; w = [int(r.station_id) for r in y.itertuples() if m.get((r.month, r.station_id, r.k_total), 0) != r.times_selected]; bad(not w, f'stability: times_selected không khớp allocation ở trạm {w}'); bad((y.n_scenarios == len(t['scenarios'])).all(), 'stability: n_scenarios khác số kịch bản')
    w = p[p.charging > p.busy + cfg['charging_tol'] + 1e-3]; bad(w.empty, f'panel_5min: {len(w)} mốc có charging lớn hơn busy')
    ac, ar = t['actions'], t['alt_radius']; z = ac[ac.group == 'dai_han']; bad(not z.duplicated(['month', 'station_id']).any() and set(ac.station_id) == set(z.station_id), 'actions: mỗi trạm phải có đúng một việc dài hạn')
    j = z.merge(y, on=['month', 'station_id'], suffixes=('', '_s')); g = ['uu_tien_khao_sat', 'phu_thuoc_kich_ban']; bad((j.code == j['group_s']).all() and set(z[z.code.isin(g)].station_id) <= set(y.station_id), 'actions: việc dài hạn không khớp stability')
    bad(y.k_total.nunique() <= 1 and set(z.k_total) <= set(y.k_total), 'actions: K khác K của stability'); j = z.merge(L, on=['month', 'station_id']); bad((j.code.eq('tam_hoan') | ~(j.label.isin(['mat_tin_hieu', 'chua_du_lich_su']) | (j.label.eq('can_kiem_tra') & j.verified.ne('binh_thuong')))).all(), 'actions: trạm cần xác minh mà không tạm hoãn')
    bad((ar.rate_not_dearer <= ar.rate_any + 1e-6).all() and (ar.rate_any + ar.rate_unknown <= 1 + 1e-4).all() and ar.sort_values('radius_km').groupby(['month', 'station_id']).rate_any.apply(lambda v: v.is_monotonic_increasing).all(), 'alt_radius: các tỷ lệ không hợp lý'); bad(set(ac[ac.group == 'giup_khach'].station_id) <= set(ar.station_id), 'actions: có trạm không có trong alt_radius')
    return e

def read_folder(folder): return {n: pd.read_csv(Path(folder) / f'{n}.csv', dtype={'gap_hours': str}) for n in SCHEMA}
if __name__ == '__main__':
    t = read_folder(sys.argv[1] if len(sys.argv) > 1 else 'mau'); err = []
    for n, d in t.items():
        try: check(n, d); print('đạt ', n, len(d), 'dòng')
        except ValueError as x: err.append(str(x))
    err += check_links(t) if not err else []
    print('\n'.join('LỖI  ' + x for x in err) or 'đạt  kiểm tra chéo giữa các bảng'); sys.exit(bool(err))
