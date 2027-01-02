"""Bản đối chiếu của nhóm trưởng: lắp code trong evchargeflow/ vào khung bàn giao, chỉ dùng các bảng đầu vào của từng module. Dùng để chứng minh các bảng đủ thông tin và để dò chỗ lệch. Thành viên không cần đọc trước khi làm."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from types import SimpleNamespace
import numpy as np, pandas as pd
from evchargeflow import data, diagnose, evaluate as ev, tables as tb, actions
from evchargeflow.common import carry, hourly
from evchargeflow.data import month

def dung(vao, cfg):
    """Dựng lại đối tượng d từ các bảng bàn giao."""
    w = vao['panel_5min']; st = vao['stations']; ids = st.station_id.to_numpy(int); pos = {i: k for k, i in enumerate(ids)}; t = w['busy'].index; data.set_period(t[0], t[-1].to_period('M').end_time.floor('5min'))
    arr = lambda c: w[c].reindex(index=data.TIME, columns=ids).to_numpy(float); b, q, p = arr('busy'), arr('charging'), arr('price'); nb = {k: (np.array([], int), np.array([])) for k in range(len(ids))}
    if 'neighbors' in vao: nb |= {pos[i]: (np.array([pos[j] for j in g.neighbor_id]), g.km.to_numpy()) for i, g in vao['neighbors'].sort_values(['station_id', 'km'], kind='stable').groupby('station_id')}
    return SimpleNamespace(ids=ids, pos=pos, cap=st.capacity.to_numpy(float), typ=st.type.to_numpy(), busy=b, charging=q, price=p, h_busy=hourly(b, cfg['valid_marks']), h_charge=hourly(q, cfg['valid_marks']), hours=data.TIME[::12], nb=nb, unloaded=dict.fromkeys(range(len(ids)), ()))
def nhan(vao):
    st = vao['stations'][['station_id', 'type', 'capacity']]; return {m: g.merge(st, on='station_id').set_index('station_id').loc[st.station_id].reset_index() for m, g in vao['labels_monthly'].groupby('month')}
def du_bao(vao, d, m): x = vao['forecast'].cut('p_full', m); x = x.reindex(data.TIME[month(m, 1)]); return {d.pos[i]: x[i].to_numpy(float) for i in x}
def khoa(d, L, cfg):
    """BR-06: tháng m không gợi ý tới trạm còn nghi vấn theo nhãn tháng trước. Tháng cuối chưa có nhãn vẫn cần nhãn tháng trước nó."""
    M = sorted(L); N = M + [m for m in sorted({x for v in cfg['ky']['vong'] for x in v} | set(cfg['ky']['du_bao'])) if m not in M]; diagnose.block(d, {m: L.get(m) for m in N}); return d
