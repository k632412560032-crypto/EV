"""M6. Chạy lại tháng lịch sử khi một phần khách đổi trạm (M6a) và khi có thêm trụ (M6b). Kết quả là MÔ PHỎNG."""
import numpy as np, pandas as pd
from .data import month, near
from .common import scenarios
from .suggest import recommend_station, decide_action, Quota

def simulate(d, m, src, policy, accept, stay_h, cfg, p_full=None, add=None, log=None):
    """src: vị trí các trạm nguồn. p_full: {trạm: xác suất kín theo mốc}. add: {trạm: số trụ thêm}, khi đó sức chứa mới được dùng để xét lại việc gợi ý.
    Lượt ứng viên = số trụ bận tăng ở mốc t (biến đại diện, không phải số khách), mỗi mốc tối đa max_arrivals nếu khác 0. Chuyển: trừ ở A, cộng ở B cùng một lượng, trong suốt thời gian chiếm trụ. Mốc nào A hoặc B thiếu dữ liệu thì không chuyển ở mốc đó.
    Trả về (tải mới mốc 5 phút của mọi trạm, thống kê)."""
    s = month(m, 1); base = d.busy[s]; V = base.copy(); nb = near(d, m); price = d.price[s]; cap = d.cap.copy(); L = cfg['travel_min'] // 5; n = len(V)
    for i, x in (add or {}).items(): cap[i] += x
    st = dict(candidates=0., advised=0., moved=0., no_receiver=0., moved_ph=0., no_forecast=0)
    if policy == 'R0': return V, st
    ev = []
    for i in src:
        z = base[:, i]; inc = np.zeros(n); inc[1:] = np.clip(np.nan_to_num(z[1:] - z[:-1]), 0, cfg['max_arrivals'] or None)
        for t in np.flatnonzero(inc[L:]) + L:
            u = t - L
            if policy == 'R3': go = z[u] >= cfg['high_busy'] * cap[i] - 1e-9
            else:
                full = z[u] >= cap[i] - 1e-9; p = np.nan if policy == 'R1' else p_full[i][u]; go = full and decide_action(True, p, cfg) == 'khuyen_doi'; st['no_forecast'] += int(inc[t]) * bool(go and policy == 'R2' and np.isnan(p))
            if go: ev.append((t, i, int(inc[t])))
    Q = Quota(len(cap), L)
    for t, i, k in sorted(ev):
        u = t - L; Q.tick(u); e = min(n, t + int(round(stay_h * 12))); st['candidates'] += k
        for _ in range(k):
            j, status, km = recommend_station(i, V[u], price[u], Q.held, cap, nb[i], cfg, d.unloaded[i])
            if j < 0: st['no_receiver'] += 1; continue
            Q.take(u, j); st['advised'] += 1
            if log is not None: log.append((t, i, j, km, price[u, j] - price[u, i]))
            r = np.where(np.isnan(V[t:e, i]) | np.isnan(V[t:e, j]), 0., np.minimum(V[t:e, i], accept)); V[t:e, i] -= r; V[t:e, j] += r; st['moved'] += accept; st['moved_ph'] += r.sum() / 12
    return V, st
