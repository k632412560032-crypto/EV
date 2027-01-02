"""CA KHÓ. Dữ liệu mẫu thường không có đủ tình huống lạ, nên chay.py chạy thêm mỗi module trên bản mẫu đã sửa dưới đây, rồi so với đáp án trong ca_kho/. Không ai sửa file này.
Mỗi ca ghi rõ tình huống. Nếu báo LỖI ở ca khó, đọc lại dòng luật tương ứng."""
import numpy as np, pandas as pd
from .common import Wide, hourly

CA = {
    'm2': 'phiếu co_loi của tháng trước còn hiệu lực (BR-12). Số trụ bận đứng yên 30 giờ nhưng thiếu một mốc ở giữa (TC-16)',
    'm4': 'trạm nhận hay được chọn còn nghi vấn theo nhãn tháng trước (TC-27). Có lúc trạm kín mà không có dự báo (TC-29)',
    'm5': 'trạm 5 trụ nên trần là 2, làm tròn xuống (BR-13). Hai trạm có ích bằng nhau (TC-32)',
    'm6a': 'trạm A hoặc B thiếu dữ liệu giữa chừng (TC-26). Một mốc có 6 lượt cùng lúc. Trạm còn nghi vấn không được nhận khách. Không có dự báo thì dùng R1',
    'm6b': 'như M6a, và trạm nhận bị quá tải sau khi nhận khách nên mức giảm ròng nhỏ hơn mức giảm ở trạm nguồn'}

def nghi_van(L, hang):
    L = L.copy()
    for m, i, v in hang: k = (L.month == m) & (L.station_id == i); L.loc[k, 'label'] = 'can_kiem_tra'; L.loc[k, 'verified'] = v
    return L

def sua(m, vao, cfg):
    """Trả về bảng đầu vào của ca khó. Không đổi bảng gốc."""
    v = dict(vao); W = lambda w, **k: Wide(**{n: k.get(n, w[n]) for n in w.k})
    if m == 'm2':
        b, q = v['panel_5min']['busy'].copy(), v['panel_5min']['charging'].copy(); cap = v['stations'].set_index('station_id').capacity; t = pd.Timestamp('2022-12-15'); k = (b.index >= t) & (b.index < t + pd.Timedelta(hours=30)); b.loc[k, 9001] = cap[9001]; q.loc[k, 9001] = cap[9001]
        b.loc[t + pd.Timedelta(hours=15), 9001] = q.loc[t + pd.Timedelta(hours=15), 9001] = np.nan; v['panel_5min'] = W(v['panel_5min'], busy=b, charging=q); v['phieu'] = {'2022-11': {9002: 'co_loi', 9006: 'da_sua'}}
        h = v['panel_hourly'].copy(); g = pd.date_range(b.index[0], periods=len(b) // 12, freq='h'); s = h.station_id == 9001
        for c, x in (('busy_mean', b), ('charging_mean', q)): h.loc[s, c] = h.time[s].map(pd.Series(hourly(x[[9001]].to_numpy(float)[:len(g) * 12], cfg['valid_marks'])[:, 0], g)).values
        h.loc[s, 'busy_rate'] = h.busy_mean[s] / cap[9001]; h.loc[s, 'charge_ratio'] = h.charging_mean[s] / h.busy_mean[s].where(h.busy_mean[s] > 0); v['panel_hourly'] = h
    elif m == 'm5':
        st = v['stations'].copy(); z = st.station_id.isin([9001, 9002]); st.loc[z, ['capacity', 'cap_add']] = [5, 2]; v['stations'] = st
        for n, c in (('load_after', ['busy_mean']), ('panel_hourly', ['busy_mean', 'charging_mean', 'busy_rate', 'charge_ratio', 'valid'])):
            x = v[n].sort_values([k for k in ('scenario_id', 'time', 'station_id') if k in v[n]], kind='stable').reset_index(drop=True); a, b = x.index[x.station_id == 9001], x.index[x.station_id == 9002]; x.loc[b, c] = x.loc[a, c].to_numpy(); v[n] = x
    else:
        v['labels_monthly'] = nghi_van(v['labels_monthly'], [('2022-11', 9004, 'chua_xac_minh'), ('2022-12', 9005, 'co_loi')]); p = v['forecast']['p_full'].copy(); p[(p.index.hour == 18) | (p.index.hour == 9)] = np.nan; v['forecast'] = W(v['forecast'], p_full=p)
        if m in ('m6a', 'm6b'):
            b = v['panel_5min']['busy'].copy(); cap = v['stations'].set_index('station_id').capacity
            for i in (9004, 9005, 9007, 9014): b[i] = np.where(b[i].isna(), np.nan, np.where(b.index.hour % 2 == 0, np.floor(.5 * cap[i]), np.ceil(.9 * cap[i])))
            for h in (6, 16): t = b.index[(b.index.hour == h) & (b.index.minute == 0) & b[9001].notna()][:-1]; b.loc[t, 9001] = cap[9001]; [b.loc.__setitem__((t + pd.Timedelta(minutes=5 * k), 9001), 2.) for k in range(1, 6)]; b.loc[t + pd.Timedelta(minutes=30), 9001] = cap[9001]
            r = np.random.default_rng(0).random(b.shape) < .04; v['panel_5min'] = W(v['panel_5min'], busy=b.mask(r))
    return v
