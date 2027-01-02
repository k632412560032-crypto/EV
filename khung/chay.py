"""Chạy và kiểm tra từng phần, hoặc ghép cả chuỗi.

  python chay.py m5                      chạy phần của bạn trên dữ liệu mẫu, kiểm định dạng, kiểm chéo, so với đáp án mẫu
  python chay.py m1                      tương tự, đọc dữ liệu gốc giả trong mau_goc/
  python chay.py tat-ca --goc <thư mục UrbanEVDataset>      chạy thật từ M1 đến M6, ghi vào bang/
  python chay.py tat-ca --goc <thư mục> --tu m4             chạy tiếp từ M4, dùng lại các bảng trước đó trong bang/

Mỗi module chỉ nhận đúng các bảng ghi ở BAN_GIAO. Cần thêm bảng thì báo nhóm trưởng, không tự đọc file khác."""
import argparse, importlib.util, shutil, sys, time
from pathlib import Path
import numpy as np, pandas as pd, yaml
ROOT = Path(__file__).resolve().parent; sys.path.insert(0, str(ROOT))
from dung_chung import load_config
from dung_chung.common import Wide, scenarios, read_checks, carry
from dung_chung import ca_kho
from dung_chung.contract import SCHEMA, check, check_links, read_table

# module: (bảng nhận vào, bảng trả ra)
BAN_GIAO = {
    'm1': ([], ['stations', 'neighbors', 'panel_5min', 'panel_hourly']),
    'm2': (['stations', 'panel_5min', 'panel_hourly', 'phieu'], ['labels_monthly']),
    'm3': (['stations', 'panel_5min', 'labels_monthly'], ['forecast']),
    'm4': (['stations', 'neighbors', 'panel_5min', 'labels_monthly', 'forecast'], ['chon_nguong', 'loi_khuyen', 'suggestions', 'alt_radius', 'nhieu_khach']),
    'm6a': (['stations', 'neighbors', 'panel_5min', 'labels_monthly', 'forecast', 'scenarios'], ['load_after']),
    'm5': (['stations', 'panel_hourly', 'labels_monthly', 'load_after', 'alt_radius', 'scenarios'], ['shortlist', 'allocation', 'stability', 'k_curve', 'actions']),
    'm6b': (['stations', 'neighbors', 'panel_5min', 'labels_monthly', 'forecast', 'scenarios', 'allocation'], ['sim_result'])}
FILE = dict(m1='m1_du_lieu', m2='m2_nhan_tram', m3='m3_du_bao', m4='m4_goi_y', m5='m5_chia_tru', m6a='m6_mo_phong', m6b='m6_mo_phong')
WIDE = {'panel_5min': ['busy', 'charging', 'price'], 'forecast': ['p_full']}          # hai bảng rất dài, giữ dạng rộng trong code
CHU = {'reason', 'evidence', 'problem', 'action', 'verify_first', 'model'}             # câu chữ, không so từng ký tự

def nap(code, m):
    sys.path.append(str(Path(code).resolve().parent)); f = Path(code) / f'{FILE[m]}.py'; sp = importlib.util.spec_from_file_location(FILE[m], f); mod = importlib.util.module_from_spec(sp); sp.loader.exec_module(mod); return getattr(mod, {'m6a': 'run_m6a', 'm6b': 'run_m6b'}.get(m, 'run'))

def ky_that(cfg, thang):
    """Kỳ học, chọn ngưỡng và đánh giá khi chạy thật (đặc tả mục 5.2, 5.5). Mỗi vòng là (tháng lập kế hoạch, tháng đánh giá)."""
    v = list(zip(thang, thang[1:])); return cfg | dict(ky=dict(nhan=thang, du_bao=thang[2:], chon_nguong=thang[2], danh_gia=thang[3:], vong_tru=v, vong=v[-2:], goi_y=None, goi_y_tram='duoc_xet_thang_truoc', nhieu_khach=thang[4:], ban_kinh=thang))
def ky_mau(cfg):
    y = yaml.safe_load(open(ROOT / 'ky_mau.yaml', encoding='utf-8')); return cfg | y

def doc(folder, n, mau):
    if n == 'phieu': return read_checks(ROOT / 'phieu_kiem_tra.csv')
    if n in WIDE:
        if not mau: return Wide.load(Path(folder) / f'{n}.npz')
        x = read_table(folder, n); t = 'made_at' if n == 'forecast' else 'time'; x[t] = pd.to_datetime(x[t]); return Wide.of(x, WIDE[n], t)
    x = read_table(folder, n); return x.assign(time=pd.to_datetime(x.time)) if 'time' in x else x
