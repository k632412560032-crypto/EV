"""Kiểm áp lực còn lại sau điều phối có phụ thuộc vào tỷ lệ khách đồng ý không (đặc tả mục 4.4). Chạy: python tools/kiem_ap_luc.py <thư mục UrbanEVDataset> <thư mục đệm đã có p_<tháng>.npz của run_all.py>
Mức thấp: mô phỏng chính thức, chỉ đếm lượt thấy được (số trụ bận tăng). Mức trần: coi mỗi thời gian chiếm trụ cả trạm đổi khách một lần, trạm nhận luôn còn chỗ. Hiệu quả thật nằm giữa, nếu các giả định còn lại đúng."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np, pandas as pd
from evchargeflow import load_config, data
from evchargeflow.data import month, hourly
from evchargeflow.diagnose import label_month, eligible, any_day
from evchargeflow.optimize import allocate, over
from evchargeflow.simulate import simulate

C = load_config(); d = data.load(sys.argv[1], C, sys.argv[2]); L = C['travel_min'] // 5; hb = C['high_busy']; R = []
def ceiling(Z, go, a, stay):
    n = int(stay * 12); c = np.vstack([np.zeros((1, Z.shape[1])), np.cumsum(np.nan_to_num(Z) / n * go * a, 0)]); return np.clip(Z - np.stack([c[t + 1] - c[max(0, t + 1 - n)] for t in range(len(Z))]), 0, None)
for m in data.MONTHS[3:]:
    z = np.load(f'{sys.argv[2]}/p_{m}.npz'); P = {k: z['p'][:, n].astype(float) for n, k in enumerate(z['st'])}; T = label_month(d, m, C)
    for ty in ('slow', 'fast'):
        S = [d.pos[i] for i in T.station_id[eligible(T, C, ty)]]; cap = d.cap[S]; Z = d.busy[month(m, 1)][:, S]; go = np.zeros_like(Z); go[L:] = (Z[:-L] >= cap - 1e-9) & (np.column_stack([P[i] for i in S])[:-L] >= C['p_advise'])
        def look(V):
            h = hourly(V, C['valid_marks']); b = any_day(h >= hb * cap - 1e-9); return b, sum(over(h[:, k], cap[k], hb) for k in range(len(S))), {k for k, v in allocate({k: h[:, k] for k in range(len(S)) if b[k] >= C['repeat_days']}, cap, C['k_default'], C).items() if v}
        b0, o0, x0 = look(Z)
        for stay in C['stay_h'][ty]:
            for a in C['accept_rates'] + [1.]:
                for name, V in (('thap', simulate(d, m, S, 'R2', a, stay, C, P)[0][:, S]), ('tran', ceiling(Z, go, a, stay))):
                    b, o, x = look(V); R.append(dict(month=m, type=ty, level=name, accept=a, stay_h=stay, stations=len(S), still_8_days=int((b >= C['repeat_days']).sum()), over_left_pct=round(100 * o / o0, 1), chosen=len(x0), still_chosen=len(x & x0)))
R = pd.DataFrame(R); R.to_csv(Path(sys.argv[2]) / 'kiem_ap_luc.csv', index=False)
print(R.groupby(['type', 'level', 'accept', 'month'])[['stations', 'still_8_days', 'over_left_pct', 'chosen', 'still_chosen']].agg(['min', 'max']).to_string())
