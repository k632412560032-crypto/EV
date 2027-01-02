"""Đánh giá từng luồng, mỗi luồng KPI riêng. Hàm nào trả về bảng thì run_all.py ghi ra ket_qua/."""
import numpy as np, pandas as pd
from scipy.optimize import linprog
from . import data
from .data import month, hourly, near
from .diagnose import eligible, any_day
from .forecast import fit_predict
from .optimize import allocate, by_rank, over, cap_add
from .simulate import simulate, scenarios
from .suggest import recommend_station, decide_action, Quota

pos = lambda d, T, e: [d.pos[i] for i in T.station_id[e]]
load_of = lambda d, m, S: {i: d.h_busy[month(m), i] for i in S}
total = lambda H, cap, cfg, x=None: sum(over(H[i], cap[i] + (x or {}).get(i, 0), cfg['high_busy']) for i in H)

# ---------- Luồng 3 và EDA ----------
def top_n(T, m, typ, cfg, Ns=(5, 10, 20, 30, 50)):
    """Trong N trạm bận nhất (mức bận trung bình tháng), bao nhiêu trạm cần kiểm tra?"""
    t = T[(T.type == typ) & (T.capacity >= cfg['min_piles']) & (T.coverage >= cfg['survey_coverage'])].sort_values('busy_rate', ascending=False, kind='stable'); f = t.label == 'can_kiem_tra'
    return [dict(month=m, type=typ, top_n=N, stations=min(N, len(t)), flagged=int(f[:N].sum()), share=round(f[:N].mean(), 3), low_charge_rule=int((t.low_charge_days[:N] >= cfg['repeat_days']).sum()),
                 median_charge_ratio=round(t.charge_ratio[:N].median(), 4), median_charge_ratio_next=round(t.charge_ratio[N:50].median(), 4) if N < 50 else None) for N in Ns]

def screening(d, T, Tn, l, m, typ, cfg, K):
    """Cùng phạm vi (mọi trạm hay bận cao đủ dữ liệu, gồm cả trạm bị gắn cờ), cùng K: có và không sàng lọc, ba cách chia."""
    U = (T.type == typ) & (T.capacity >= cfg['min_piles']) & (T.coverage >= cfg['survey_coverage']) & (T.busy_days >= cfg['repeat_days']); A = pos(d, T, U); S = set(pos(d, T, eligible(T, cfg, typ)))
    H, N = load_of(d, l, A), load_of(d, m, A); Q = {i: np.minimum(d.h_charge[month(m), i], N[i]) for i in A}; again = {d.pos[i] for i in Tn.station_id[Tn.label == 'can_kiem_tra']}; R = []
    b0, q0 = total(N, d.cap, cfg), total(Q, d.cap, cfg); rate, hrs = T.busy_rate.values, T.busy_hours.values
    for scr, P in (('khong_sang_loc', A), ('co_sang_loc', [i for i in A if i in S])):
        for nm, x in (('ban_nhat', by_rank({i: rate[i] for i in P}, d.cap, K, cfg)), ('hay_ban_nhat', by_rank({i: hrs[i] for i in P}, d.cap, K, cfg)), ('toi_uu', allocate({i: H[i] for i in P}, d.cap, K, cfg))):
            R.append(dict(plan_month=l, eval_month=m, type=typ, screening=scr, method=nm, k=K, scope_stations=len(A), flagged_in_scope=len(A) - len(S & set(A)), piles_added=sum(x.values()), piles_in_flagged=sum(v for i, v in x.items() if i not in S),
                          piles_in_still_flagged_next_month=sum(v for i, v in x.items() if i in again), busy_over80_total=round(b0, 1), busy_over80_cut_pct=round(100 * (1 - total(N, d.cap, cfg, x) / b0), 2),
                          charging_over80_total=round(q0, 1), charging_over80_cut_pct=round(100 * (1 - total(Q, d.cap, cfg, x) / q0), 2) if q0 else None))
    return R