def dai(n, x, vao, cfg, thang=None, tram=None):
    """Dạng rộng sang đúng bảng dài trong data contract, chỉ để kiểm tra."""
    if n == 'panel_5min': y = x.long(thang, tram); y['valid'] = y.busy.notna(); return y
    y = x.long(thang, tram).dropna(subset=['p_full']).rename(columns={'time': 'made_at'}); b = vao['panel_5min']['busy'].stack().rename('b'); b.index.names = ['made_at', 'station_id']; y = y.join(b, on=['made_at', 'station_id']); cap = vao['stations'].set_index('station_id').capacity
    return y.assign(arrive_at=y.made_at + pd.Timedelta(minutes=cfg['travel_min']), full_now=y.b >= y.station_id.map(cap) - 1e-9, model='m3', p_full=y.p_full.astype(float).round(4)).drop(columns='b').reset_index(drop=True)
def ghi(folder, n, x):
    Path(folder).mkdir(parents=True, exist_ok=True)
    if isinstance(x, Wide): x.save(Path(folder) / f'{n}.npz')
    else: x.to_csv(Path(folder) / f'{n}.csv{".gz" if len(x) > 50000 else ""}', index=False); f = Path(folder) / f'{n}.csv{"" if len(x) > 50000 else ".gz"}'; f.unlink(missing_ok=True)

def so(n, a, b):
    """So với đáp án mẫu. a: của bạn, b: đáp án. Trả về câu mô tả chỗ lệch, rỗng là khớp."""
    key = SCHEMA[n][0]; a, b = (x.assign(**{c: pd.to_datetime(x[c]) for c in x if c in ('time', 'made_at')}).set_index(key).sort_index() for x in (a, b))
    if len(a) != len(b) or not a.index.equals(b.index): z = a.index.symmetric_difference(b.index); return f'{n}: số dòng {len(a)}, đáp án {len(b)}. Dòng lệch đầu tiên {z[0] if len(z) else "?"}'
    for c in b:
        if c in CHU: continue
        u, v = a[c], b[c]
        if pd.api.types.is_bool_dtype(v) or pd.api.types.is_numeric_dtype(v): u, v = (pd.to_numeric(x, errors='coerce').astype(float).values for x in (u, v)); k = ~np.isclose(u, v, atol=.02, rtol=1e-3, equal_nan=True)
        else: u, v = (x.mask(x.astype(str) == '') for x in (u, v)); k = (u.astype(object).where(u.notna(), None).values != v.astype(object).where(v.notna(), None).values)
        if k.any(): i = np.flatnonzero(k)[0]; return f'{n}.{c}: {k.sum()}/{len(k)} dòng khác đáp án. Ví dụ {dict(zip(key, np.atleast_1d(b.index[i]) if len(key) == 1 else b.index[i]))}: của bạn {a[c].iloc[i]}, đáp án {b[c].iloc[i]}'
    return ''

def tung_phan(m, code):
    cfg = ky_mau(load_config(ROOT / 'config.yaml')); vao = {n: doc(ROOT / 'mau', n, True) for n in BAN_GIAO[m][0]}; t0 = time.time(); f = nap(code, m); ra = f(str(ROOT / 'mau_goc'), cfg) if m == 'm1' else f(vao, cfg); loi = []; can = BAN_GIAO[m][1]; print(f'chạy xong {m} sau {time.time() - t0:.0f} giây')
    if miss := [n for n in can if n not in ra]: sys.exit(f'LỖI  thiếu bảng {miss}')
    full = {n: read_table(ROOT / 'mau', n) for n in SCHEMA}; B = vao | ra
    for n in can:
        x = dai(n, ra[n], B, cfg) if n in WIDE else ra[n]
        if m == 'm1' and n.startswith('panel'): x = x[pd.to_datetime(x.time) <= pd.to_datetime(full[n].time).max()].reset_index(drop=True)
        ghi(ROOT / 'ra' / m, n, x)
        try: check(n, x); print('đạt định dạng ', n, len(x), 'dòng')
        except ValueError as e: loi.append(str(e)); continue
        if m == 'm3': continue                                     # dự báo không có đáp án: model khác nhau ra xác suất khác nhau
        if n == 'nhieu_khach': full[n] = x; continue                # lấy mẫu ngẫu nhiên các thời điểm nên không so
        (loi.append('khác đáp án  ' + s) if (s := so(n, x, full[n])) else print('khớp đáp án   ', n)); full[n] = x
    if m == 'm3' and not loi: loi += khong_nhin_truoc(f, vao, ra, cfg)
    elif not loi: loi += check_links(full, cfg)
    if not loi and m in ca_kho.CA: loi += ca_kho_dat(m, f, vao, cfg)
    print('\n'.join('LỖI  ' + x for x in loi) or f'ĐẠT  {m} sẵn sàng để nộp. Bảng đã ghi ở ra/{m}/'); return bool(loi)

