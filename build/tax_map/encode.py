import duckdb, numpy as np, json
c=duckdb.connect('/tmp/c.duckdb',read_only=True)
df=c.sql("""select l.*, coalesce(j.short_name,'Unincorporated') mname
 from 'lot.parquet' l left join spine.jurisdiction j on j.jur_id=l.muni
 where lon is not null order by lat, lon""").df()
names=sorted(df.mname.unique()); idx={n:i for i,n in enumerate(names)}
x0,x1,y0,y1=df.lon.min(),df.lon.max(),df.lat.min(),df.lat.max()
qx=np.round((df.lon-x0)/(x1-x0)*65535).astype('<u2'); qy=np.round((df.lat-y0)/(y1-y0)*65535).astype('<u2')
tax=np.round(df.tax.fillna(0).clip(0)).astype('<u4'); sq=np.round(df.sqft.fillna(0)).clip(0,2**32-1).astype('<u4')
cm={'0':0,'1':1,'2':2,'3':3,'4':4,'5':5,'6':6,'7':7,'8':8,'9':9}
cl=df.cls.map(lambda v: cm.get(v,10)).astype('u1'); mu=df.mname.map(idx).astype('u1')
n=len(df)
with open('lots.bin','wb') as f:
  for a in (qx,qy,tax,sq,mu,cl): f.write(a.values.tobytes() if hasattr(a,'values') else a.tobytes())
np.array(df.pin10.astype('int64').values,dtype='<f8').tofile('pins.bin')
meta=dict(n=n,bbox=[x0,x1,y0,y1],names=names,year=2025)
json.dump(meta,open('meta.json','w'))
print(n, len(names), open('lots.bin','rb').seek(0,2))
print(df.cls.value_counts().to_dict())
