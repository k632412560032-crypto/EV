from doi_chieu.chung import *
from evchargeflow.forecast import fit_predict
from dung_chung.common import Wide
def run(vao, cfg):
    d = dung(vao, cfg); L = nhan(vao); U = [k for k in range(len(d.cap)) if d.typ[k] != 'mixed' and d.cap[k] >= cfg['min_piles']]; M = sorted(L); R = []
    for m in cfg['ky']['du_bao']:
        T = L[max(x for x in M if x < m)]; p, _ = fit_predict(d, m, ev.pos(d, T, diagnose.eligible(T, cfg)), U, cfg); s = month(m, 1); R.append(pd.DataFrame(p, data.TIME[s], d.ids[U]))
    return dict(forecast=Wide(p_full=pd.concat(R)))
