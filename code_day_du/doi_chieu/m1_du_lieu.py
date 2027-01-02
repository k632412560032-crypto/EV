import tempfile
from doi_chieu.chung import *
from dung_chung.common import Wide
def run(goc, cfg):
    with tempfile.TemporaryDirectory() as t: d = data.load(goc, cfg, t)
    f = lambda a: pd.DataFrame(a, data.TIME, d.ids); return dict(stations=tb.stations(d, cfg), neighbors=tb.neighbors(d), panel_5min=Wide(busy=f(d.busy), charging=f(d.charging), price=f(np.where(np.isnan(d.busy), np.nan, d.price))), panel_hourly=tb.panel_hourly(d, slice(None)))
