"""Map layer for a region: lots.bin, pins.bin, appeal.bin (+ meta.json) from a lot table and a homes table.
lot parquet cols: pin10, tax, cls (major class digit as str or code 0-10), lon, lat, sqft, mname
homes parquet: pin (pin10 prefix), p_bor, p_ccao, av_over, av_cert, av_mailed, est_savings, pc_avsf"""
import duckdb, numpy as np, json, sys, gzip, base64, os
LOT, HOMES, OUT, YEAR = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
PL = int(sys.argv[5]) if len(sys.argv)>5 else 10   # length of lot key prefix in home PIN
c=duckdb.connect()
df=c.sql(f"select * from '{LOT}' where lon is not null order by lat, lon").df()
names=sorted(df.mname.fillna('Unincorporated').unique()); idx={n:i for i,n in enumerate(names)}
x0,x1,y0,y1=df.lon.min(),df.lon.max(),df.lat.min(),df.lat.max()
qx=np.round((df.lon-x0)/(x1-x0)*65535).astype('<u2'); qy=np.round((df.lat-y0)/(y1-y0)*65535).astype('<u2')
tax=np.round(df.tax.fillna(0).clip(0)).astype('<u4'); sq=np.round(df.sqft.fillna(0)).clip(0,2**32-1).astype('<u4')
cl=df.cls.astype('u1'); mu=df.mname.fillna('Unincorporated').map(idx).astype('u1' if len(names)<256 else '<u2')
assert len(names)<256
n=len(df); os.makedirs(OUT,exist_ok=True)
def put(name,b): open(os.path.join(OUT,name),'w').write(base64.b64encode(gzip.compress(b,9)).decode())
put('lots.txt', b''.join(a.values.tobytes() if hasattr(a,'values') else a.tobytes() for a in (qx,qy,tax,sq,mu,cl)))
put('pins.txt', np.array(df.pin10.astype('int64').values,dtype='<f8').tobytes())
c.register('o',__import__('pandas').DataFrame({'pin10':df.pin10.values,'i':np.arange(n)}))
have={r[0] for r in c.sql(f"describe select * from '{HOMES}'").fetchall()}
extra=','.join(f'NULL::DOUBLE {k}' for k in ['p_bor','p_ccao','av_over','av_cert','av_mailed','est_savings','pc_avsf'] if k not in have)
c.sql(f"create temp view hv as select *{','+extra if extra else ''} from '{HOMES}'")
d=c.sql(f"""with h as (select substr(pin,1,{PL}) pin10, * from hv),
 b as (select pin10, count(*) nh, arg_max(pin, coalesce(p_bor,0)*coalesce(est_savings,0) + coalesce(p_bor,0) + coalesce(pc_avsf,0)/1000.0) best from h group by 1)
 select o.i, b.nh, h.p_bor, h.p_ccao, h.av_over/nullif(coalesce(h.av_cert,h.av_mailed),0) ov, h.est_savings, h.pc_avsf,
   try_cast(substr(h.pin,{PL}+1) as int) suf
 from o left join b using(pin10) left join h on h.pin=b.best order by o.i""").df()
has=d.nh.notna().values
u8=lambda v,s=100: np.where(has&np.isfinite(v),np.clip(np.round(v*s),0,100),255).astype('u1')
arrs=[u8(d.p_bor.astype(float).values),u8(d.p_ccao.astype(float).values),u8(d.ov.astype(float).fillna(0).values),
      np.round(d.est_savings.astype(float).fillna(0).clip(0,4e9)).astype('<u4'),
      np.where(has&d.pc_avsf.notna(),d.pc_avsf.fillna(0),255).astype('u1'),
      d.nh.fillna(0).clip(0,65535).astype('<u2').values, d.suf.fillna(0).astype('<u2').values]
put('appeal.txt', b''.join(np.ascontiguousarray(a).tobytes() for a in arrs))
meta=dict(n=n,bbox=[x0,x1,y0,y1],names=names,year=YEAR,total=float(df.tax.sum()),
          med_bill=float(np.median(df.tax[df.tax>0])), med_sq=float(np.median((df.tax/df.sqft)[(df.tax>0)&(df.sqft>0)])))
json.dump(meta,open(os.path.join(OUT,'meta.json'),'w'))
print(n,len(names),has.sum(),meta['total']/1e9)
os.system(f"du -sh {OUT}/*")
