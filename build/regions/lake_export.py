import duckdb
c=duckdb.connect('/tmp/appeal_lake/work.duckdb'); c.sql("set threads=4")
c.sql("""create or replace table out as
with b as (select pin, yr, pre_av, post_av, win from bor),
f26 as (select * from f where yr=2026),
x as (select h.pin, h.addr, h.city, h.style class, h.nbhd, h.lon, h.lat, h.bldg_sf, h.land_sf, h.yrblt, h.beds,
   coalesce(h.fbath,0)+coalesce(h.hbath,0)*0.5 baths, h.style type_resd, h.is_condo, h.twp, h.twp_name, h.rate, h.bill bill25, h.exe_amt,
   coalesce(h.av_blue,h.av_y) av_mailed, f.v av_now, f.emv, f.r ratio, f.avsf, f.nb_ratio, f.nb_avsf, 2026-h.yrblt age, s.p_bor
 from home h join f26 f using(pin) left join score_bor s using(pin)),
y as (select *, least(emv*nb_ratio/3, coalesce(nb_avsf*bldg_sf, emv*nb_ratio/3)) fair_av from x),
z as (select *, greatest(av_now-fair_av,0) av_over, greatest(av_now-fair_av,0)*rate/100 est_savings, av_now*3 mv_assessor, bill25/nullif(bldg_sf,0) bill_sf,
   av_now*rate/100 billg, av_now*rate/100/nullif(bldg_sf,0) billg_sf from y),
hist as (select pin, string_agg(yr||':B:'||pre_av||':'||post_av||':'||win, ';' order by yr) hist from b group by 1),
ls as (select pin, arg_max(price,d) last_sale, max(d) last_sale_date from sale group by 1)
select z.* replace (case when exe_amt>0 then 'total:'||round(exe_amt) end as exe_amt), z.exe_amt exe, z.av_now av_cert, hist.hist, ls.last_sale, ls.last_sale_date,
  coalesce(nullif(regexp_replace(twp_name,'TOWNSHIP OF ',''),''),'?') twp_name2, city muni_name
from z left join hist using(pin) left join ls using(pin)""")
c.sql("alter table out drop column twp_name"); c.sql("alter table out rename twp_name2 to twp_name")
c.sql("alter table out drop column exe"); c.sql("alter table out rename exe_amt to exe")
P=['mv_assessor','avsf','bldg_sf','land_sf','beds','baths','age','bill25','bill_sf','ratio','emv','billg','billg_sf']
c.sql("create or replace table out2 as select *, twp grp, "+",".join(f"round(100*percent_rank() over (partition by is_condo order by {m}))::utinyint pc_{m}" for m in P)+" from out")
print(c.sql("select count(*), count(addr), median(p_bor), median(est_savings), median(ratio), count(hist), count(exe), count(distinct grp) from out2").fetchall())
c.sql("copy out2 to '/tmp/appeal_lake/homes_site.parquet'")
print(c.sql("select pin, addr, city, av_now, round(emv), round(ratio,3), round(p_bor,2), round(est_savings), hist from out2 where hist is not null using sample 4").df().to_string())
