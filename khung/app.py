"""App ba trang (đặc tả mục 7). Chạy: streamlit run app.py   Dữ liệu thật: đổi ô thư mục thành bang.
App chỉ đọc bảng và lọc, không tự tính nghiệp vụ. Số trụ K, tháng, kịch bản luôn đọc từ bảng, không ghi cứng."""
from pathlib import Path
import pandas as pd, streamlit as st
from dung_chung.contract import read_table
R = Path(__file__).resolve().parent
@st.cache_data
def bang(folder, n): return read_table(R / folder, n)

st.set_page_config('EV ChargeFlow', layout='wide'); thu_muc = st.sidebar.selectbox('Dữ liệu', ['mau', 'du_lieu_that', 'bang'], format_func={'mau': 'Dữ liệu mẫu (giả)', 'du_lieu_that': 'Chạy thử 560 trạm thật (tạm)', 'bang': 'Kết quả chính thức'}.get); trang = st.sidebar.radio('Trang', ['Tổng quan', 'Chọn cách xử lý', 'Kịch bản'])
st.title(trang)
if trang == 'Tổng quan': st.dataframe(bang(thu_muc, 'labels_monthly'))             # FR-01, 02, 03: nhãn, Top N, biểu đồ từ panel_hourly
elif trang == 'Chọn cách xử lý': st.dataframe(bang(thu_muc, 'actions'))            # FR-04, 05, 06, 13: actions, suggestions, alt_radius
else: st.caption('Mô phỏng'); st.dataframe(bang(thu_muc, 'sim_result'))            # FR-07, 12: sim_result, scenarios, k_curve
