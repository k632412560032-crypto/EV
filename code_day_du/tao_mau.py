"""Tạo dữ liệu GIẢ nhỏ để dựng giao diện và nghiệm thu từng module. Đầu vào là giả, mọi bảng sau đó do chính các hàm của dự án tính ra.
Không dùng số ở đây trong báo cáo. Chạy: python tao_mau.py   (ghi vào khung/mau/ và khung/mau_goc/)"""
from types import SimpleNamespace
import numpy as np, pandas as pd
from evchargeflow import load_config, ROOT, data, actions
from evchargeflow import tables as tb, diagnose, evaluate as ev
from evchargeflow.contract import check, check_links
from evchargeflow.data import hourly, month
from evchargeflow.forecast import features
CFG = load_config(); K = 2; PREV, PLAN, EVAL = '2022-11', '2022-12', '2023-01'; data.set_period('2022-11-01', '2023-01-31 23:55')
# mã: (số trụ, loại, mức bận nền, biên độ trong ngày, phần trụ bận đang sạc, giá, vị trí km)
S = {9001: (8, 'slow', .78, .30, .95, 1.2, 0), 9002: (10, 'slow', .60, .28, .9, 1.3, .6), 9003: (20, 'slow', .97, .0, .03, 1.1, 1.0), 9004: (12, 'slow', .40, .15, .95, 1.2, .9), 9005: (16, 'slow', .35, .15, .95, 1.4, .3), 9006: (11, 'slow', .68, .31, .95, 1.1, 1.7), 9007: (9, 'slow', .55, .31, .95, 1.2, 1.5),
     9011: (6, 'fast', .76, .30, .97, 1.6, 0), 9012: (10, 'fast', .9, .0, .7, 1.5, .8), 9013: (20, 'fast', .55, .22, .97, 1.7, .5), 9014: (10, 'fast', .5, .2, .9, 1.6, 1.2), 9015: (8, 'slow', .5, .2, .95, 1.3, 2.9)}

def build(seed=7, raw=False):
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
    if raw: return ids, cap, typ, busy, ch
    busy[data.bad_marks(CFG)] = np.nan; ch[np.isnan(busy)] = np.nan; ch = data.clean_charging(busy, ch, CFG['charging_tol']); nb = {k: None for k in range(n)}
    for k, i in enumerate(ids):
        o = sorted((round(abs(S[i][6] - S[j][6]), 3), m) for m, j in enumerate(ids) if m != k and S[j][1] == S[i][1] and abs(S[i][6] - S[j][6]) <= CFG['radius_km']); nb[k] = (np.array([m for _, m in o], int), np.array([q for q, _ in o]))
    return SimpleNamespace(ids=ids, pos={i: k for k, i in enumerate(ids)}, cap=cap, typ=typ, busy=busy, charging=ch, price=np.tile([S[i][5] for i in ids], (len(data.TIME), 1)), h_busy=hourly(busy), h_charge=hourly(ch), hours=data.TIME[::12], nb=nb, unloaded=dict.fromkeys(nb, ()),
                           info=pd.DataFrame(dict(latitude=22.54, longitude=[114.05 + S[i][6] * .0097 + (.1 if S[i][1] == 'fast' else 0) for i in ids])))

def fake_p(d, m, seed=3):
    r = np.random.default_rng(seed); s = month(m, 1); z = d.busy[s] >= d.cap; p = np.clip(np.where(z, .68, .12) + r.normal(0, .12, z.shape), 0, 1).round(3); p[np.isnan(d.busy[s])] = np.nan; return {k: p[:, k] for k in range(len(d.cap))}

