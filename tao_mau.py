"""Tạo dữ liệu GIẢ nhỏ để dựng giao diện và nghiệm thu từng module. Đầu vào là giả, mọi bảng sau đó do chính các hàm của dự án tính ra.
Không dùng số ở đây trong báo cáo. Chạy: python tao_mau.py   (ghi vào mau/)"""
from types import SimpleNamespace
import numpy as np, pandas as pd
from evchargeflow import load_config, ROOT, data, actions
from evchargeflow import tables as tb, diagnose, evaluate as ev
from evchargeflow.contract import check, check_links
from evchargeflow.data import hourly, month
CFG = load_config(); K = 2; PREV, PLAN, EVAL = '2022-11', '2022-12', '2023-01'; data.set_period('2022-11-01', '2023-01-31 23:55')
# mã: (số trụ, loại, mức bận nền, biên độ trong ngày, phần trụ bận đang sạc, giá, vị trí km)
S = {9001: (8, 'slow', .78, .30, .95, 1.2, 0), 9002: (10, 'slow', .60, .28, .9, 1.3, .6), 9003: (20, 'slow', .97, .0, .03, 1.1, 1.0), 9004: (12, 'slow', .40, .15, .95, 1.2, .9), 9005: (16, 'slow', .35, .15, .95, 1.4, .3), 9006: (11, 'slow', .68, .31, .95, 1.1, 1.7), 9007: (9, 'slow', .55, .31, .95, 1.2, 1.5),
     9011: (6, 'fast', .76, .30, .97, 1.6, 0), 9012: (10, 'fast', .9, .0, .7, 1.5, .8), 9013: (20, 'fast', .55, .22, .97, 1.7, .5), 9014: (10, 'fast', .5, .2, .9, 1.6, 1.2), 9015: (8, 'slow', .5, .2, .95, 1.3, 2.9)}

