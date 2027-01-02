"""Bộ khung giao cho nhóm phải khớp bản gốc, và các bảng bàn giao phải đủ thông tin: chạy từng module chỉ với đúng bảng đầu vào của nó thì ra lại đúng đáp án mẫu."""
import filecmp, os, subprocess, sys
from pathlib import Path
import pytest
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(R)); from tools.dong_goi_khung import CHEP
def test_khung_khong_lech_ban_goc():
    for a, b in CHEP: assert filecmp.cmp(R / a, R / 'khung' / b, shallow=False), f'{b} khác bản gốc, chạy tools/dong_goi_khung.py'
    for m in ('mau', 'mau_goc'): assert all(filecmp.cmp(f, R / 'khung' / f.relative_to(R), shallow=False) for f in (R / m).rglob('*') if f.is_file())
@pytest.mark.parametrize('m', ['m1', 'm2', 'm3', 'm4', 'm5', 'm6a', 'm6b'])
def test_bang_ban_giao_du_thong_tin(m):
    r = subprocess.run([sys.executable, 'chay.py', m, '--code', str(R / 'doi_chieu')], cwd=R / 'khung', env=os.environ | dict(PYTHONPATH=str(R), PYTHONIOENCODING='utf-8'), capture_output=True, text=True, encoding='utf-8'); assert r.returncode == 0, (r.stdout + r.stderr)[-1500:]
