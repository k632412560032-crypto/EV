"""Vẽ hình và lập bảng tổng hợp outcome từ ket_qua/*.csv. Chạy: python -m evchargeflow.report"""
import pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from . import ROOT, load_config
K = ROOT / 'ket_qua'; H = ROOT / 'hinh'; INK, SUB, BLUE, ORANGE = '#191919', '#666666', '#257de0', '#f47230'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9, 'text.color': INK, 'axes.edgecolor': '#d9d9d9', 'axes.labelcolor': SUB, 'xtick.color': SUB, 'ytick.color': SUB, 'axes.spines.top': False, 'axes.spines.right': False, 'figure.dpi': 200})
rd = lambda f: pd.read_csv(K / f'{f}.csv'); MON = lambda m: f'{int(m[5:])}/{m[:4]}'

def six_stations():
    D = rd('eda_sau_tram'); D['date'] = pd.to_datetime(D.date); f, A = plt.subplots(2, 3, figsize=(10, 5), sharex=True, sharey=True)
    for a, (i, g) in zip(A.ravel(), D.groupby('station_id')):
        g = g.set_index('date').asfreq('D')
        a.plot(g.index, 100 * g.busy_rate, color=BLUE, lw=2, label='Mức bận'); a.plot(g.index, 100 * g.charge_ratio, color=ORANGE, lw=2, ls='--', label='Phần trụ bận đang sạc (ước tính)')
        a.set_title(f'Trạm {i} ({int(g.capacity.dropna().iloc[0])} trụ)', loc='left', fontsize=10, color=INK); a.grid(axis='y', color='#ececec', lw=.8); a.set_axisbelow(True); a.set_ylim(-3, 105); a.set_yticks([0, 50, 100], ['0%', '50%', '100%'])
        a.set_xticks(pd.to_datetime(['2022-11-15', '2022-12-01', '2022-12-15']), ['15/11', '01/12', '15/12'])
    f.legend(*A[0, 0].get_legend_handles_labels(), loc='upper left', bbox_to_anchor=(.012, .915), ncol=2, frameon=False); f.suptitle('Sáu trạm sạc chậm chuyển sang báo kín gần như cùng lúc với khi hết dấu hiệu sạc', x=.02, ha='left', fontsize=12, fontweight='bold')
    f.text(.02, .012, 'UrbanEV, trung bình ngày từ file gốc 5 phút, 15/11 đến 20/12/2022. Chưa biết nguyên nhân: đây là dấu hiệu cần xác minh, không phải kết luận trạm hỏng.', color=SUB, fontsize=8); f.tight_layout(rect=(0, .04, 1, .9)); f.savefig(H / 'eda_sau_tram.png'); plt.close(f)

def topn():
    D = rd('eda_top_n').query("type=='slow'"); P = D.pivot(index='top_n', columns='month', values='flagged'); S = P.div(P.index, axis=0); f, a = plt.subplots(figsize=(8, 3.6)); a.imshow(S, cmap=LinearSegmentedColormap.from_list('b', ['#e6f1fe', '#84b9f3', '#1757ac']), vmin=0, vmax=1, aspect='auto')
    for r, n in enumerate(P.index):
        for c, m in enumerate(P.columns): a.text(c, r, f'{P.loc[n, m]}/{n}\n{S.loc[n, m]:.0%}', ha='center', va='center', fontsize=8.5, color='#ffffff' if S.loc[n, m] > .55 else INK)
    a.set_xticks(range(len(P.columns)), [MON(m) for m in P.columns]); a.set_yticks(range(len(P)), [f'Top {n}' for n in P.index]); a.tick_params(length=0); [s.set_visible(False) for s in a.spines.values()]
    for v in range(1, len(P.columns)): a.axvline(v - .5, color='white', lw=2); v < len(P) and a.axhline(v - .5, color='white', lw=2)
    f.suptitle('Càng lên đầu danh sách bận nhất, càng nhiều trạm cần kiểm tra', x=.02, ha='left', fontsize=12, fontweight='bold'); f.text(.02, .015, 'Trạm sạc chậm từ 5 trụ, độ phủ tháng từ 90%. Số trạm bị gắn cờ theo BR-02 trong N trạm có mức bận trung bình cao nhất.', color=SUB, fontsize=8); f.tight_layout(rect=(0, .05, 1, .96)); f.savefig(H / 'eda_top_n.png'); plt.close(f)

def screening():
    D = rd('eda_sang_loc').query("type=='slow'"); g = D.groupby(['method', 'screening']).charging_over80_cut_pct.mean().unstack().loc[['ban_nhat', 'hay_ban_nhat', 'toi_uu']]; f, a = plt.subplots(figsize=(8, 3.3)); w = .36
    for k, (c, col, lb) in enumerate((('khong_sang_loc', ORANGE, 'Không sàng lọc'), ('co_sang_loc', BLUE, 'Có sàng lọc trước'))):
        y = [i + (k - .5) * (w + .03) for i in range(3)]; a.barh(y, g[c], height=w, color=col, label=lb); [a.text(v + .25, p, f'{v:.1f}%'.replace('.', ','), va='center', color=INK) for v, p in zip(g[c], y)]
    a.set_yticks(range(3), ['Trạm bận nhất', 'Trạm hay bận nhất', 'Tối ưu']); a.tick_params(length=0); a.invert_yaxis(); a.set_xticks([]); a.spines['bottom'].set_visible(False); a.legend(frameon=False, loc='upper left', bbox_to_anchor=(-.02, 1.17), ncol=2)
    f.suptitle('Sàng lọc tạo phần lớn cải thiện, tối ưu cộng thêm một ít', x=.02, ha='left', fontsize=12, fontweight='bold'); f.text(.02, .015, 'MÔ PHỎNG. Mức giảm phần vượt 80% tính theo số trụ đang sạc ước tính, 10 trụ, trung bình 5 vòng, sạc chậm. Cờ cũng dựa\nmột phần vào số trụ đang sạc nên cách đo này nghiêng về phía sàng lọc.', color=SUB, fontsize=8); f.tight_layout(rect=(0, .09, 1, .97)); f.savefig(H / 'sang_loc.png'); plt.close(f)

