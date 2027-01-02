"""Bảng hành động (đặc tả mục 4.5) và khả năng thay thế theo bán kính. Chỉ gộp kết quả của BR-01 đến BR-15, không có luật hay ngưỡng mới."""
import numpy as np, pandas as pd
from . import data
from .data import month, near
from .common import OPEN, CODES

ACTION_COLS = ['month', 'station_id', 'type', 'group', 'code', 'problem', 'evidence', 'action', 'verify_first', 'k_total', 'x_add_min', 'x_add_max', 'selected_prev']
RADIUS_COLS = ['month', 'station_id', 'radius_km', 'n_full', 'rate_any', 'rate_not_dearer', 'rate_unknown']

def alternatives(d, m, S, cfg):
    """Mỗi trạm, mỗi bán kính: trong các mốc 15 phút trạm đang kín, bao nhiêu phần có nơi nhận đạt BR-06. Chưa trừ suất, chưa biết khách có chịu đổi không.
    Trả về (bảng alt_radius, số mốc kín theo giờ trong ngày)."""
    s = month(m, 1); nb = near(d, m); B, pr = d.busy[s], d.price[s]; T = data.TIME[s]; q = T.minute % 15 == 0; R = []; hours = np.zeros(24, int)
    for i in S:
        u = np.flatnonzero(q & (B[:, i] >= d.cap[i] - 1e-9)); hours += np.bincount(T[u].hour, minlength=24)
        if not len(u): continue
        J, km = nb[i]; b = B[np.ix_(u, J)]; ok = b + 1 <= cfg['receiver_cap'] * d.cap[J] + 1e-9; cheap = ok & (pr[np.ix_(u, J)] <= pr[u, i][:, None] + 1e-9); miss = np.isnan(b)
        for r in cfg['radius_grid']:
            w = km <= r + 1e-9; a = ok[:, w].any(1); lost = miss[:, w].any(1) | bool((np.asarray(d.unloaded[i]) <= r + 1e-9).any())
            R.append((m, int(d.ids[i]), float(r), len(u), a.mean(), cheap[:, w].any(1).mean(), (~a & lost).mean()))
    return pd.DataFrame(R, columns=RADIUS_COLS), hours

def remaining(shortlist, load_after, cap, cfg):
    """Áp lực còn lại sau điều phối của từng trạm nguồn, một tháng: số ngày bận cao (days) và trụ-giờ vượt 80% (over), trước là S00, sau là thấp nhất và cao nhất của các kịch bản còn lại. Chỉ để hiện cho quản lý, không thêm điều kiện."""
    s = shortlist; la = load_after[load_after.station_id.isin(s.station_id)]; c = la.station_id.map(cap) * cfg['high_busy']; o = (la.busy_mean - c).clip(lower=0).groupby([la.station_id, la.scenario_id]).sum().unstack()
    w = s.pivot(index='station_id', columns='scenario_id', values='busy_days_after'); R = pd.DataFrame(index=w.index)
    for n, t in (('days', w), ('over', o.reindex(w.index))): x = t.drop(columns='S00'); R[n] = t['S00']; R[f'{n}_min'], R[f'{n}_max'] = x.min(axis=1), x.max(axis=1)
    return R

def build_actions(L, alt, stability, allocation, cfg, prev=None, after=None):
    """L: nhãn một tháng, có type và capacity. alt: alt_radius cùng tháng. stability, allocation: cùng tháng, tại một số K. prev: stability tháng trước, không có thì để trống. after: kết quả của remaining().
    Mỗi dòng là một việc. App gộp lại thành một dòng mỗi trạm. Chỉ lập cho trạm một loại trụ, từ min_piles trụ."""
    pc = lambda x: f'{x:.0%}'; A = alt.set_index(['station_id', 'radius_km']); near = set(alt.station_id); st = stability.set_index('station_id'); k = int(stability.k_total.iloc[0]) if len(stability) else cfg['k_default']
    x = allocation[(allocation.method == 'toi_uu') & (allocation.k_total == k)].groupby('station_id').x_add.agg(['min', 'max']); old = None if prev is None or prev.empty else prev.set_index('station_id').times_selected; R = []
    for r in L[(L.type != 'mixed') & (L.capacity >= cfg['min_piles'])].itertuples():
        i = r.station_id
        def add(code, ev, lo=None, hi=None):
            g, problem, act, ver = CODES[code]; sel = None if g != 'dai_han' else 'chua_co_ky_truoc' if old is None else 'co' if old.get(i, 0) > 0 else 'khong'
            R.append((r.month, i, r.type, g, code, problem, ev, act, ver, k if g == 'dai_han' else None, lo, hi, sel))
        if i in near:
            e = A.loc[(i, float(cfg['radius_km']))]; add('goi_y_duoc' if e.rate_any > 0 else 'khong_goi_y_duoc', f"{int(e.n_full)} mốc 15 phút kín. Trong {cfg['radius_km']:g} km: {pc(e.rate_any)} có nơi nhận, {pc(e.rate_not_dearer)} có nơi không đắt hơn, {pc(e.rate_unknown)} không rõ")
        late = r.verified in OPEN; odd = (r.label == 'can_kiem_tra' and r.verified != 'binh_thuong') or late; few = r.label in ('mat_tin_hieu', 'chua_du_lich_su'); gap = isinstance(r.gap_hours, str) and r.gap_hours != ''; cov = f'độ phủ {pc(r.coverage)}'
        if odd: add('bat_thuong', f"{r.reason}{'; phiếu kiểm tra chưa xử lý xong' if late else ''}; {r.idle_busy_ph:.0f} trụ-giờ bận mà không sạc (ước tính)")
        elif few: add(r.label, r.reason)
        if gap and not few: add('thieu_theo_gio', f'hay thiếu lúc {r.gap_hours} giờ; {cov}')
        if odd or few or r.verified == 'da_sua' or (r.busy_days >= cfg['repeat_days'] and r.coverage < cfg['survey_coverage']): add('tam_hoan', f'{r.busy_days} ngày bận cao; {cov}')
        elif i in st.index:
            q = st.loc[i]; sel = q.times_selected > 0; lo, hi = (int(x.loc[i, 'min']), int(x.loc[i, 'max'])) if sel else (None, None)
            if after is None or i not in after.index: rest = f'{r.busy_days} ngày bận cao'
            else: a = after.loc[i]; rg = lambda lo, hi: f'{lo:.0f}' if round(lo) == round(hi) else f'{lo:.0f} đến {hi:.0f}'; rest = f"{a.days:.0f} ngày bận cao, sau điều phối còn {rg(a.days_min, a.days_max)}; {a.over:.0f} trụ-giờ vượt {pc(cfg['high_busy'])}, sau điều phối còn {rg(a.over_min, a.over_max)} (mô phỏng)"
            add(q.group, f'{rest}; được chọn ở {q.times_selected}/{q.n_scenarios} kịch bản; {cov}', lo, hi)
        else: add('theo_doi' if r.busy_days < cfg['repeat_days'] else 'chua_uu_tien', f'{r.busy_days} ngày bận cao; {cov}')
    return pd.DataFrame(R, columns=ACTION_COLS).astype({c: 'Int64' for c in ('k_total', 'x_add_min', 'x_add_max')})