def ca_kho_dat(m, f, vao, cfg):
    """Chạy thêm trên các tình huống lạ trong dung_chung/ca_kho.py."""
    ra = f(ca_kho.sua(m, vao, cfg), cfg); R = [s for n in BAN_GIAO[m][1] if (g := ROOT / 'ca_kho' / f'{m}_{n}.csv.gz').exists() and (s := so(n, ra[n], pd.read_csv(g, dtype={'gap_hours': str})))]
    return [f'ca khó ({ca_kho.CA[m]}):  {s}' for s in R] or print('khớp đáp án    ca khó:', ca_kho.CA[m]) or []

def diem_du_bao(p, b, cap, cfg):
    """Dự báo tốt hơn bao nhiêu so với luôn đoán bằng tỷ lệ kín trung bình. 1 là đúng hoàn toàn, 0 là không hơn đoán mò, âm là tệ hơn."""
    c = [i for i in p if i in b]; y = b[c].reindex(p.index + pd.Timedelta(minutes=cfg['travel_min'])).to_numpy(); q = p[c].to_numpy(); k = ~np.isnan(y) & ~np.isnan(q); y = (y >= cap[c].to_numpy() - 1e-9)[k].astype(float); return 1 - ((q[k] - y) ** 2).mean() / max(y.var(), 1e-9)

def khong_nhin_truoc(f, vao, ra, cfg):
    """Xóa dữ liệu sau một mốc rồi chạy lại: dự báo trước mốc đó phải giữ nguyên. Kiểm thêm đủ trạm, đủ mốc 5 phút, và 30 phút cuối tháng học không dùng đáp án của tháng dự báo."""
    R = []; p = ra['forecast']['p_full']; m = cfg['ky']['du_bao'][0]; mid = pd.Timestamp(m) + pd.Timedelta(days=14); st = vao['stations']; need = set(st.station_id[(st.type != 'mixed') & (st.capacity >= cfg['min_piles'])]); b = vao['panel_5min']
    if lack := need - set(p): R.append(f'forecast: thiếu trạm {sorted(lack)[:5]}. Phải dự báo cho mọi trạm một loại trụ, từ {cfg["min_piles"]} trụ')
    for x in cfg['ky']['du_bao']:
        y = b.cut('busy', x); have = sorted(need & set(p)); k = y[have].notna() & p.reindex(y.index)[have].isna()
        if k.to_numpy().any(): R.append(f'forecast: tháng {x} thiếu {int(k.to_numpy().sum())} mốc 5 phút có dữ liệu mà không có dự báo')
    s = diem_du_bao(p, b['busy'], st.set_index('station_id').capacity, cfg); print(f'điểm dự báo {s:.2f} (0 là đoán mò, 1 là đúng hết, cần từ 0,5 trên dữ liệu mẫu)')
    if s < .5: R.append(f'forecast: điểm dự báo {s:.2f}, quá thấp. Kiểm lại nhãn học, có bị lệch 30 phút hoặc đảo nghĩa kín và trống không')
    w = Wide(**{n: b[n][b[n].index <= mid].reindex(b[n].index) for n in b.k}); q = f(vao | dict(panel_5min=w), cfg | dict(ky=cfg['ky'] | dict(du_bao=[m])))['forecast'].cut('p_full', m); a = ra['forecast'].cut('p_full', m); a, q = (x[x.index <= mid] for x in (a, q))
    if not np.allclose(a, q.reindex(index=a.index, columns=a.columns), atol=1e-4, equal_nan=True): R.append('forecast: xóa dữ liệu tương lai làm đổi dự báo, tức là có biến nhìn trước')
    else: print('đạt  dự báo không nhìn trước tương lai')
    return R

