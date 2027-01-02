"""Phân tích độ nhạy của áp lực còn lại sau điều phối theo tỷ lệ khách đồng ý và cách ước tính lượt khách (đặc tả mục 4.4). Chạy: python tools/kiem_ap_luc.py <thư mục UrbanEVDataset> <thư mục đệm đã có p_<tháng>.npz của run_all.py>
luot_quan_sat: mô phỏng chính thức, chỉ đếm lượt thấy được (số trụ bận tăng), có kiểm tra trạm nhận và hạn mức suất.
thuan_loi: coi mỗi thời gian chiếm trụ cả trạm đổi khách một lần, trạm nhận luôn còn chỗ, chỉ đo ở trạm nguồn.
Hai kịch bản khác nhau cả ở cách đếm khách và điều kiện trạm nhận, nên báo riêng, không gộp thành một khoảng. Kịch bản thuận lợi không phải giới hạn trên. Nó ít đổi theo thời gian chiếm trụ một phần do công thức: chiếm lâu gấp đôi thì số lượt giảm một nửa."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np, pandas as pd
from evchargeflow import load_config, data
from evchargeflow.data import month, hourly
from evchargeflow.diagnose import label_month, eligible, any_day, block
from evchargeflow.optimize import allocate, over
from evchargeflow.simulate import simulate

def easy(Z, go, a, stay):
    n = int(stay * 12); c = np.vstack([np.zeros((1, Z.shape[1])), np.cumsum(np.nan_to_num(Z) / n * go * a, 0)]); return np.clip(Z - np.stack([c[t + 1] - c[max(0, t + 1 - n)] for t in range(len(Z))]), 0, None)
def bang(d, LAB, getp, C):
    L = C['travel_min'] // 5; hb = C['high_busy']; R = []
    for m in data.MONTHS[3:]:
        P = getp(m); T = LAB[m]
        for ty in ('slow', 'fast'):
            S = [d.pos[i] for i in T.station_id[eligible(T, C, ty)]]; cap = d.cap[S]; Z = d.busy[month(m, 1)][:, S]; go = np.zeros_like(Z); go[L:] = (Z[:-L] >= cap - 1e-9) & (np.column_stack([P[i] for i in S])[:-L] >= C['p_advise'])
            def look(V):
                h = hourly(V, C['valid_marks']); b = any_day(h >= hb * cap - 1e-9); return b, sum(over(h[:, k], cap[k], hb) for k in range(len(S))), {k for k, v in allocate({k: h[:, k] for k in range(len(S)) if b[k] >= C['repeat_days']}, cap, C['k_default'], C).items() if v}
            b0, o0, x0 = look(Z)
            for stay in C['stay_h'][ty]:
                for a in C['accept_rates'] + [1.]:
                    for name, V in (('luot_quan_sat', simulate(d, m, S, 'R2', a, stay, C, P)[0][:, S]), ('thuan_loi', easy(Z, go, a, stay))):
                        b, o, x = look(V); R.append(dict(month=m, type=ty, level=name, accept=a, stay_h=stay, stations=len(S), still_8_days=int((b >= C['repeat_days']).sum()), over_left_pct=round(100 * o / o0, 1), chosen=len(x0), still_chosen=len(x & x0)))
    return pd.DataFrame(R)

if __name__ == '__main__':
    C = load_config(); d = data.load(sys.argv[1], C, sys.argv[2]); LAB = {m: label_month(d, m, C) for m in data.MONTHS}; block(d, LAB)
    def getp(m): z = np.load(f'{sys.argv[2]}/p_{m}.npz'); return {k: z['p'][:, n].astype(float).round(4) for n, k in enumerate(z['st'])}
    R = bang(d, LAB, getp, C); R.to_csv(Path(sys.argv[2]) / 'kiem_ap_luc.csv', index=False)
    print(R.groupby(['type', 'level', 'accept', 'month'])[['stations', 'still_8_days', 'over_left_pct', 'chosen', 'still_chosen']].agg(['min', 'max']).to_string())