def make():
    d = build(); LAB = {m: diagnose.label_month(d, m, CFG) for m in data.MONTHS}; L = LAB[PLAN]; diagnose.block(d, LAB); P = {m: {k: v.round(4) for k, v in fake_p(d, m, n).items()} for m, n in ((PREV, 2), (PLAN, 3), (EVAL, 4))}; a, b = month(PREV, 1).start, month(EVAL, 1).start + 14 * 288; t = {}
    t['stations'] = tb.stations(d, CFG); t['neighbors'] = tb.neighbors(d); t['panel_5min'] = tb.panel_5min(d, slice(a, b)); t['panel_hourly'] = tb.panel_hourly(d, slice(a // 12, b // 12)); t['labels_monthly'] = pd.concat([LAB[m][tb.LABEL_COLS] for m in (PREV, PLAN)], ignore_index=True).round(4); al = list(range(len(d.ids)))
    t['forecast'] = pd.concat([tb.forecast(d, month(m, 1), al, P[m], CFG, 'du_lieu_gia') for m in P], ignore_index=True); w = slice(month(PLAN, 1).start, month(PLAN, 1).start + 3 * 288)
    t['suggestions'] = tb.suggestions(d, w, al, P[PLAN], CFG); t['scenarios'] = ev.scenarios(CFG); O = {k: [] for k in ('sl', 'al', 'rs', 'la', 'st')}
    for ty in ('slow', 'fast'):
        sl, x, rs, la = ev.run_scenarios(d, L, PLAN, EVAL, ty, P[PLAN], P[EVAL], CFG, (1, K, 3, 4), r1=False); O['sl'].append(sl); O['al'].append(x); O['rs'].append(tb.sim_result(rs)); O['la'].append(tb.load_after(la, d, PLAN, tb.touched(la, ev.pos(d, L, diagnose.eligible(L, CFG, ty))))); O['st'].append(ev.stability(x, sl.station_id.unique(), PLAN, ty, K))
    for a, b in (('sl', 'shortlist'), ('al', 'allocation'), ('rs', 'sim_result'), ('la', 'load_after'), ('st', 'stability')): t[b] = pd.concat(O[a], ignore_index=True)
    t['k_curve'] = tb.k_curve([r for ty in ('slow', 'fast') for r in ev.rounds(d, LAB, ty, CFG, range(7))[0]]); t['alt_radius'] = pd.concat([actions.alternatives(d, m, [k for k in al if d.cap[k] >= CFG['min_piles']], CFG)[0] for m in (PREV, PLAN)], ignore_index=True).round(4)
    t['actions'] = actions.build_actions(L, t['alt_radius'][t['alt_radius'].month == PLAN], t['stability'], t['allocation'], CFG, after=actions.remaining(t['shortlist'], t['load_after'], dict(zip(L.station_id, L.capacity)), CFG))
    run = {m: dict(enumerate(features(d, al, CFG['travel_min'] // 5)[0]['run'][month(m, 1)].T)) for m in (PREV, PLAN)}; src = ev.pos(d, LAB[PREV], diagnose.eligible(LAB[PREV], CFG, 'slow')); A, _ = ev.advice_moments(d, PREV, src, P[PREV], run[PREV], CFG)
    t['chon_nguong'] = pd.DataFrame(ev.pick_table(A, PREV, CFG)); mn = t['chon_nguong'].set_index('in_use').minutes_full[True]; t['loi_khuyen'] = pd.DataFrame([x for m, r in ((PREV, 'chon_nguong'), (PLAN, 'danh_gia')) for x in ev.advice_table(d, {m: LAB[m] for m in (PREV, PLAN)}, m, P[m], run[m], CFG, mn, r)[0]])
    t['nhieu_khach'] = pd.DataFrame(ev.crowd(d, PLAN, src, CFG, n_times=60)); return t

def write_raw(out):
    """Dữ liệu gốc giả, cùng dạng thư mục với UrbanEV, để người làm M1 tự kiểm. Chạy M1 trên thư mục này phải ra đúng stations, neighbors, panel_5min, panel_hourly trong mau/."""
    ids, cap, typ, busy, ch = build(raw=True); R = out / '20220901-20230228_station-raw'; (R / 'charge_5min').mkdir(parents=True, exist_ok=True); slow = typ == 'slow'; n = len(ids); w = slice(None, month(EVAL, 1).start + 31 * 288)
    pd.DataFrame(dict(station_id=ids, longitude=[114.05 + S[i][6] * .0097 + (.1 if S[i][1] == 'fast' else 0) for i in ids], latitude=22.54, slow_count=np.where(slow, cap, 0).astype(int), fast_count=np.where(slow, 0, cap).astype(int), charge_count=cap.astype(int), TAZID=1)).to_csv(R / 'station_information.csv', index=False)
    D = np.array([[abs(S[i][6] - S[j][6]) * 1000 + (10000 if S[i][1] != S[j][1] else 0) for j in ids] for i in ids]).round(1); pd.DataFrame(D, pd.Index(ids, name='ID'), ids).to_csv(R / 'station_distance.csv')
    for k, i in enumerate(ids):
        b, e = busy[w, k], ~np.isnan(busy[w, k]); pd.DataFrame(dict(time=data.TIME[w], busy=b, idle=cap[k] - b, s_price=np.where(e, .6, np.nan), e_price=np.where(e, round(S[i][5] - .6, 2), np.nan), duration=ch[w, k] / 12)).to_csv(R / f'charge_5min/{i}.csv', index=False, float_format='%.6g')

if __name__ == '__main__':
    t = make(); out = ROOT.parent / 'khung/mau'; out.mkdir(exist_ok=True)
    for f in out.glob('*.csv*'): f.unlink()
    for n, x in t.items(): check(n, x).to_csv(out / f'{n}.csv{".gz" if len(x) > 50000 else ""}', index=False, compression=dict(method='gzip', mtime=0) if len(x) > 50000 else None)
    write_raw(ROOT.parent / 'khung/mau_goc')
    e = check_links(t); assert not e, e
    print({n: len(x) for n, x in t.items()}); print(t['labels_monthly'][['station_id', 'label', 'check_group', 'busy_days', 'reason']].to_string()); print(t['stability'].to_string()); print(t['actions'][['station_id', 'code', 'evidence', 'x_add_min', 'x_add_max']].to_string()); print(t['suggestions'].groupby(['policy', 'action', 'receiver_status']).size()); print(t['sim_result'].groupby(['type', 'plan']).value.agg(['min', 'max']))