# ---------- Forecasting ----------
def advice_moments(d, m, S, P, run, cfg):
    """Mỗi dòng: một trạm nguồn đang kín ở một mốc 15 phút, có trạm nhận và có dữ liệu lúc khách đến. Đây là trạm-thời điểm, không phải khách."""
    s = month(m, 1); B = d.busy[s]; pr = d.price[s]; L = cfg['travel_min'] // 5; h0 = np.zeros(len(d.cap)); nb = near(d, m); R = []; cnt = dict(full=0, available=0, unknown=0, unavailable=0, no_truth=0)
    for i in S:
        for u in np.flatnonzero((data.TIME[s].minute % 15 == 0) & (B[:, i] >= d.cap[i] - 1e-9)):
            j, status, km = recommend_station(i, B[u], pr[u], h0, d.cap, nb[i], cfg, d.unloaded[i]); cnt['full'] += 1; cnt[status] += 1
            if j < 0: continue
            if u + L >= len(B) or np.isnan(B[u + L, i]): cnt['no_truth'] += 1; continue
            R.append((d.ids[i], u, B[u + L, i] >= d.cap[i] - 1e-9, np.nan if np.isnan(B[u + L, j]) else float(B[u + L, j] + 1 <= d.cap[j]), km, pr[u, j] > pr[u, i] + 1e-9, P[i][u], run[i][u]))
    return pd.DataFrame(R, columns=['station_id', 'u', 'a_full', 'b_free', 'km', 'pricier', 'p', 'run']), cnt

def quality(A, keep, base=None):
    """Lời khuyên phù hợp: khi khách đến A vẫn kín. Thừa: A đã có chỗ. success: A vẫn kín VÀ B còn chỗ, trên các lượt kiểm chứng được cả hai."""
    a = A[keep]; r, e = int(a.a_full.sum()), int((~a.a_full).sum()); v = a[a.b_free.notna()]; b = base or (r, e)
    return dict(advised=len(a), right=r, excess=e, precision_pct=round(100 * r / max(len(a), 1), 1), keep_right_pct=round(100 * r / max(b[0], 1), 1), cut_excess_pct=round(100 * (1 - e / b[1]), 1) if b[1] else None,
                success_pct=round(100 * (v.a_full & (v.b_free == 1)).mean(), 1) if len(v) else None, b_full_times=int((v.b_free == 0).sum()), b_unknown=len(a) - len(v))

def advise(A, th): return (A.p >= th) | A.p.isna()                # luật dự phòng: không có dự báo thì khuyên như R1
def pick_threshold(A, cfg, goal):
    """Chỉ gọi với tháng chọn ngưỡng. Mức cao nhất trong advise_grid còn giữ ít nhất goal lời khuyên phù hợp của R1. Không mức nào đạt thì trả về 0, tức là dùng R1."""
    return max((t for t in cfg['advise_grid'] if (A.a_full & advise(A, t)).sum() >= goal * A.a_full.sum()), default=0.)
def pick_minutes(A, goal):
    """Cùng quy tắc cho luật kín càng lâu: số phút đã kín cao nhất còn đạt mục tiêu."""
    return float(max((v for v in np.unique(A.run) if (A.a_full & (A.run >= v)).sum() >= goal * A.a_full.sum()), default=0))

def pick_table(A, m, cfg):
    return [dict(month=m, type='slow', goal=g, in_use=g == cfg['keep_goal'], p_advise=pick_threshold(A, cfg, g), minutes_full=pick_minutes(A, g), full_times=len(A), right_total=int(A.a_full.sum())) for g in cfg['goal_grid']]

def advice_table(d, LAB, m, P, run, cfg, minutes, role):
    """Chất lượng lời khuyên của một tháng, cho hai nhóm trạm nguồn theo nhãn tháng TRƯỚC (dữ liệu mẫu không có tháng trước thì dùng chính tháng đó). Trả về (bảng loi_khuyen, bảng có nơi nhận)."""
    M = list(LAB); k = M.index(m) if m in M else len(M); T = LAB[M[max(k - 1, 0)]]; R, N = [], []
    for t in ('slow', 'fast'):
        few = (T.type == t) & (T.capacity >= cfg['min_piles']) & (T.label == 'theo_doi') & (T.coverage >= cfg['survey_coverage'])
        for nm, e in (('tram_xet_mo_rong', eligible(T, cfg, t)), ('tram_theo_doi', few)):
            Z = pos(d, T, e); A, c = advice_moments(d, m, Z, P, run, cfg); N.append(dict(month=m, type=t, scope=nm, stations=len(Z), **c, available_pct=round(100 * c['available'] / max(c['full'], 1), 1), unknown_pct=round(100 * c['unknown'] / max(c['full'], 1), 1)))
            if len(A): R += [dict(month=m, type=t, role=role, scope=nm, **r) for r in policies_quality(A, cfg, minutes)]
    return R, N

