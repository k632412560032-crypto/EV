from doi_chieu.chung import *
def dem(d, m):
    """Số phút đã kín liên tục, tính cả mốc hiện tại là 5 phút."""
    z = (d.busy >= d.cap[None] - 1e-9).astype('float32'); r = np.zeros_like(z)
    for k in range(1, len(z)): r[k] = (r[k - 1] + 1) * z[k]
    return dict(enumerate((r[month(m, 1)] * 5).T))
def run(vao, cfg):
    d = dung(vao, cfg); L = nhan(vao); M = sorted(L); khoa(d, L, cfg); ky = cfg['ky']; prev = lambda m: L[M[max((M.index(m) if m in M else len(M)) - 1, 0)]]; C = {}
    def pr(m): C[m] = C.get(m) or (du_bao(vao, d, m), dem(d, m)); return C[m]
    n = ky['chon_nguong']; T = prev(n); A, _ = ev.advice_moments(d, n, ev.pos(d, T, diagnose.eligible(T, cfg, 'slow')), *pr(n), cfg); cn = pd.DataFrame(ev.pick_table(A, n, cfg)); mn = cn.minutes_full[cn.in_use].iloc[0]
    lk = pd.DataFrame([x for m in [n] + ky['danh_gia'] for x in ev.advice_table(d, L, m, *pr(m), cfg, mn, 'chon_nguong' if m == n else 'danh_gia')[0]]); G = []
    for m in ([ky['goi_y'][0][:7]] if ky['goi_y'] else sorted({x for v in ky['vong'] for x in v})):
        s = slice(*data.TIME.searchsorted(pd.to_datetime(ky['goi_y']))) if ky['goi_y'] else month(m, 1); a = s.start - month(m, 1).start; T = prev(m); S = list(range(len(d.ids))) if ky['goi_y_tram'] == 'tat_ca' else ev.pos(d, T, diagnose.eligible(T, cfg)); P = pr(m)[0]; G.append(tb.suggestions(d, s, S, {k: P.get(k, np.full(1 << 14, np.nan))[a:] for k in S}, cfg))
    rb = pd.concat([actions.alternatives(d, m, [k for k in range(len(d.ids)) if d.typ[k] != 'mixed' and d.cap[k] >= cfg['min_piles']], cfg)[0] for m in ky['ban_kinh']], ignore_index=True).round(4)
    nk = [r for m in ky['nhieu_khach'] for T in [prev(m)] for r in ev.crowd(d, m, ev.pos(d, T, diagnose.eligible(T, cfg, 'slow')), cfg, n_times=200)]; return dict(chon_nguong=cn, loi_khuyen=lk, suggestions=pd.concat(G, ignore_index=True), alt_radius=rb, nhieu_khach=pd.DataFrame(nk))
