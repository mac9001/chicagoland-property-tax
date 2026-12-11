import duckdb
c=duckdb.connect('/tmp/appeal_will/work.duckdb'); c.sql("set threads=4")
c.sql("""create or replace table f as
with x as (select h.*, e.emv2025 emv, h.av25*3/e.emv2025 r, h.av25/nullif(h.fp_sf,0) avsf from home h join emv e using(pin)),
nbs as (select tc, is_unit, count(*) n, median(r) nb_ratio, median(avsf) nb_avsf from x group by all),
tws as (select twp, is_unit, median(r) t_ratio, median(avsf) t_avsf from x group by all)
select x.*, case when nbs.n>=20 then nbs.nb_ratio else tws.t_ratio end nb_ratio, case when nbs.n>=20 then nbs.nb_avsf else tws.t_avsf end nb_avsf
from x join nbs using(tc,is_unit) join tws using(twp,is_unit)""")
c.sql("""create or replace table out as
with b as (select pin, yr, pre_av, post_av, win from bor),
y as (select f.pin, f.addr, f.city, case when is_unit then 'Unit' else 'House' end class, f.tc nbhd, f.lon, f.lat, round(f.fp_sf) bldg_sf, round(f.land_sf) land_sf,
   NULL::double yrblt, NULL::double beds, NULL::double baths, case when is_unit then 'Condo/townhome unit' else 'House' end type_resd, f.is_unit is_condo,
   f.twp, f.twp_name, f.rate, f.net25*f.rate/100 bill25, f.av25 av_mailed, f.av25 av_now, f.av25 av_cert, f.emv, f.r ratio, f.avsf, f.nb_ratio, f.nb_avsf, NULL::double age,
   s.p_bor, f.emv*f.nb_ratio/3 fair_av, f.av_exact, f.exe_est, f.tr_exe, f.muni, f.tr_tot
 from f left join score_bor s using(pin)),
z as (select *, greatest(av_now-fair_av,0) av_over, greatest(av_now-fair_av,0)*rate/100 est_savings, av_now*3 mv_assessor, bill25/nullif(bldg_sf,0) bill_sf,
   av_now*rate/100 billg, av_now*rate/100/nullif(bldg_sf,0) billg_sf from y),
hist as (select pin, string_agg(yr||':B:'||pre_av||':'||post_av||':'||win, ';' order by yr) hist from b group by 1),
ls as (select pin, arg_max(price,d) last_sale, max(d) last_sale_date from sale group by 1)
select z.* exclude(muni, exe_est, tr_exe, av_exact, tr_tot),
  case when av_exact then (case when tr_exe>0 then 'total:'||round(tr_exe) end) else (case when exe_est>0 then 'est_home:'||round(exe_est) end) end exe,
  av_exact, hist.hist, ls.last_sale, ls.last_sale_date, twp_name twp_name2, muni muni_name
from z left join hist using(pin) left join ls using(pin)""")
c.sql("alter table out drop column twp_name"); c.sql("alter table out rename twp_name2 to twp_name")
P=['mv_assessor','avsf','bldg_sf','land_sf','beds','baths','age','bill25','bill_sf','ratio','emv','billg','billg_sf']
c.sql("create or replace table out2 as select *, twp grp, "+",".join(f"round(100*percent_rank() over (partition by is_condo order by {m}))::utinyint pc_{m}" for m in P)+" from out")
print(c.sql("select count(*), count(addr), median(p_bor), median(est_savings), median(ratio), count(hist), count(exe), count(distinct grp), sum((p_bor>=.65 and est_savings>=250)::int) from out2").fetchall())
c.sql("copy out2 to '/tmp/appeal_will/homes_site.parquet'")
print(c.sql("select pin, addr, city, muni_name, av_now, round(emv), round(ratio,3), round(p_bor,2), round(est_savings), exe, hist from out2 where hist is not null using sample 4").df().to_string())
