"""Test các luật nghiệp vụ và kiểm tra chéo. Chạy: python -m pytest -q   (không cần dữ liệu UrbanEV)"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parents[1]))
from types import SimpleNamespace
import numpy as np, pandas as pd, pytest
from evchargeflow import load_config, data, diagnose, actions, evaluate as ev, tables as tb
from evchargeflow.contract import check, check_links
from evchargeflow.data import month, hourly
from evchargeflow.forecast import features
from evchargeflow.optimize import allocate, allocate_milp, by_rank, over, cap_add
from evchargeflow.simulate import simulate
from evchargeflow.suggest import decide_action, recommend_station, Quota
import tao_mau
C = load_config(); M = tao_mau.PLAN; TIME = data.TIME; W = month(M, 1)
@pytest.fixture(scope='module')
def t(): return tao_mau.make()
@pytest.fixture(scope='module')
def d(): return tao_mau.build()

def one(busy, act, cap=10, before=np.nan):
    """Một trạm, một tháng, từ mảng 5 phút."""
    b = np.full((len(TIME), 1), np.nan); b[:W.start, 0] = before; b[W, 0] = busy; q = b.copy(); q[W, 0] = b[W, 0] * np.ravel(act)
    return diagnose.label_month(SimpleNamespace(ids=np.array([1]), cap=np.array([float(cap)]), typ=np.array(['slow']), busy=b, charging=q, h_busy=hourly(b), h_charge=hourly(q)), M, C).iloc[0]
N = W.stop - W.start; wob = np.tile([8., 9.], N // 2)                 # bận từ 80%, số trụ bận luôn đổi
def test_ban_80_va_sac_50_khong_phai_it_sac(): r = one(wob, .5); assert r.busy_days == 31 and r.low_charge_days == 0 and r.label == 'ban_cao_lap_lai'
def test_ban_lien_ca_thang_nhung_co_doi_thi_van_duoc_xet(): r = one(wob, .9); assert r.label == 'ban_cao_lap_lai'           # BR-02 cũ gắn cờ trường hợp này
def test_ban_ma_it_sac_8_ngay():
    for n, lab in ((7, 'theo_doi'), (8, 'can_kiem_tra')): x = np.full(N, 1.); x[:n * 288] = wob[:n * 288]; assert one(x, .2).label == lab
def test_dung_so_24_gio():
    x = wob.copy(); x[288:576] = 9; x[287] = 8; x[576] = 8; assert one(x, .9).label == 'can_kiem_tra'
    y = x.copy(); y[430] = np.nan; assert one(y, .9).label == 'ban_cao_lap_lai'                                                  # thiếu một mốc là ngắt chuỗi
    z = np.tile([2., 3.], N // 2); z[288:900] = 5; assert one(z, .9).label == 'binh_thuong'                                   # đứng yên nhưng chưa tới 80%
def test_tram_moi_khac_tram_mat_tin_hieu():
    x = wob.copy(); x[N // 3:] = np.nan; assert one(x, .9).label == 'chua_du_lich_su'                                         # trước tháng này chưa từng có dữ liệu
    assert one(x, .9, before=5).label == 'mat_tin_hieu'
def test_do_phu_duoi_90_khong_duoc_xet(): x = wob.copy(); x[:N // 5] = np.nan; r = one(x, .9).to_frame().T; assert r.label[0] == 'ban_cao_lap_lai' and not diagnose.eligible(r, C)[0]
def test_xac_minh_binh_thuong_thi_duoc_xet_lai(d):
    a = diagnose.label_month(d, M, C); b = diagnose.label_month(d, M, C, {9012: 'binh_thuong', 9003: 'chua_ro'}); k = a.station_id == 9012
    assert not diagnose.eligible(a, C)[k].any() and diagnose.eligible(b, C)[k].all() and not diagnose.eligible(b, C)[b.station_id == 9003].any()

def test_da_sua_thi_khong_dung_thang_loi(d): b = diagnose.label_month(d, M, C, {9012: 'da_sua'}); assert not diagnose.eligible(b, C)[b.station_id == 9012].any()
def test_sac_lon_hon_ban_thi_bo_khoi_chi_so_sac():
    b = np.array([5., 0., 5., 5.]); q = data.clean_charging(b, np.array([6., 1., 5.005, -1.]), C['charging_tol']); assert np.isnan(q[[0, 1, 3]]).all() and q[2] == 5.005
    q = np.full(N, .9); x = one(wob, np.where(np.arange(N) < 288 * 10, np.nan, q)); assert x.low_charge_days == 0 and 0 <= x.charge_ratio <= 1 and x.label == 'ban_cao_lap_lai'      # thiếu số trụ sạc không phải là không sạc

def rec(b, held=None, price=(1, 1, 1)): n = len(b); return recommend_station(0, np.array(b, float), np.array(price[:n], float), np.zeros(n) if held is None else held, np.full(n, 20.), (np.arange(1, n), np.arange(1, n) * .5), C)
def test_tran_75(): assert rec([20, 14])[0] == 1; assert rec([20, 15])[:2] == (-1, 'unavailable')
def test_re_truoc_gan_sau(): assert rec([20, 5, 5], price=(1, 2, 1))[0] == 2; assert rec([20, 5, 5])[0] == 1; assert rec([20, 5, 20], price=(1, 2, 1))[0] == 1
def test_thieu_du_lieu_la_khong_ro(): assert rec([20, np.nan])[:2] == (-1, 'unknown')
def test_han_muc():
    q = Quota(3, 6); a = []
    for _ in range(3): j = rec([20, 13, 5], q.held)[0]; a.append(j); q.take(0, j)
    assert a == [1, 1, 2]; q.refuse(1); assert rec([20, 13, 5], q.held)[0] == 1; q.take(0, 1); q.tick(5); assert q.held[1] == 2; q.tick(6); assert q.held.sum() == 0
def test_nguong_khuyen_doi(): assert [decide_action(True, p, C) for p in (.60, .59, np.nan)] == ['khuyen_doi', 'co_the_co_cho', 'khuyen_doi'] and decide_action(False, .5, C) == 'hien_nguy_co' and decide_action(False, .49, C) == 'binh_thuong'

def test_chia_tru():
    r = np.random.default_rng(0); cap = {i: int(c) for i, c in enumerate(r.integers(5, 30, 8))}; H = {i: np.clip(r.normal(.8, .15, 200), 0, 1) * c for i, c in cap.items()}
    for k in (1, 5, 10, 60):
        x = allocate(H, cap, k, C); f = sum(over(H[i], cap[i] + x[i]) for i in H); assert sum(x.values()) <= k and all(x[i] <= cap_add(cap[i], C) for i in x) and abs(f - allocate_milp(H, cap, k, C)[1]) < 1e-6
        y = by_rank({i: H[i].mean() / cap[i] for i in H}, cap, k, C); assert sum(y.values()) <= k and all(y[i] <= cap_add(cap[i], C) for i in y) and f <= sum(over(H[i], cap[i] + y[i]) for i in H) + 1e-9
def test_khong_doi_khong_them_trung_P0(t): s = t['sim_result']; assert (s[(s.scenario_id == 'S00') & s.plan.isin(['P0', 'P1'])].value == 0).all()
def test_bao_toan_tai(d):
    V, s = simulate(d, M, [0, 1, 6], 'R1', .5, 4, C); b = d.busy[W]; assert s['moved'] > 0 and np.allclose(np.nansum(V, 1), np.nansum(b, 1)) and (V[:, 0] < b[:, 0]).any() and np.nanmin(V) >= 0
def test_them_tru_thi_xet_lai_goi_y(d): a = simulate(d, M, [0, 1], 'R1', .3, 2, C)[1]['candidates']; assert simulate(d, M, [0, 1], 'R1', .3, 2, C, add={0: 2, 1: 2})[1]['candidates'] == 0 < a
def test_du_bao_khong_nhin_tuong_lai(d):
    k = W.start + 3000; F, _ = features(d, [0, 1], 6); e = SimpleNamespace(**vars(d)); e.busy = d.busy.copy(); e.busy[k + 1:] = 0; G, _ = features(e, [0, 1], 6)
    assert all(np.array_equal(F[c][:k + 1], G[c][:k + 1], equal_nan=True) for c in F)

def test_khong_gioi_han_luot_o_tram_lon(d):
    e = SimpleNamespace(**vars(d)); e.busy = d.busy.copy(); k = W.start + 2000; e.busy[W, 2] = 20; e.busy[k - 1, 2] = 12; n = lambda c: simulate(e, M, [2], 'R1', .5, 4, C | dict(max_arrivals=c))[1]['candidates']; assert n(0) == 8 and n(3) == 3
def test_giam_rong_tru_qua_tai_moi(d):
    L = diagnose.label_month(d, M, C); r = ev.run_scenarios(d, L, M, tao_mau.EVAL, 'slow', *[tao_mau.fake_p(d, m) for m in (M, tao_mau.EVAL)], C, (2,), r1=False)[2]
    for p in ('P1', 'P3'): assert np.allclose(r[f'{p}_net_pct'], r[f'{p}_cut_pct'] - r[f'{p}_receiver_new_pct'], atol=.02)
    assert (r.P2_net_pct == r.P2_cut_pct).all()

# ---- cập nhật được với trạm mới, tháng mới, nguồn lực mới (TC-19 đến TC-25)
def plan(d, m=M, K=2, chk=None):
    L = diagnose.label_month(d, m, C, chk); S = ev.pos(d, L, diagnose.eligible(L, C)); return L.set_index('station_id'), {int(d.ids[i]): v for i, v in allocate(ev.load_of(d, m, S), d.cap, K, C).items() if v}
def acts(d, ids=None):
    L = diagnose.label_month(d, M, C); A = actions.alternatives(d, M, range(len(d.ids)), C)[0]; z = pd.DataFrame(columns=['station_id', 'k_total', 'times_selected', 'n_scenarios', 'group']); al = pd.DataFrame(columns=['method', 'k_total', 'station_id', 'x_add'])
    return actions.build_actions(L, A, z, al, C)
def test_tram_moi_tu_duoc_danh_gia(monkeypatch):
    monkeypatch.setitem(tao_mau.S, 9100, (12, 'slow', .9, .15, .95, 1.1, .2)); e = tao_mau.build(); L, x = plan(e, K=6); assert L.label[9100] == 'ban_cao_lap_lai' and x.get(9100) and 9100 in set(acts(e).station_id) and 9100 in set(tb.neighbors(e).neighbor_id)
def test_doi_ma_tram_khong_doi_khuyen_nghi(d):
    e = SimpleNamespace(**vars(d)); e.ids = d.ids + 50000; e.pos = {i: k for k, i in enumerate(e.ids)}; c = ['code', 'evidence', 'action']; assert acts(d)[c].equals(acts(e)[c]) and plan(d)[1] == {k - 50000: v for k, v in plan(e)[1].items()}
def test_them_tram_lan_can_thi_tinh_lai_noi_thay_the(d):
    e = SimpleNamespace(**vars(d)); e.nb = {k: (j[:0], q[:0]) for k, (j, q) in d.nb.items()}; f = lambda z: actions.alternatives(z, M, [0], C)[0].rate_any; assert (f(e) == 0).all() and f(d).iloc[-1] == 1
def test_mot_khoang_cach_thieu_file_la_khong_ro(d):
    e = SimpleNamespace(**vars(d)); e.nb = {k: (j[:0], q[:0]) for k, (j, q) in d.nb.items()}; e.unloaded = {k: np.array([.8]) for k in d.nb}; assert actions.alternatives(e, M, [0], C)[0].set_index('radius_km').rate_unknown.to_dict() == {.3: 0, .5: 0, 1.: 1, 2.: 1}
def test_doi_thang_doi_K_doi_so_tru(d):
    assert plan(d, K=6)[1] != plan(d, K=2)[1] and sum(plan(d, K=6)[1].values()) <= 6 and plan(d, tao_mau.PREV)[0].month.iloc[0] == tao_mau.PREV
    e = SimpleNamespace(**vars(d)); e.cap = d.cap.copy(); e.cap[0] = 20; assert plan(e)[0].label[9001] != 'ban_cao_lap_lai' and 9001 not in plan(e)[1]
def test_xac_minh_xong_thi_vao_dien_xet(d): assert 9012 not in plan(d, K=6)[1] and 9012 in plan(d, K=6, chk={9012: 'binh_thuong'})[1]
def test_moi_tram_mot_viec_dai_han_va_du_bon_cau_hoi(t):
    a = t['actions']; assert (a[a.group == 'dai_han'].groupby('station_id').size() == 1).all() and (a[['problem', 'evidence', 'action', 'verify_first']] != '').all().all() and {'tam_hoan', 'bat_thuong'} <= set(a.code[a.station_id == 9003])
def test_ap_luc_con_lai_hien_truoc_va_sau(t):
    cap = t['stations'].set_index('station_id').capacity; r = actions.remaining(t['shortlist'], t['load_after'], cap, C); a = t['actions']; e = a[a.code.isin(['uu_tien_khao_sat', 'phu_thuoc_kich_ban', 'chua_uu_tien']) & a.station_id.isin(r.index)]
    L = t['labels_monthly'].set_index('station_id'); assert (r.days == L.busy_days[r.index]).all() and (r.over_min <= r.over + .1).all() and (r.over_min < r.over - .1).any() and len(e) and e.evidence.str.contains('sau điều phối còn').all()

def test_du_lieu_mau_dat(t): [check(n, x) for n, x in t.items()]; assert check_links(t) == []
def test_mau_du_tinh_huong(t):
    assert set(t['labels_monthly'].label) == {'mat_tin_hieu', 'chua_du_lich_su', 'can_kiem_tra', 'ban_cao_lap_lai', 'theo_doi', 'binh_thuong'} and set(t['labels_monthly'].check_group.dropna()) == {'gan_nhu_khong_sac', 'van_co_sac'}
    assert set(t['suggestions'].receiver_status) == {'available', 'unavailable', 'unknown', 'not_required'} and {'uu_tien_khao_sat', 'phu_thuoc_kich_ban', 'chua_uu_tien'} == set(t['stability'].group)
@pytest.mark.parametrize('name, edit, msg', [                          # đúng các lỗi từng có trong bộ mẫu cũ
    ('stability', lambda x: x.assign(times_selected=x.times_selected - (x.index == 0)), 'times_selected'), ('labels_monthly', lambda x: x.assign(busy_days=x.busy_days - (x.index == 0)), 'busy_days'),
    ('load_after', lambda x: x.assign(busy_mean=x.busy_mean * np.where((x.scenario_id == 'S03') & (x.station_id == 9001), .9, 1)), 'load_after'), ('suggestions', lambda x: x.assign(receiver_id=x.receiver_id.mask(x.action == 'khuyen_doi')), 'receiver_id'),
    ('suggestions', lambda x: x.assign(receiver_id=x.receiver_id.where(x.receiver_id.isna(), 9001)), 'hạn mức'), ('allocation', lambda x: x.assign(station_id=9003), 'không đủ điều kiện'),
    ('actions', lambda x: x.assign(code=x.code.replace('tam_hoan', 'theo_doi')), 'tạm hoãn'), ('actions', lambda x: x.assign(k_total=x.k_total.replace(2, 4)), 'K khác K'), ('panel_5min', lambda x: x.assign(charging=x.busy + 1), 'charging lớn hơn busy')])
def test_bat_duoc_loi_cheo(t, name, edit, msg): assert any(msg in e for e in check_links(t | {name: edit(t[name])}))
def test_thieu_cot_bao_ro(t):
    with pytest.raises(ValueError, match="thiếu cột \\['km'\\]"): check('neighbors', t['neighbors'].drop(columns='km'))
