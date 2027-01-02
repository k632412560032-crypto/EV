"""Chép các file dùng chung và dữ liệu mẫu vào khung/, rồi nén khung/ thành một file zip để gửi nhóm. Sửa luật, tham số hay định dạng bảng thì sửa ở bản gốc rồi chạy lại file này.
Chạy: python tao_mau.py && python tools/dong_goi_khung.py && python tools/tao_ca_kho.py && python tools/dong_goi_khung.py <file zip>"""
import shutil, sys, zipfile
from pathlib import Path
R = Path(__file__).resolve().parents[1]; K = R / 'khung'
CHEP = [('config.yaml', 'config.yaml'), ('data/phieu_kiem_tra.csv', 'phieu_kiem_tra.csv'), ('data/moc_loi.csv', 'moc_loi.csv')] + [(f'evchargeflow/{f}.py', f'dung_chung/{f}.py') for f in ('common', 'contract', 'suggest')]
def main(out=None):
    for a, b in CHEP: shutil.copy(R / a, K / b)
    for m in ('mau', 'mau_goc'): shutil.rmtree(K / m, ignore_errors=True); shutil.copytree(R / m, K / m)
    if out:
        with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z: [z.write(f, Path('ev_khung') / f.relative_to(K)) for f in sorted(K.rglob('*')) if f.is_file() and not {'__pycache__', 'ra', 'bang'} & set(f.parts)]
if __name__ == '__main__': main(sys.argv[1] if len(sys.argv) > 1 else None)
