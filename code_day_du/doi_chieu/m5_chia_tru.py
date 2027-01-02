from doi_chieu.chung import *
from evchargeflow.optimize import allocate, by_rank, over
from evchargeflow.common import scenarios
def run(vao, cfg):
    st = vao['stations'].set_index('station_id'); cap = st.capacity.astype(float).to_dict(); L = nhan(vao); hb = cfg['high_busy']; la = vao['load_after']; la = la.assign(month=la.time.dt.strftime('%Y-%m')); H = vao['panel_hourly']; H = H.assign(month=H.time.dt.strftime('%Y-%m')); sl, al, sb, ac, K = [], [], [], [], cfg['k_default']; prev = None
    for l, m in cfg['ky']['vong']:
        T = L[l]; zs = []
        for ty in ('slow', 'fast'):
            S = T.station_id[diagnose.eligible(T, cfg, ty)].tolist(); g = la[(la.month == l) & la.station_id.isin(S)]
            for sid in vao['scenarios'].scenario_id:
                X = {i: x.sort_values('time').busy_mean.to_numpy() for i, x in g[g.scenario_id == sid].groupby('station_id')}; hi = {i: X[i] >= hb * cap[i] - 1e-4 for i in S}; bd = {i: int(hi[i].reshape(-1, 24).any(1).sum()) for i in S}; E = [i for i in S if bd[i] >= cfg['repeat_days']]
                sl += [dict(month=l, scenario_id=sid, station_id=i, type=ty, eligible=i in E, busy_days_after=bd[i], reason='đủ điều kiện' if i in E else 'sau điều phối còn dưới 8 ngày bận cao') for i in S]
                for k in cfg['k_grid']:
                    for nm, x in (('ban_nhat', by_rank({i: np.nanmean(X[i]) / cap[i] for i in E}, cap, k, cfg)), ('hay_ban_nhat', by_rank({i: hi[i].sum() for i in E}, cap, k, cfg)), ('toi_uu', allocate({i: X[i] for i in E}, cap, k, cfg))): al += [dict(month=l, scenario_id=sid, type=ty, k_total=k, method=nm, station_id=i, x_add=int(v)) for i, v in x.items() if v]
            zs.append(ev.stability(pd.DataFrame(al).query('month == @l and type == @ty'), S, l, ty, K))
        z = pd.concat(zs, ignore_index=True); sb.append(z); a = pd.DataFrame(al); s = pd.DataFrame(sl); ac.append(actions.build_actions(T, vao['alt_radius'][vao['alt_radius'].month == l], z, a[a.month == l], cfg, prev, actions.remaining(s[s.month == l], la[la.month == l], cap, cfg))); prev = z
    d = SimpleNamespace(ids=st.index.to_numpy(), pos={i: k for k, i in enumerate(st.index)}, cap=st.capacity.to_numpy(float)); w = H.pivot(index='time', columns='station_id', values='busy_mean').reindex(columns=st.index); data.set_period(w.index[0], w.index[-1].to_period('M').end_time.floor('5min')); d.h_busy = w.reindex(data.TIME[::12]).to_numpy()
    R = [r for ty in ('slow', 'fast') for r in ev.rounds(d, L | {x: None for x in data.MONTHS if x not in L}, ty, cfg, range(cfg['k_curve_max'] + 1))[0]]; return dict(shortlist=pd.DataFrame(sl), allocation=pd.DataFrame(al), stability=pd.concat(sb, ignore_index=True), k_curve=tb.k_curve(R), actions=pd.concat(ac, ignore_index=True))
