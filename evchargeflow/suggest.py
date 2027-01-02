"""M4. Quyết định hiện gì cho khách và chọn trạm thay thế. App và Simulation dùng chung hai hàm này."""
import numpy as np

def decide_action(full_now, p_full, cfg):
    """Luật dự phòng: trạm đang kín mà không có dự báo (p trống) thì dùng R1, tức là khuyên đổi, và app ghi rõ là chưa có dự báo."""
    if full_now: return 'khuyen_doi' if np.isnan(p_full) or p_full >= cfg['p_advise'] else 'co_the_co_cho'
    return 'hien_nguy_co' if p_full >= cfg['p_warn'] else 'binh_thuong'

def recommend_station(src, busy_now, price_now, held, cap, nb, cfg, unloaded=()):
    """Chọn trạm B cho một khách (BR-06, BR-07). held: số suất đang đề xuất tạm thời ở mỗi trạm (BR-08). unloaded: khoảng cách tới các trạm gần không có file dữ liệu.
    Trả về (vị trí trạm B hoặc -1, trạng thái, km)."""
    j, km = nb; b = busy_now[j]
    ok = b + held[j] + 1 <= cfg['receiver_cap'] * cap[j] + 1e-9        # ô thiếu cho False: không có dữ liệu thì không nhận
    if not ok.any(): return -1, 'unknown' if np.isnan(b).any() or len(unloaded) else 'unavailable', np.nan
    cheap = ok & (price_now[j] <= price_now[src] + 1e-9)                # không đắt hơn trước, rồi gần hơn (nb đã xếp theo km)
    k = int(np.argmax(cheap if cheap.any() else ok)); return int(j[k]), 'available', float(km[k])

class Quota:
    """Hạn mức đề xuất tạm thời: mỗi gợi ý trừ một suất, trả lại khi khách từ chối hoặc hết hạn. Không khóa trụ thật."""
    def __init__(self, n, expire): self.held = np.zeros(n); self.q = []; self.expire = expire
    def tick(self, t):
        while self.q and self.q[0][0] <= t: self.held[self.q.pop(0)[1]] -= 1
    def take(self, t, j): self.held[j] += 1; self.q.append((t + self.expire, j))
    def refuse(self, j):
        k = next(k for k, x in enumerate(self.q) if x[1] == j); self.q.pop(k); self.held[j] -= 1
