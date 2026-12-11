import duckdb, json
c=duckdb.connect('/tmp/appeal_dup/work.duckdb'); c.sql("install spatial; load spatial; set threads=4; set memory_limit='10GB'")
R='/mnt/project-files/chicagoland/raw/dupage/'
c.sql(f"""create or replace table poly as select PIN pin, ST_GeomFromGeoJSON(json_object('type','Polygon','coordinates',rings)) g from '{R}parcel_geom_2025.parquet' where rings is not null""")
c.sql("create or replace table poly2 as select pin, g, ST_Area(ST_Transform(g,'EPSG:4326','EPSG:3435',always_xy:=true)) sqft, ST_X(ST_Centroid(g)) lon, ST_Y(ST_Centroid(g)) lat from poly where ST_IsValid(g)")
c.sql(f"create or replace table bl as select YEAR_BUILT yb, Shape__Area a, ST_Point(x,y) p from '{R}building_footprints.parquet' where x is not null")
c.sql("""create or replace table pb as select poly2.pin, sum(bl.a) fp_sf, max(bl.yb) yb, count(*) nb from poly2 join bl on ST_Contains(poly2.g, bl.p) group by 1""")
print(c.sql("select count(*), median(fp_sf) from pb").fetchall(), c.sql("select count(*), median(sqft) from poly2").fetchall())
c.sql(f"create or replace table pv as select *, {0} yr from '{R}parcels_2025.parquet' limit 0")
c.sql(f"create or replace table pv as " + " union all ".join(f"select *, {y} yr from '{R}parcels_{y}.parquet'" for y in range(2020,2026)))
T={'01':'Wayne','02':'Bloomingdale','03':'Addison','04':'Winfield','05':'Milton','06':'York','07':'Naperville','08':'Lisle','09':'Downers Grove','10':'Downers Grove'}
c.sql("create or replace table tn(code varchar, name varchar)"); c.executemany("insert into tn values (?,?)", list(T.items()))
c.sql("""create or replace table h as
with p as (select * from pv where yr=2025 and PROPCLASS='R' and FCVIMP>0),
mp as (select MULTIPIN_PRIMARYPIN k, count(*) n from p group by 1),
prev as (select PIN, FCVTOTAL av24 from pv where yr=2024), p20 as (select PIN, FCVTOTAL av20 from pv where yr=2020)
select p.PIN pin, trim(concat_ws(' ',nullif(trim(p.PROPSTNUM),''),nullif(trim(p.PROPSTDIR),''),trim(p.PROPSTNAME),nullif('UNIT '||trim(p.PROPAPT),'UNIT '))) addr,
  upper(trim(p.PROPCITY)) city, p.PROPCLASS class, p.TAXCODE nbhd, p.MUNICIPALITY muni_name, tn.name twp_name, left(p.PIN,2) grp,
  coalesce(mp.n,1)>1 or (p.MULTIPIN_PRIMARYPIN is not null and p.MULTIPIN_PRIMARYPIN<>p.PIN) is_condo,
  coalesce(g.lon, g2.lon) lon, coalesce(g.lat, g2.lat) lat, case when coalesce(mp.n,1)>1 then null else coalesce(g.sqft, p.ACREAGE*43560) end land_sf,
  case when coalesce(mp.n,1)>1 then null else b.fp_sf end bldg_sf, case when coalesce(mp.n,1)>1 then null else nullif(b.yb,0) end yrblt,
  p.FCVTOTAL av_now, p.FCVTOTAL av_cert, prev.av24 av_mailed_prev, p20.av20, p.TAXRATE rate, p.TAXAMOUNT bill25, p.FCVTOTAL-p.BILLVALUE exe_amt, p.EXEMPTCODE exc
from p left join mp on mp.k=p.MULTIPIN_PRIMARYPIN left join poly2 g on g.pin=p.PIN left join poly2 g2 on g2.pin=p.MULTIPIN_PRIMARYPIN
left join pb b on b.pin=p.PIN left join prev on prev.PIN=p.PIN left join p20 on p20.PIN=p.PIN left join tn on tn.code=left(p.PIN,2)""")
print(c.sql("select count(*), count(lon), count(bldg_sf), avg(is_condo::int), median(av_now) from h").fetchall())
c.sql("""create or replace table o as
with a as (select *, av_now/nullif(bldg_sf,0) avsf, av_now/nullif(av20,0) g5, av_now/nullif(av_mailed_prev,0) g1 from h),
g as (select *, median(avsf) over n nb_avsf, median(g5) over n nb_g5, count(*) over n nb_n from a window n as (partition by nbhd, is_condo)),
f as (select *, case when bldg_sf>0 and nb_n>=20 then nb_avsf*bldg_sf end fair_av from g)
select *, greatest(av_now-fair_av,0) av_over, greatest(av_now-fair_av,0)*rate/100 est_savings, av_now*3 mv_assessor, bill25/nullif(bldg_sf,0) bill_sf,
  av_now*rate/100 billg, av_now*rate/100/nullif(bldg_sf,0) billg_sf, 2026-yrblt age, av_now av_mailed,
  case when exe_amt>0 then 'total:'||round(exe_amt) end exe,
  '2020:'||coalesce(av20,0)||';2024:'||coalesce(av_mailed_prev,0)||';2025:'||av_now avhist
from f""")
P=['mv_assessor','avsf','bldg_sf','land_sf','age','bill25','bill_sf','billg','billg_sf']
c.sql("create or replace table o2 as select *, "+",".join(f"round(100*percent_rank() over (partition by is_condo order by {m}))::utinyint pc_{m}" for m in P)+" from o")
c.sql("copy o2 to '/tmp/appeal_dup/homes_site.parquet'")
print(c.sql("select count(*), median(av_over/av_now) filter (where fair_av is not null), avg((av_over/av_now>0.1)::int) filter (where fair_av is not null), median(est_savings) filter (where av_over>0), count(fair_av) from o2").fetchall())
# lots for the map: all parcels with polygon
c.sql("""copy (select p.PIN pin10, coalesce(p.TAXAMOUNT,0) tax,
  case p.PROPCLASS when 'R' then (case when p.FCVIMP>0 then 2 else 1 end) when 'C' then 5 when 'I' then 6 when 'E' then 0 when 'F' then 10 else 10 end cls,
  coalesce(nullif(p.MUNICIPALITY,'Uninc'),'Unincorporated') mname, g.lon, g.lat, g.sqft
 from pv p join poly2 g on g.pin=p.PIN where p.yr=2025) to '/tmp/appeal_dup/lot.parquet'""")
print(c.sql("select count(*), sum(tax)/1e9 from '/tmp/appeal_dup/lot.parquet'").fetchall())
