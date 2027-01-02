from doi_chieu.chung import *
def run(vao, cfg):
    d = dung(vao, cfg); M = cfg['ky']['nhan']; c = carry(vao['phieu'], M); return dict(labels_monthly=pd.concat([diagnose.label_month(d, m, cfg, c[m])[tb.LABEL_COLS] for m in M], ignore_index=True).round(4))