def tat_ca(goc, code, tu, out):
    cfg0 = load_config(ROOT / 'config.yaml'); L = list(BAN_GIAO); ghi(out, 'scenarios', scenarios(cfg0)); cfg = None; phien = time.strftime('%Y-%m-%d %H:%M')
    for m in L[L.index(tu):]:
        t0 = time.time(); vao = {n: doc(out, n, False) for n in BAN_GIAO[m][0]}
        if m != 'm1' and cfg is None: cfg = ky_that(cfg0, sorted(set(doc(out, 'panel_hourly', False).time.dt.strftime('%Y-%m'))))
        ra = nap(code, m)(goc, cfg0) if m == 'm1' else nap(code, m)(vao, cfg)
        for n in BAN_GIAO[m][1]:
            if not isinstance(ra[n], Wide): check(n, ra[n])
            ghi(out, n, ra[n])
        print(f'xong {m} sau {time.time() - t0:.0f} giây', flush=True)
        if m == 'm4':
            z = ra['chon_nguong']; p = float(z.p_advise[z.in_use].iloc[0])
            if abs(p - cfg['p_advise']) > 1e-9: sys.exit(f"DỪNG  tháng chọn ngưỡng cho p_advise = {p}, config đang là {cfg['p_advise']}. Báo nhóm trưởng sửa config.yaml rồi chạy lại từ m4.")
    shutil.copy(ROOT / 'config.yaml', Path(out) / 'config.yaml'); (Path(out) / 'lan_chay.txt').write_text(f'{phien}, chạy từ {tu}, {len(read_table(out, "stations"))} trạm, p_advise = {cfg["p_advise"]}\n', encoding='utf-8'); return kiem_that(out, cfg)

def kiem_that(out, cfg):
    """Kiểm tra chéo trên từng tháng lập kế hoạch, chỉ lấy các trạm có liên quan cho nhẹ máy."""
    full = {n: doc(out, n, False) for n in SCHEMA}; loi = []
    for l, m in cfg['ky']['vong']:
        la = full['load_after']; la = la[la.time.dt.strftime('%Y-%m') == l]; s = full['suggestions']; s = s[s.time.dt.strftime('%Y-%m') == l]; src = set(full['shortlist'].station_id[full['shortlist'].month == l]); keep = set(la.station_id) | set(s.station_id) | set(s.receiver_id.dropna().astype(int)) | src; prev = (pd.Period(l) - 1).strftime('%Y-%m')
        t = dict(full); t |= dict(load_after=la, suggestions=s, panel_5min=dai('panel_5min', full['panel_5min'], full, cfg, [l, m], keep), forecast=dai('forecast', full['forecast'], full, cfg, [l], set(s.station_id) | src)); h = full['panel_hourly']; t['panel_hourly'] = h[h.time.dt.strftime('%Y-%m').isin([l, m]) & h.station_id.isin(keep)]
        t |= {n: full[n][full[n].month == l] for n in ('shortlist', 'allocation', 'stability', 'alt_radius', 'actions')} | dict(sim_result=full['sim_result'][full['sim_result'].plan_month == l]); L = full['labels_monthly']; t['labels_monthly'] = L[(L.month == l) & L.station_id.isin(keep)]; a = t['actions'] = t['actions'][t['actions'].station_id.isin(keep)]; t['alt_radius'] = t['alt_radius'][t['alt_radius'].station_id.isin(keep)]
        e = check_links(t, cfg); print(f'kiểm tra chéo tháng {l}:', 'đạt' if not e else ''); loi += [f'{l}  {x}' for x in e]
    print('\n'.join('LỖI  ' + x for x in loi) or f'ĐẠT  cả chuỗi khớp nhau. Kết quả ở {out}'); return bool(loi)

if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('phan', choices=list(BAN_GIAO) + ['tat-ca']); a.add_argument('--goc'); a.add_argument('--tu', default='m1', choices=list(BAN_GIAO)); a.add_argument('--code', default=str(ROOT / 'modules')); a.add_argument('--ra', default=str(ROOT / 'bang')); z = a.parse_args()
    if z.phan != 'tat-ca':
        try: sys.exit(tung_phan(z.phan, z.code))
        except NotImplementedError as e: sys.exit(f'{e}. Mở modules/{FILE[z.phan]}.py, đọc phần đầu file rồi viết tiếp.')
    if z.tu == 'm1' and not z.goc: sys.exit('Cần --goc <thư mục UrbanEVDataset>')
    sys.exit(tat_ca(z.goc, z.code, z.tu, z.ra))
