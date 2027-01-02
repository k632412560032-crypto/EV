"""Tìm mốc 5 phút lỗi toàn mạng: số trạm báo kín nhảy vọt so với trung vị 2 giờ xung quanh. Xuất moc_loi.csv."""
import sys, json, numpy as np, pandas as pd
R, cand = sys.argv[1] + '/20220901-20230228_station-raw/', json.load(open(sys.argv[2]))
C = pd.read_csv(R + 'station_information.csv').set_index('station_id').charge_count
T = pd.date_range('2022-09-01', periods=181 * 288, freq='5min')
B = pd.DataFrame({i: pd.read_csv(f'{R}charge_5min/{i}.csv', usecols=['busy']).busy.values for i in cand}, index=T)
Q = pd.DataFrame({i: pd.read_csv(f'{R}charge_5min/{i}.csv', usecols=['duration']).duration.clip(lower=0).values * 12 for i in cand}, index=T)
full = B.ge(C.reindex(cand)); s = full.sum(axis=1) / B.notna().sum(axis=1).clip(lower=1)
med = s.rolling(25, center=True, min_periods=6).median(); long = s.rolling(577, center=True, min_periods=100).median()
bad = (s - np.minimum(med, long)) > .10
print('mốc lỗi', int(bad.sum()), '%.2f%%' % (100 * bad.mean())); print(bad.groupby(T.to_period('M')).agg(['sum', 'mean']).round(4).to_string())
print('ngưỡng 5%%/15%%/20%%: ', [int(((s - np.minimum(med, long)) > x).sum()) for x in (.05, .15, .2)])
print('tỷ lệ trạm kín lúc bình thường', round(s[~bad].mean(), 3), 'lúc lỗi', round(s[bad].mean(), 3))
ch = Q.sum(axis=1); print('trụ đang sạc: lúc lỗi', round(ch[bad].mean()), 'bình thường', round(ch[~bad].mean()))
pd.Series(T[bad], name='time').to_csv('moc_loi.csv', index=False)
F = B.mask(bad, axis=0)
for i in (1589, 1830, 2059, 1050, 1265, 1581, 1263, 2301):
    print(i, {m: [round(100 * (x.loc[m, i] >= C[i]).sum() / x.loc[m, i].notna().sum(), 1) for x in (B, F)] for m in ('2022-12', '2023-01', '2023-02')})
