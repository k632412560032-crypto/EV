"""Tạo đáp án ca khó cho bộ khung bằng bản đối chiếu. Chạy lại khi đổi luật hoặc dữ liệu mẫu: python tools/tao_ca_kho.py"""
import sys; from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R.parent / 'khung'), str(R)]
import chay; from dung_chung import ca_kho
def main():
    O = R.parent / 'khung/ca_kho'; O.mkdir(exist_ok=True); cfg = chay.ky_mau(chay.load_config(R.parent / 'khung/config.yaml'))
    for m in ca_kho.CA:
        ra = chay.nap(R / 'doi_chieu', m)(ca_kho.sua(m, {n: chay.doc(R.parent / 'khung/mau', n, True) for n in chay.BAN_GIAO[m][0]}, cfg), cfg)
        for n in chay.BAN_GIAO[m][1]:
            if n != 'nhieu_khach': ra[n].to_csv(O / f'{m}_{n}.csv.gz', index=False, compression=dict(method='gzip', mtime=0))
if __name__ == '__main__': main()
