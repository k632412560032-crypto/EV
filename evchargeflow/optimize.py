"""M5. Chia K trụ để giảm nhiều nhất phần trụ-giờ vượt 80%. Hai cách đơn giản dùng cùng K, cùng trần."""
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds
from scipy.sparse import lil_matrix

def over(load, cap, high=.8): return float(np.nansum(np.clip(load - high * cap, 0, None)))
def cap_add(c, cfg): return int(np.floor(c * cfg['max_add_share'] + 1e-9))

def allocate(H, cap, K, cfg):
    """H: {trạm: tải theo giờ}. Thêm từng trụ vào nơi giảm được nhiều nhất. Lợi ích giảm dần nên cách này cho kết quả tối ưu. Không ích gì thì để thừa trụ."""
    x = dict.fromkeys(H, 0); hb = cfg['high_busy']; gain = lambda i: over(H[i], cap[i] + x[i], hb) - over(H[i], cap[i] + x[i] + 1, hb); G = {i: gain(i) for i in H}
    for _ in range(K):
        c = [i for i in H if x[i] < cap_add(cap[i], cfg)]
        if not c: break
        i = max(c, key=G.get)
        if G[i] <= 1e-9: break
        x[i] += 1; G[i] = gain(i)
    return x

def allocate_milp(H, cap, K, cfg):
    """Cùng bài toán, giải bằng quy hoạch nguyên để kiểm tra chéo."""
    ids = list(H); n = len(ids); hb = cfg['high_busy']; rows = [(k, v) for k, i in enumerate(ids) for v in H[i][np.nan_to_num(H[i]) > hb * cap[i]]]; m = len(rows)
    A = lil_matrix((m + 1, n + m)); lo = np.full(m + 1, -np.inf); up = np.full(m + 1, np.inf)
    for r, (k, v) in enumerate(rows): A[r, k] = hb; A[r, n + r] = 1; lo[r] = v - hb * cap[ids[k]]
    A[m, :n] = 1; up[m] = K
    s = milp(np.r_[np.zeros(n), np.ones(m)], constraints=LinearConstraint(A.tocsr(), lo, up), integrality=np.r_[np.ones(n), np.zeros(m)],
             bounds=Bounds(0, np.r_[[cap_add(cap[i], cfg) for i in ids], np.full(m, np.inf)]))
    return dict(zip(ids, np.round(s.x[:n]).astype(int))), float(s.fun)

def by_rank(score, cap, K, cfg):
    """Cách đơn giản: xếp hạng, mỗi trạm một trụ cho tới hết K. Ít trạm hơn K thì quay lại vòng hai, vẫn giữ trần."""
    x = dict.fromkeys(score, 0); order = sorted(score, key=lambda i: -score[i]); left = K
    while left and any(x[i] < cap_add(cap[i], cfg) for i in order):
        for i in order:
            if left and x[i] < cap_add(cap[i], cfg): x[i] += 1; left -= 1
    return x
