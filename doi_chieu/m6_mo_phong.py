from doi_chieu.chung import *
from evchargeflow.simulate import simulate
from evchargeflow.optimize import over
def run_m6a(vao, cfg):
    d = dung(vao, cfg); L = nhan(vao); khoa(d, L, cfg); R = []
    for l, _ in cfg['ky']['vong']:
        T, P, s = L[l], du_bao(vao, d, l), month(l)
        for ty in ('slow', 'fast'):
            S = ev.pos(d, T, diagnose.eligible(T, cfg, ty)); H = {r.scenario_id: hourly(simulate(d, l, S, r.policy, r.accept_rate, getattr(r, f'stay_h_{ty}'), cfg, P)[0], cfg['valid_marks']) for r in vao['scenarios'].itertuples()}
            keep = [k for k in range(len(d.ids)) if k in S or any((np.nan_to_num(h[:, k]) != np.nan_to_num(H['S00'][:, k])).any() for h in H.values())]
            R += [pd.DataFrame(dict(scenario_id=i, time=np.repeat(d.hours[s], len(keep)), station_id=np.tile(d.ids[keep], len(h)), busy_mean=h[:, keep].ravel().round(4))) for i, h in H.items()]
    return dict(load_after=pd.concat(R, ignore_index=True))
def run_m6b(vao, cfg):
    d = dung(vao, cfg); L = nhan(vao); khoa(d, L, cfg); A = vao['allocation']; A = A[A.method == 'toi_uu']; hb = cfg['high_busy']; R = []
    for l, m in cfg['ky']['vong']:
        T, P, B = L[l], du_bao(vao, d, m), d.busy[month(m, 1)]
        for ty in ('slow', 'fast'):
            S = ev.pos(d, T, diagnose.eligible(T, cfg, ty)); O = [k for k in range(len(d.ids)) if d.typ[k] == ty and k not in S]; hm = lambda V: hourly(V, cfg['valid_marks']); src = lambda h, x={}: sum(over(h[:, k], d.cap[k] + x.get(k, 0), hb) for k in S); rec = lambda h: sum(over(h[:, k], d.cap[k], hb) for k in O)
            h0 = hm(B); t0, g0 = src(h0), rec(h0); pc = lambda v: round(100 * v / t0, 2) if t0 else 0.; add = lambda i, k: {d.pos[r.station_id]: r.x_add for r in A[(A.month == l) & (A.type == ty) & (A.scenario_id == i) & (A.k_total == k)].itertuples()}
            for r in vao['scenarios'].itertuples():
                q = (d, m, S, r.policy, r.accept_rate, getattr(r, f'stay_h_{ty}'), cfg, P); V, s1 = simulate(*q); h1 = hm(V); c1 = t0 - src(h1); res = [('P0', 0, 0., 0., 0.), ('P1', 0, pc(c1), pc(c1 - rec(h1) + g0), s1['candidates'])]
                for k in cfg['k_grid']: x = add(r.scenario_id, k); V, s3 = simulate(*q, add=x); h3 = hm(V); c2, c3 = t0 - src(h0, add('S00', k)), t0 - src(h3, x); res += [('P2', k, pc(c2), pc(c2), 0.), ('P3', k, pc(c3), pc(c3 - rec(h3) + g0), s3['candidates'])]
                R += [dict(plan_month=l, eval_month=m, type=ty, scenario_id=r.scenario_id, plan=p, k_total=k, metric=n, value=v, evidence='mo_phong') for p, k, a, b, c in res for n, v in (('giam_tru_gio_vuot_80_pct', a), ('giam_rong_tru_gio_vuot_80_pct', b), ('luot_ung_vien', c))]
    return dict(sim_result=pd.DataFrame(R))
