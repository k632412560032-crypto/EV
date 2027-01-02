"""Chạy lại toàn bộ kết quả chính thức: python run_all.py <thư mục UrbanEVDataset> [thư mục đệm]. Kết quả ghi vào ket_qua/, hình vào hinh/."""
import sys, time, multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, pandas as pd
from evchargeflow import load_config, ROOT, data, diagnose, evaluate as ev
from evchargeflow.data import MONTHS, TIME, month
from evchargeflow.forecast import fit_predict
from evchargeflow.optimize import allocate, allocate_milp, over

CFG = load_config(); SRC = sys.argv[1]; CACHE = sys.argv[2] if len(sys.argv) > 2 else str(ROOT / '.dem'); OUT = ROOT / 'ket_qua'; BIG = Path(CACHE) / 'bang'; K = CFG['k_default']
d = LAB = None
def init():
    global d, LAB
    if d is not None: return                                       # Linux, macOS: tiến trình con dùng chung bộ nhớ
    d = data.load(SRC, CFG, CACHE); LAB = {m: diagnose.label_month(d, m, CFG) for m in MONTHS}
def both(T): return ev.pos(d, T, diagnose.eligible(T, CFG))

def job_eda(_):
    R = [r for m in MONTHS for t in ('slow', 'fast') for r in ev.top_n(LAB[m], m, t, CFG)]; S = [r for l, m in zip(MONTHS, MONTHS[1:]) for t in ('slow', 'fast') for r in ev.screening(d, LAB[l], LAB[m], l, m, t, CFG, K)]
    F = []                                                         # cờ tháng trước còn lặp lại tháng sau không
    for l, m in zip(MONTHS, MONTHS[1:]):
        a, b = LAB[l], LAB[m]; u = (a.type != 'mixed') & (a.capacity >= CFG['min_piles']); f = u & (a.label == 'can_kiem_tra'); k = f & (b.label != 'mat_tin_hieu'); F.append(dict(month=l, next_month=m, flagged=int(f.sum()), still_has_data=int(k.sum()), flagged_again=int((k & (b.label == 'can_kiem_tra')).sum()),
             slow=int((f & (a.type == 'slow')).sum()), fast=int((f & (a.type == 'fast')).sum()), almost_none=int((f & (a.check_group == 'gan_nhu_khong_sac')).sum()), by_low_charge=int((f & (a.low_charge_days >= 8)).sum()), by_frozen=int((f & (a.longest_frozen_h >= 24)).sum()), only_frozen=int((k & (a.low_charge_days < 8)).sum()), only_frozen_again=int((k & (a.low_charge_days < 8) & (b.label == 'can_kiem_tra')).sum())))
    six = [1392, 2275, 2446, 2449, 2646, 2652]; s = slice(data.TIME[::12].searchsorted(pd.Timestamp('2022-11-15')), data.TIME[::12].searchsorted(pd.Timestamp('2022-12-21'))); D = []
    for i in six:
        k = d.pos[i]; g = pd.DataFrame(dict(date=d.hours[s].date, b=d.h_busy[s, k], q=d.h_charge[s, k])).dropna().groupby('date').sum(); n = pd.Series(d.h_busy[s, k], d.hours[s].date).groupby(level=0).count()
        D += [dict(station_id=i, capacity=int(d.cap[k]), date=x, hours=int(n[x]), busy_rate=round(r.b / n[x] / d.cap[k], 4), charge_ratio=round(r.q / r.b, 4) if r.b else None) for x, r in g.iterrows()]
    return dict(eda_top_n=R, eda_sang_loc=S, eda_co_lap_lai=F, eda_sau_tram=D, nhan_theo_thang=pd.concat(LAB.values()).round(4))

def job_rounds(t):
    R, X = ev.rounds(d, LAB, t, CFG); D = []
    def add(name, lev, cfg, labs, dd=None):
        r, x = ev.rounds(dd or d, labs, t, cfg, (K,)); r = pd.DataFrame(r); p = r.pivot(index='eval_month', columns='method', values='cut_pct'); xs = [sorted(z['station_id'] for z in x if z['plan_month'] == '2023-01' and z['method'] == 'toi_uu')]
        D.append(dict(type=t, parameter=name, level=lev, candidates_jan=int(r[r.plan_month == '2023-01'].candidates.iloc[0]), **{f'avg_{c}': round(p[c].mean(), 2) for c in p}, rounds_optimal_best=int((p.toi_uu >= p[['ban_nhat', 'hay_ban_nhat']].max(axis=1) - 1e-9).sum()), jan_stations=' '.join(map(str, xs[0]))))
    for v in (.25, .5, 1.): add('max_add_share', v, CFG | dict(max_add_share=v), LAB)
    for v in (.5, .7, .8, .9): add('survey_coverage', v, CFG | dict(survey_coverage=v), LAB)
    for v in (.05, .2, .4, .5, .6):
        c = CFG | dict(low_charge=v); add('low_charge', v, c, {m: diagnose.label_month(d, m, c) for m in MONTHS})
    d2 = data.load(SRC, CFG, CACHE, drop_0912=False); add('giu_khoang_09_12', 'co', CFG, {m: diagnose.label_month(d2, m, CFG) for m in MONTHS}, d2)
    M = []                                                         # kiểm tra chéo bằng quy hoạch nguyên
    for l in ('2022-12', '2023-01'):
        H = ev.load_of(d, l, ev.pos(d, LAB[l], diagnose.eligible(LAB[l], CFG, t))); g = allocate(H, d.cap, K, CFG); _, f = allocate_milp(H, d.cap, K, CFG); M.append(dict(type=t, plan_month=l, greedy_over80=round(ev.total(H, d.cap, CFG, g), 4), milp_over80=round(f, 4)))
    return dict(chia_tru_vong=R, chia_tru_tram=X, do_nhay_chia_tru=D, doi_chieu_milp=M)

