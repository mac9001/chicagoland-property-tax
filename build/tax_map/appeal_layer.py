# Per-lot appeal metrics aligned with lots.bin/pins.bin order (needs pins.bin from encode.py)
import duckdb, numpy as np
pins=np.fromfile('pins.bin','<f8').astype('int64')
c=duckdb.connect()
c.register('o',__import__('pandas').DataFrame({'pin10':[f'{p:010d}' for p in pins],'i':np.arange(len(pins))}))
H='/mnt/project-files/chicagoland/maps/appeal_finder/homes_2026.parquet'
d=c.sql(f"""with h as (select substr(pin,1,10) pin10, * from '{H}' where class not in ('239','241','290','297')),
 b as (select pin10, count(*) nh, arg_max(pin, p_bor*est_savings + p_bor) best from h group by 1)
 select o.i, b.nh, h.p_bor, h.p_ccao, h.av_over/nullif(coalesce(h.av_cert,h.av_mailed),0) ov, h.est_savings, h.pc_avsf, substr(h.pin,11,4)::int suf
 from o left join b using(pin10) left join h on h.pin=b.best order by o.i""").df()
n=len(d); has=d.nh.notna().values
u8=lambda v,s=100: np.where(has&np.isfinite(v),np.clip(np.round(v*s),0,100),255).astype('u1')
arrs=[u8(d.p_bor.values),u8(d.p_ccao.values),u8(d.ov.fillna(0).values),
      np.round(d.est_savings.fillna(0).clip(0,4e9)).astype('<u4'),
      np.where(has&d.pc_avsf.notna(),d.pc_avsf.fillna(0),255).astype('u1'),
      d.nh.fillna(0).clip(0,65535).astype('<u2').values, d.suf.fillna(0).astype('<u2').values]
with open('appeal.bin','wb') as f:
    for a in arrs: f.write(np.ascontiguousarray(a).tobytes())
print(n, has.sum(), d.nh.sum(), (d.p_bor>=.75).sum(), np.median(d.est_savings.dropna()))