def build(seed=7):
    """9003: bận mà gần như không sạc. 9012: số trụ bận đứng yên. 9014: tháng trước có dữ liệu, tháng này mất phần lớn. 9015: trạm mới, chỉ có dữ liệu từ 26/12. 9002: vài mốc số trụ đang sạc lớn hơn số trụ bận. 9006: bận cao sát mốc lặp lại nên phụ thuộc kịch bản. 9007: bận cao nhưng chưa lặp lại."""
    r = np.random.default_rng(seed); ids = np.array(list(S)); cap = np.array([S[i][0] for i in ids], float); typ = np.array([S[i][1] for i in ids]); n = len(ids); busy = np.full((len(data.TIME), n), np.nan); ch = busy.copy()
    p0 = month(PLAN, 1).start; w = np.arange(month(PREV, 1).start, month(EVAL, 1).start + 14 * 288); hr = data.TIME[w].hour + data.TIME[w].minute / 60
    for k, i in enumerate(ids):
        c, t, base, amp, act, *_ = S[i]; slow = np.repeat(r.normal(0, .08, len(w) // 144 + 1), 144)[:len(w)]; x = pd.Series(r.normal(0, .05, len(w))).rolling(6, min_periods=1).mean().values
        b = np.clip(np.round(np.asarray(base + amp * np.cos((hr - (2 if t == 'slow' else 19)) / 24 * 2 * np.pi) + slow + x) * c), 0, c)
        if i == 9012: b[:] = 9
        if i in (9006, 9007): q = data.TIME[w].day % (3 if i == 9006 else 7) != 0; b[q] = np.minimum(b[q], c - 3)
        if i == 9014: b[p0:p0 + 7500] = np.nan
        if i == 9015: b[:p0 + 25 * 288] = np.nan
        busy[w, k] = b; ch[w, k] = b * act
        if i == 9002: ch[p0 + 100:p0 + 104, k] = b[p0 + 100:p0 + 104] + 1
    ch = data.clean_charging(busy, ch, CFG['charging_tol']); nb = {k: None for k in range(n)}
    for k, i in enumerate(ids):
        o = sorted((abs(S[i][6] - S[j][6]), m) for m, j in enumerate(ids) if m != k and S[j][1] == S[i][1] and abs(S[i][6] - S[j][6]) <= CFG['radius_km']); nb[k] = (np.array([m for _, m in o], int), np.array([q for q, _ in o]))
    return SimpleNamespace(ids=ids, pos={i: k for k, i in enumerate(ids)}, cap=cap, typ=typ, busy=busy, charging=ch, price=np.tile([S[i][5] for i in ids], (len(data.TIME), 1)), h_busy=hourly(busy), h_charge=hourly(ch), hours=data.TIME[::12], nb=nb, unloaded=dict.fromkeys(nb, ()),
                           info=pd.DataFrame(dict(latitude=22.54, longitude=[114.05 + S[i][6] * .0097 + (.1 if S[i][1] == 'fast' else 0) for i in ids])))

def fake_p(d, m, seed=3):
    r = np.random.default_rng(seed); s = month(m, 1); z = d.busy[s] >= d.cap; p = np.clip(np.where(z, .68, .12) + r.normal(0, .12, z.shape), 0, 1).round(3); p[np.isnan(d.busy[s])] = np.nan; return {k: p[:, k] for k in range(len(d.cap))}

def make():
    d = build(); L = diagnose.label_month(d, PLAN, CFG); Pl, Pm = fake_p(d, PLAN), fake_p(d, EVAL, 4); s5 = slice(month(PLAN, 1).start, month(EVAL, 1).start + 14 * 288); t = {}
    t['stations'] = tb.stations(d, CFG); t['neighbors'] = tb.neighbors(d); t['panel_5min'] = tb.panel_5min(d, s5); t['panel_hourly'] = tb.panel_hourly(d, slice(s5.start // 12, s5.stop // 12)); t['labels_monthly'] = L[tb.LABEL_COLS].round(4)
    w = slice(month(PLAN, 1).start, month(PLAN, 1).start + 3 * 288); q = np.flatnonzero(data.TIME[w].minute % 15 == 0); B = d.busy[w]
    t['forecast'] = pd.DataFrame([(data.TIME[w][u], data.TIME[w][u] + pd.Timedelta(minutes=CFG['travel_min']), d.ids[k], bool(B[u, k] >= d.cap[k]), Pl[k][u], 'du_lieu_gia') for u in q for k in range(len(d.ids)) if B[u, k] == B[u, k]], columns=['made_at', 'arrive_at', 'station_id', 'full_now', 'p_full', 'model'])
    t['suggestions'] = tb.suggestions(d, w, range(len(d.ids)), Pl, CFG); t['scenarios'] = ev.scenarios(CFG); O = {k: [] for k in ('sl', 'al', 'rs', 'la', 'st')}
    for ty in ('slow', 'fast'):
        sl, al, rs, la = ev.run_scenarios(d, L, PLAN, EVAL, ty, Pl, Pm, CFG, (1, K, 3, 4), r1=False); O['sl'].append(sl); O['al'].append(al); O['rs'].append(tb.sim_result(rs)); O['la'].append(tb.load_after(la, d, PLAN, [k for k in range(len(d.ids)) if d.typ[k] == ty])); O['st'].append(ev.stability(al, sl.station_id.unique(), PLAN, ty, K))
    for a, b in (('sl', 'shortlist'), ('al', 'allocation'), ('rs', 'sim_result'), ('la', 'load_after'), ('st', 'stability')): t[b] = pd.concat(O[a], ignore_index=True)
    LAB = {m: diagnose.label_month(d, m, CFG) for m in data.MONTHS}; CV = [r for ty in ('slow', 'fast') for r in ev.rounds(d, LAB, ty, CFG, range(7))[0] if r['plan_month'] == PLAN]; t['k_curve'] = tb.k_curve(CV)
    t['alt_radius'] = actions.alternatives(d, PLAN, [k for k in range(len(d.ids)) if d.cap[k] >= CFG['min_piles']], CFG)[0].round(4); t['actions'] = actions.build_actions(L, t['alt_radius'], t['stability'], t['allocation'], CFG, after=actions.remaining(t['shortlist'], t['load_after'], dict(zip(L.station_id, L.capacity)), CFG))
    return t

if __name__ == '__main__':
    t = make(); out = ROOT / 'mau'; out.mkdir(exist_ok=True)
    for n, x in t.items(): check(n, x).to_csv(out / f'{n}.csv', index=False)
    e = check_links(t); assert not e, e
    print({n: len(x) for n, x in t.items()}); print(t['labels_monthly'][['station_id', 'label', 'check_group', 'busy_days', 'reason']].to_string()); print(t['stability'].to_string()); print(t['actions'][['station_id', 'code', 'evidence', 'x_add_min', 'x_add_max']].to_string()); print(t['suggestions'].groupby(['policy', 'action', 'receiver_status']).size()); print(t['sim_result'].groupby(['type', 'plan']).value.agg(['min', 'max']))