def prob(m):
    """Model của tháng m học trên các trạm đủ điều kiện ở tháng trước. Dự báo cho mọi trạm một loại trụ, từ 5 trụ, có ngày bận cao."""
    prev = MONTHS[MONTHS.index(m) - 1]; tr = both(LAB[prev]); T = LAB[m]; U = [k for k in range(len(d.cap)) if d.typ[k] != 'mixed' and d.cap[k] >= CFG['min_piles'] and (T.busy_days[k] > 0 or LAB[prev].busy_days[k] > 0)]
    p, run = fit_predict(d, m, tr, U, CFG); np.savez(f'{CACHE}/p_{m}.npz', st=U, p=p.astype('float32'), run=run.astype('float32')); return {}
def getp(m):
    z = np.load(f'{CACHE}/p_{m}.npz'); p, r = z['p'].astype(float), z['run']; return {k: p[:, n] for n, k in enumerate(z['st'])}, {k: r[:, n] for n, k in enumerate(z['st'])}

def job_advice(a):
    m, t = a; prev = MONTHS[MONTHS.index(m) - 1]; P, run = getp(m); T = LAB[prev]; S = ev.pos(d, T, diagnose.eligible(T, CFG, t)); out = dict(loi_khuyen=[], co_noi_nhan=[], canh_bao_con_cho=[], tran_tram_nhan=[])
    few = ev.pos(d, T, (T.type == t) & (T.capacity >= CFG['min_piles']) & (T.label == 'theo_doi') & (T.coverage >= CFG['survey_coverage'])); tag = dict(month=m, type=t)
    for nm, Z in (('tram_xet_mo_rong', S), ('tram_theo_doi', few)):
        A, c = ev.advice_moments(d, m, Z, P, run, CFG); out['co_noi_nhan'].append(dict(**tag, scope=nm, stations=len(Z), **c, available_pct=round(100 * c['available'] / max(c['full'], 1), 1), unknown_pct=round(100 * c['unknown'] / max(c['full'], 1), 1)))
        if len(A): out['loi_khuyen'] += [dict(**tag, scope=nm, **r) for r in ev.policies_quality(A, CFG)]
    out['canh_bao_con_cho'].append(dict(**tag, stations=len(S), **ev.risk_when_free(d, m, S, P, CFG)))
    for v in (.7, .75, .8):
        A, c = ev.advice_moments(d, m, S, P, run, CFG | dict(receiver_cap=v)); out['tran_tram_nhan'].append(dict(**tag, receiver_cap=v, available_pct=round(100 * c['available'] / max(c['full'], 1), 1), median_km=round(A.km.median(), 2) if len(A) else None, pricier_pct=round(100 * A.pricier.mean(), 1) if len(A) else None))
    return out

def job_scen(a):
    l, m, t = a; T = LAB[l]; sl, al, rs, la = ev.run_scenarios(d, T, l, m, t, getp(l)[0], getp(m)[0], CFG, K); S = [int(d.ids[i]) for i in ev.pos(d, T, diagnose.eligible(T, CFG, t))]; BIG.mkdir(exist_ok=True, parents=True)
    touched = [j for j in range(len(d.cap)) if any((np.nan_to_num(h[:, j]) != np.nan_to_num(la[0][1][:, j])).any() for _, h in la) or int(d.ids[j]) in S]; s = month(l)
    pd.concat([pd.DataFrame(dict(scenario_id=sid, time=np.repeat(d.hours[s], len(touched)), station_id=np.tile(d.ids[touched], h.shape[0]), busy_mean=h[:, touched].ravel().round(4))) for sid, h in la if sid[0] == 'S']).to_csv(BIG / f'load_after_{l}_{t}.csv.gz', index=False)
    return dict(ds_xet=sl, phan_bo=al, kich_ban=rs, on_dinh=ev.stability(al, S, l, t))
def job_crowd(m): return dict(nhieu_khach=ev.crowd(d, m, ev.pos(d, LAB[MONTHS[MONTHS.index(m) - 1]], diagnose.eligible(LAB[MONTHS[MONTHS.index(m) - 1]], CFG, 'slow')), CFG, n_times=200))

if __name__ == '__main__':
    t0 = time.time(); OUT.mkdir(exist_ok=True); init(); res = {}                    # nạp một lần để tạo file đệm
    fork = 'fork' in mp.get_all_start_methods(); ctx = mp.get_context('fork' if fork else 'spawn')   # Windows: mỗi tiến trình nạp riêng nên chỉ dùng 2
    with ProcessPoolExecutor(4 if fork else 2, initializer=init, mp_context=ctx) as ex:
        list(ex.map(prob, MONTHS[3:])); print('dự báo', round(time.time() - t0), 's', flush=True)
        fs = [ex.submit(job_scen, (l, m, t)) for l, m in (('2023-01', '2023-02'), ('2022-12', '2023-01')) for t in ('slow', 'fast')] + [ex.submit(job_rounds, t) for t in ('slow', 'fast')] + [ex.submit(job_advice, (m, t)) for m in MONTHS[3:] for t in ('slow', 'fast')] + [ex.submit(job_eda, 0)] + [ex.submit(job_crowd, m) for m in MONTHS[4:]]
        for f in fs:
            for k, v in f.result().items(): res.setdefault(k, []).append(v if isinstance(v, pd.DataFrame) else pd.DataFrame(v))
    for k, v in res.items(): pd.concat([x for x in v if len(x)], ignore_index=True).to_csv(OUT / f'{k}.csv', index=False)
    from evchargeflow import report; report.main()
    print('xong', round(time.time() - t0), 's')
