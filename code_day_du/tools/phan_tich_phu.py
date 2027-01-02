"""Các phân tích báo cáo cần mà bộ khung không tạo: có và không có sàng lọc, độ nhạy, cảnh báo khi trạm còn chỗ, kịch bản thuận lợi, so R1 với R2, số trạm sau từng bước lọc.
Chỉ đọc các bảng của lần chạy chính thức, không học lại model và không đọc dữ liệu gốc, nên số khớp với bang/. Kết quả và hình ghi vào bang/phu/.
Chạy sau khi chay.py tat-ca báo ĐẠT:  python tools/phan_tich_phu.py <thư mục bang> [thư mục UrbanEVDataset]
Thư mục gốc chỉ cần cho một dòng độ nhạy: giữ lại khoảng lỗi ngày 09/12 (drop_ranges)."""
import shutil, sys, tempfile, time; from pathlib import Path
G = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(G), str(G / 'tools'), str(G.parent / 'khung')]
import multiprocessing as mp; from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
B = Path(sys.argv[1]); GOC = sys.argv[2] if len(sys.argv) > 2 else ''; TMP = tempfile.mkdtemp(); sys.argv = ['run_all.py', GOC, TMP]
import run_all as R, chay, kiem_ap_luc; from doi_chieu import chung, m4_goi_y as m4; from evchargeflow import data, load_config, report
GIU = {'eda_top_n', 'eda_sang_loc', 'eda_co_lap_lai', 'eda_sau_tram', 'loc_tram', 'chia_tru_tram', 'do_nhay_chia_tru', 'doi_chieu_milp', 'co_noi_nhan', 'canh_bao_con_cho', 'tran_tram_nhan', 'kich_ban', 'moc_kin_theo_gio', 'do_nhay_luot', 'ap_luc'}       # bảng nào đã có trong bang/ thì không ghi lại
W = None
def du_bao(m): return chung.du_bao(W, R.d, m), m4.dem(R.d, m)
def ap_luc(_): return dict(ap_luc=kiem_ap_luc.bang(R.d, R.LAB, lambda m: R.getp(m)[0], R.CFG))
def viec(a): return a[0](a[1])
def main():
    global W
    t0 = time.time(); O = B / 'phu'; O.mkdir(exist_ok=True); cfg = R.CFG = load_config(B / 'config.yaml') if (B / 'config.yaml').exists() else R.CFG; W = {n: chay.doc(B, n, False) for n in ('stations', 'neighbors', 'panel_5min', 'labels_monthly', 'forecast')}; T = sorted(W['labels_monthly'].month.unique()); cfg2 = chay.ky_that(cfg, T)
    R.d = chung.dung(W, cfg2); R.LAB = chung.nhan(W); chung.khoa(R.d, R.LAB, cfg2); R.getp = du_bao; M = data.MONTHS; cn = pd.read_csv(B / 'chon_nguong.csv'); ph = cn.minutes_full[cn.in_use].iloc[0]; two = ('slow', 'fast')
    J = [(ap_luc, 0)] + [(R.job_scen, (l, m, t)) for l, m in R.pairs() for t in two] + [(R.job_rounds, t) for t in two] + [(R.job_eda, 0)] + [(R.job_arrivals, (l, m, t)) for l, m in R.pairs() for t in two] + [(R.job_advice, (m, ph)) for m in M[3:]] + [(R.job_free, (m, t)) for m in M[3:] for t in two] + [(R.job_radius, m) for m in M]; res = {}
    if 'fork' in mp.get_all_start_methods():
        with ProcessPoolExecutor(4, mp_context=mp.get_context('fork')) as ex: ra = list(ex.map(viec, J))
    else: ra = [viec(j) for j in J]                                  # Windows: chạy lần lượt, chậm hơn
    for x in ra:
        for k, v in x.items():
            if k in GIU: res.setdefault(k, []).append(v if isinstance(v, pd.DataFrame) else pd.DataFrame(v))
    for k, v in res.items(): pd.concat([x for x in v if len(x)], ignore_index=True).to_csv(O / f'{k}.csv', index=False)
    # số tính lại phải trùng bảng chính thức, nếu không thì hai phần đang hiểu luật khác nhau
    from evchargeflow import tables as tb
    k = ['eval_month', 'type', 'scenario_id', 'plan', 'k_total', 'metric']; z = tb.sim_result(pd.read_csv(O / 'kich_ban.csv')).merge(pd.read_csv(B / 'sim_result.csv'), on=k, how='outer', suffixes=('', '_bang')); lech = ~np.isclose(z.value, z.value_bang, atol=.05); print(f'so với sim_result: {len(z)} dòng,', 'khớp hết' if not lech.any() else f'LỆCH {lech.sum()} dòng. Ví dụ {z[lech].iloc[0].to_dict()}')
    for n in ('loi_khuyen', 'nhieu_khach'): shutil.copy(B / f'{n}.csv', Path(TMP))
    for f in O.glob('*.csv'): shutil.copy(f, TMP)
    pd.read_csv(B / 'k_curve.csv').rename(columns={'k_total': 'k'}).to_csv(Path(TMP) / 'chia_tru_vong.csv', index=False); report.main(Path(TMP), O, cfg['p_advise']); shutil.copy(Path(TMP) / 'tong_hop_outcome.csv', O); shutil.rmtree(TMP); print(f'xong sau {time.time() - t0:.0f} giây. Kết quả ở {O}'); return int(lech.any())
if __name__ == '__main__': sys.exit(main())