def policies_quality(A, cfg, minutes):
    """minutes: mốc của luật kín càng lâu, đã chọn từ trước bằng tháng chọn ngưỡng. Hàm này không tự chọn mốc nào."""
    r1 = quality(A, np.ones(len(A), bool)); b = (r1['right'], r1['excess']); R = [dict(rule='R1_cu_kin_la_khuyen', threshold=None, **r1)]
    for th in cfg['advise_grid']: R.append(dict(rule='Forecasting', threshold=th, **quality(A, advise(A, th).values, b)))
    R.append(dict(rule='Kin_cang_lau', threshold=minutes, **quality(A, (A.run >= minutes).values, b)))
    return [r | dict(right_total=b[0], excess_total=b[1], no_forecast=int(A.p.isna().sum())) for r in R]

def risk_when_free(d, m, S, P, cfg):
    """Lúc trạm còn chỗ: cảnh báo nguy cơ đúng bao nhiêu, bỏ sót bao nhiêu?"""
    s = month(m, 1); L = cfg['travel_min'] // 5; q = data.TIME[s].minute % 15 == 0; n = t = w = h = 0
    for i in S:
        z = d.busy[s, i]; y = np.r_[z[L:], np.full(L, np.nan)]; e = q & (z < d.cap[i]) & ~np.isnan(y); f = y[e] >= d.cap[i]; a = P[i][e] >= cfg['p_warn']; n += e.sum(); t += f.sum(); w += a.sum(); h += (f & a).sum()
    return dict(free_times=int(n), will_be_full=int(t), warned=int(w), warned_right=int(h))

# ---------- Luồng 2 và P0-P3 ----------
def rounds(d, lab, typ, cfg, Ks=(5, 10, 20)):
    """Chọn bằng tháng trước, đo tháng sau. P2, chưa điều phối."""
    R, X = [], []
    for l, m in zip(data.MONTHS, data.MONTHS[1:]):
        T = lab[l]; S = pos(d, T, eligible(T, cfg, typ)); H, N = load_of(d, l, S), load_of(d, m, S); t0 = total(N, d.cap, cfg)
        for K in Ks:
            for nm, x in (('ban_nhat', by_rank({i: T.busy_rate[i] for i in S}, d.cap, K, cfg)), ('hay_ban_nhat', by_rank({i: T.busy_hours[i] for i in S}, d.cap, K, cfg)), ('toi_uu', allocate(H, d.cap, K, cfg))):
                c = t0 - total(N, d.cap, cfg, x); R.append(dict(plan_month=l, eval_month=m, type=typ, candidates=len(S), k=K, method=nm, piles_added=sum(x.values()), stations=sum(v > 0 for v in x.values()), over80_before=round(t0, 2), cut=round(c, 2), cut_pct=round(100 * c / t0, 2) if t0 else 0.))
                X += [dict(plan_month=l, type=typ, k=K, method=nm, station_id=int(d.ids[i]), capacity=int(d.cap[i]), busy_days=int(T.busy_days[i]), x_add=v, plan_cut=round(over(H[i], d.cap[i]) - over(H[i], d.cap[i] + v), 1), eval_cut=round(over(N[i], d.cap[i]) - over(N[i], d.cap[i] + v), 1)) for i, v in x.items() if v]
    return R, X