def outcomes():
    """Mỗi dòng là một outcome, kèm mức bằng chứng. Số lấy thẳng từ các bảng kết quả."""
    n = lambda v, k=1: f'{v:.{k}f}'.replace('.', ','); T, A, V, S, R, X = (rd(f) for f in ('eda_top_n', 'loi_khuyen', 'chia_tru_vong', 'eda_sang_loc', 'kich_ban', 'nhieu_khach')); A = A[A.role == 'danh_gia']; th = P or load_config()['p_advise']; ms = sorted(A.month.unique()); last = ms[-1]; ml = ', '.join(str(int(m[5:])) for m in ms); L = 'Lịch sử'; M = 'Mô phỏng'; out = []
    t = T[(T.type == 'slow') & (T.top_n == 10)]; out.append(('Kiểm tra', 'Trạm cần kiểm tra trong 10 trạm sạc chậm bận nhất, từng tháng', ', '.join(map(str, t.flagged)), L))
    for ty, nm in (('slow', 'Sạc chậm'), ('fast', 'Sạc nhanh')):
        a = A[(A.type == ty) & (A.scope == 'tram_xet_mo_rong') & ((A.rule == 'Forecasting') & (A.threshold == th) if th else A.rule == 'R1_cu_kin_la_khuyen')].set_index('month')
        for c, z in (('keep_right_pct', 'giữ lời khuyên phù hợp'), ('cut_excess_pct', 'bớt lời khuyên thừa')): out.append(('Forecasting', f'{nm}, ngưỡng {th:.0%}: {z}, tháng {ml}', ' / '.join((n(a[c][m]) + '%') if m in a.index and a['right'][m] else 'quá ít lượt' for m in ms), L))
    x = X[(X.guests_per_station == 5) & (X.month == last)].set_index('method').arrive_with_space_pct; out.append(('Điều phối', '5 khách cùng lúc ở mỗi trạm: đến nơi còn chỗ, gần nhất / không trừ suất / có trừ suất', ' / '.join(n(x[k]) + '%' for k in ('gan_nhat', 'xep_hang_khong_tru', 'xep_hang_co_tru')), M))
    for ty, nm in (('slow', 'Sạc chậm'), ('fast', 'Sạc nhanh')):
        v = V[(V.type == ty) & (V.k == 10)].pivot(index='eval_month', columns='method', values='cut_pct'); c = ['ban_nhat', 'hay_ban_nhat', 'toi_uu']
        out.append(('Bổ sung trụ', f'{nm}, thêm 10 trụ, trung bình 5 vòng: bận nhất / hay bận nhất / tối ưu', ' / '.join(n(v[k].mean()) + '%' for k in c), M)); out.append(('Bổ sung trụ', f'{nm}, số vòng tối ưu hơn hoặc bằng cách đơn giản tốt nhất', f'{int((v.toi_uu >= v[c[:2]].max(axis=1) - 1e-9).sum())}/5', M))
        r = R[(R.type == ty) & (R.eval_month == last) & (R.policy == 'R2') & (R.k == 10)]; [out.append(('Kết hợp', f'{nm}, tháng {int(last[5:])}, 10 trụ, {lb}: chỉ gợi ý / chỉ thêm trụ / cả hai', f'{n(r[f"P1_{c}_pct"].min())}–{n(r[f"P1_{c}_pct"].max())}% / {n(r[f"P2_{c}_pct"].iloc[0])}% / {n(r[f"P3_{c}_pct"].min())}–{n(r[f"P3_{c}_pct"].max())}%', M)) for c, lb in (('cut', 'mức giảm ở trạm nguồn'), ('net', 'mức giảm ròng đã trừ quá tải mới ở trạm nhận'))]
    s = S[S.type == 'slow'].groupby(['screening', 'method'])[['piles_in_flagged', 'charging_over80_cut_pct']].mean(); out.append(('Sàng lọc', 'Sạc chậm, chia tối ưu: số trụ rơi vào trạm bị gắn cờ, không sàng lọc / có sàng lọc', f"{n(s.loc[('khong_sang_loc', 'toi_uu')].iloc[0])} / {n(s.loc[('co_sang_loc', 'toi_uu')].iloc[0])} trên 10", M))
    for z in ('Khách có chịu đổi trạm không', 'Trạm bị gắn cờ có lỗi thật không', 'Thêm trụ phục vụ thêm bao nhiêu khách, có lãi không'): out.append(('Toàn hệ thống', z, 'Chưa có dữ liệu', 'Chưa kiểm chứng'))
    pd.DataFrame(out, columns=['luong', 'outcome', 'ket_qua', 'muc_bang_chung']).to_csv(K / 'tong_hop_outcome.csv', index=False)

P = None
def main(k=None, h=None, p=None):
    global K, H, P; K, H, P = k or K, h or H, p; H.mkdir(exist_ok=True); six_stations(); topn(); screening(); outcomes()
if __name__ == '__main__': main()
