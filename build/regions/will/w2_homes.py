import duckdb,json,glob,pandas as pd
c=duckdb.connect('/tmp/appeal_will/work.duckdb'); c.sql("load spatial; set threads=4")
T={'07':'Wheatland','12':'DuPage','06':'Plainfield','11':'Lockport','16':'Homer','05':'Troy','30':'Joliet','15':'New Lenox','19':'Frankfort','04':'Channahon','10':'Jackson','14':'Manhattan','18':'Green Garden','21':'Monee','23':'Crete','03':'Wilmington','09':'Florence','13':'Wilton','17':'Peotone','20':'Will','22':'Washington','02':'Reed','01':'Custer','08':'Wesley'}
c.register('tdf',pd.DataFrame({'twp':list(T),'twp_name':list(T.values())}))
R=json.load(open('/home/user/raw/will/rates/rates2025.json'))
c.register('rdf',pd.DataFrame({'tc':list(R),'rate':[v['rate'] for v in R.values()]}))
# treasurer partial (exact gross/exemptions)
rows=[]
for f in glob.glob('/home/user/raw/will/tr/*.jsonl'):
    for l in open(f):
        d=json.loads(l)
        if not d.get('tot'): continue
        g=lambda k:[float(x.replace(',','')) for x in d[k][:5]]
        rows.append(dict(pin=d['pin'],tr_tot=g('tot')[-1],tr_exe=g('exe')[-1],tr_net=g('net')[-1],tr_land=g('land')[-1],tr_tax=g('tax')[-1],tr_tot21=g('tot')[0]))
c.register('trdf',pd.DataFrame(rows)); c.sql("create or replace table tr as select * from trdf")
c.sql("""create or replace table muni_pin as
 select p.pin, any_value(m.NAME) mname from (select pin, st_centroid(any_value(geom)) g from parcel group by 1) p
 join muni m on st_contains(m.geom, p.g) group by 1""")
c.sql("""create or replace table home as
select g.pin, g.addr, g.city, g.zip, g.tc, substr(g.pin,1,2) twp, t.twp_name, p.lon, p.lat, p.area_sf land_sf,
  f.fp_sf, f.fp_max, f.n_bldg, (substr(g.pin,13,4)<>'0000') is_unit,
  g.ev net25, r.rate, tr.tr_tot, tr.tr_exe, tr.tr_land,
  coalesce(tr.tr_tot, g.ev + case when g.ev>=8000 then 8000 else 0 end) av25,
  tr.tr_tot is not null av_exact,
  coalesce(tr.tr_exe, case when g.ev>=8000 then 8000 else 0 end) exe_est,
  coalesce(m.mname,'Unincorporated') muni
from gis g join parcel1 p using(pin) left join fp f using(pin) left join tdf t on t.twp=substr(g.pin,1,2)
 left join rdf r using(tc) left join tr using(pin) left join muni_pin m using(pin)
where g.act='TRUE' and g.pclass='R' and g.ev>=1000 and (f.pin is not null or substr(g.pin,13,4)<>'0000')""")
print(c.sql("select count(*), count(rate), count(lon), sum(av_exact::int), median(av25), count(distinct muni), count(distinct twp) from home").fetchall())
print(c.sql("select muni,count(*) from home group by 1 order by 2 desc limit 8").fetchall())
# sales
S=[]
for f in sorted(glob.glob('/home/user/raw/will/sales/*.json')):
    for r in json.load(open(f)):
        S.append(dict(pin=r[0].replace('-',''),subdiv=r[1],cls=r[2],d=r[3],deed=r[4],doc=r[5],price=r[6]))
c.register('sdf',pd.DataFrame(S))
c.sql("""create or replace table sale_raw as select pin, subdiv, cls, strptime(d,'%m/%d/%Y')::date d, deed, doc, try_cast(replace(price,',','') as double) price from sdf""")
c.sql("""create or replace table sale as
 with s as (select *, count(*) over (partition by doc) npin from sale_raw)
 select distinct s.pin, s.d, s.price, s.deed, s.subdiv, s.cls from s join home h using(pin)
 where npin=1 and deed in ('WARRANTY DEED','TRUSTEE DEED') and s.cls='0040 Residential' and price between 40000 and 5000000""")
print(c.sql("select count(*), min(d), max(d), median(price) from sale").fetchall())
print(c.sql("select deed,count(*) from sale_raw group by 1 order by 2 desc limit 12").fetchall())
print(c.sql("select cls,count(*) from sale_raw group by 1 order by 2 desc limit 8").fetchall())
# subdivision per pin (latest non-empty)
c.sql("create or replace table subdiv as select pin, arg_max(subdiv,d) subdiv from sale_raw where subdiv<>'' group by 1")