def run_scenarios(d, T, l, m, typ, Pl, Pm, cfg, Ks, r1=True):
    """P0-P3 cho 19 kịch bản, mỗi số trụ trong Ks. Mức giảm ở trạm nguồn (cut) và mức giảm ròng (net, đã trừ quá tải mới ở trạm nhận) cùng chia cho P0. Kế hoạch lập trên tháng l (sau điều phối), đánh giá trên tháng m, xét lại gợi ý với sức chứa mới."""
    base = eligible(T, cfg, typ); S = pos(d, T, base); cap = d.cap; H0m = load_of(d, m, S); t0 = total(H0m, cap, cfg); others = [j for j in range(len(cap)) if d.typ[j] == typ and j not in S]
    hm = lambda V: hourly(V, cfg['valid_marks']); rec = lambda h: sum(over(h[:, j], cap[j], cfg['high_busy']) for j in others); g0 = None
    SC = scenarios(cfg); L = [(r.scenario_id, r.policy, r.accept_rate, r.stay_level, getattr(r, f'stay_h_{typ}')) for r in SC.itertuples()]
    if r1: L += [(f'R1-{a:.0%}-{s}', 'R1', a, s, h) for a in cfg['accept_rates'] for s, h in zip(('ngan', 'vua', 'dai'), cfg['stay_h'][typ])]
    sl, al, res, la = [], [], [], []
    h0 = hm(d.busy[month(m, 1)]); g0 = rec(h0); X2 = {}
    for sid, pol, a, lev, stay in L:
        V, sp = simulate(d, l, S, pol, a, stay, cfg, Pl); hl = hm(V)
        with np.errstate(invalid='ignore'): bd = any_day(hl >= cfg['high_busy'] * cap - 1e-9)
        ok = eligible(T, cfg, typ, bd); E = [i for i in S if ok[i]]
        for i in S: sl.append(dict(month=l, scenario_id=sid, station_id=int(d.ids[i]), type=typ, eligible=bool(ok[i]), busy_days_after=int(bd[i]), reason='đủ điều kiện' if ok[i] else 'sau điều phối còn dưới 8 ngày bận cao'))
        la.append((sid, hl)); V1, s1 = simulate(d, m, S, pol, a, stay, cfg, Pm); h1 = hm(V1); f = lambda h, y: total({i: h[:, i] for i in S}, cap, cfg, y); pct = lambda v: round(100 * v / t0, 2) if t0 else 0.
        sc = {'ban_nhat': {i: np.nanmean(hl[:, i]) / cap[i] for i in E}, 'hay_ban_nhat': {i: np.nansum(hl[:, i] >= cfg['high_busy'] * cap[i] - 1e-9) for i in E}}
        for K in Ks:
            x = {i: v for i, v in allocate({i: hl[:, i] for i in E}, cap, K, cfg).items() if v}; x2 = X2.setdefault(K, x)            # kịch bản đầu là S00: không ai đổi trạm
            for nm, y in [(k, by_rank(v, cap, K, cfg)) for k, v in sc.items()] + [('toi_uu', x)]:
                al += [dict(month=l, scenario_id=sid, type=typ, k_total=K, method=nm, station_id=int(d.ids[i]), x_add=int(v)) for i, v in y.items() if v]
            V3, s3 = simulate(d, m, S, pol, a, stay, cfg, Pm, add=x); h3 = hm(V3); c1, c2, c3 = t0 - f(h1, None), t0 - f(h0, x2), t0 - f(h3, x); n1, n3 = rec(h1) - g0, rec(h3) - g0
            res.append(dict(plan_month=l, eval_month=m, type=typ, scenario_id=sid, policy=pol, accept_rate=a, stay_level=lev, k=K, candidates=s1['candidates'], moved=round(s1['moved'], 1), P0=round(t0, 1), P1_cut_pct=pct(c1), P2_cut_pct=pct(c2), P3_cut_pct=pct(c3),
                            P1_receiver_new_pct=pct(n1), P3_receiver_new_pct=pct(n3), P1_net_pct=pct(c1 - n1), P2_net_pct=pct(c2), P3_net_pct=pct(c3 - n3), P3_candidates=s3['candidates'], piles_moved_vs_S00=sum(max(0, x.get(i, 0) - x2.get(i, 0)) for i in S)))
    return pd.DataFrame(sl), pd.DataFrame(al), pd.DataFrame(res), la

def stability(al, S_ids, l, typ, K, n=19):
    """Đếm từ bảng allocation tại đúng một số K, không gán tay."""
    a = al[(al.k_total == K) & (al.method == 'toi_uu') & al.scenario_id.str.match(r'^S\d\d$') & (al.x_add > 0)].groupby('station_id').scenario_id.nunique().reindex(S_ids, fill_value=0)
    return pd.DataFrame(dict(month=l, station_id=a.index, type=typ, k_total=K, times_selected=a.values, n_scenarios=n, group=np.where(a == n, 'uu_tien_khao_sat', np.where(a > 0, 'phu_thuoc_kich_ban', 'chua_uu_tien'))))

# ---------- Nhiều khách cùng lúc ----------
def crowd(d, m, S, cfg, ks=(1, 2, 3, 5, 10), n_times=300):
    """k khách cùng hỏi ở MỖI trạm nguồn đang kín. So gần nhất, xếp hạng không trừ suất, xếp hạng có trừ suất, tối ưu. Kiểm bằng dữ liệu 30 phút sau."""
    nb = near(d, m); s = month(m, 1); B, pr = d.busy[s], d.price[s]; cap = d.cap; L = cfg['travel_min'] // 5; q = data.TIME[s].minute % 15 == 0; full = (B[:, S] >= cap[S] - 1e-9) & q[:, None]; U = np.flatnonzero(full.any(1)); U = U[U + L < len(B)]; U = U[np.linspace(0, len(U) - 1, min(n_times, len(U))).astype(int)]; R = []
    for k in ks:
        st = {n: np.zeros(6) for n in ('gan_nhat', 'xep_hang_khong_tru', 'xep_hang_co_tru', 'toi_uu')}
        for u in U:
            src = [S[c] for c in np.flatnonzero(full[u])]; go = {n: [] for n in st}; Q = Quota(len(cap), L); z = np.zeros(len(cap)); ask = [i for _ in range(k) for i in src]
            for i in ask:
                j, km = nb[i]; w = np.flatnonzero(B[u, j] < cap[j]); go['gan_nhat'].append((i, j[w[0]], km[w[0]]) if len(w) else None)
                for n, h in (('xep_hang_khong_tru', z), ('xep_hang_co_tru', Q.held)):
                    a, _, kk = recommend_station(i, B[u], pr[u], h, cap, nb[i], cfg, d.unloaded[i]); go[n].append((i, a, kk) if a >= 0 else None)
                    if n == 'xep_hang_co_tru' and a >= 0: Q.take(u, a)
            E = []; room = {}
            for c, i in enumerate(src):
                for j, km in zip(*nb[i]):
                    r = np.floor(cfg['receiver_cap'] * cap[j] - B[u, j] + 1e-9) if not np.isnan(B[u, j]) else 0
                    if r >= 1: room[j] = r; E.append((c, j, km + 10 * (pr[u, j] > pr[u, i] + 1e-9)))
            if E:
                J = list(room); A = np.zeros((len(src) + len(J), len(E)))
                for e, (c, j, _) in enumerate(E): A[c, e] = 1; A[len(src) + J.index(j), e] = 1
                x = linprog([w - 1000 for *_, w in E], A_ub=A, b_ub=[k] * len(src) + [room[j] for j in J], bounds=(0, None), method='highs').x
                for (c, j, w), v in zip(E, np.round(x).astype(int)): go['toi_uu'] += [(src[c], j, w % 10)] * v
            for n, g in go.items():
                g = [x for x in g if x]; c = pd.Series([x[1] for x in g], dtype=int).value_counts(); st[n][0] += len(ask); st[n][1] += len(g)
                for j, v in c.items():
                    b = B[u + L, j]
                    if np.isnan(b): continue
                    st[n][2] += v; st[n][3] += min(v, max(0, cap[j] - b)); st[n][4] += v * (b + v < cfg['high_busy'] * cap[j] - 1e-9)
                st[n][5] += sum(pr[u, x[1]] > pr[u, x[0]] + 1e-9 for x in g)
        R += [dict(month=m, guests_per_station=k, method=n, asked=int(a), has_receiver_pct=round(100 * b / a, 1), arrive_with_space_pct=round(100 * e / max(c, 1), 1), receiver_below80_pct=round(100 * f / max(c, 1), 1), pricier_pct=round(100 * p / max(b, 1), 1)) for n, (a, b, c, e, f, p) in st.items()]
    return R
