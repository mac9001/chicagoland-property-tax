import duckdb
c=duckdb.connect('/home/user/work/dup.duckdb'); c.sql("set threads=4")
H0='/mnt/project-files/chicagoland/maps/appeal_finder/regions/models/dup/homes_site.parquet'
c.sql(f"""create or replace table out as
with h0 as (select * from '{H0}' qualify row_number() over (partition by pin order by av_now desc nulls last)=1),
f25 as (select * from f where yr=2025),
x as (select h0.* exclude (fair_av, av_over, est_savings, nb_avsf, nb_n, nb_g5, g1, yrblt, age),
   e.emv, f25.r ratio, f25.nb_ratio, f25.nb_avsf, s.p_bor, f25.r/nullif(f25.nb_ratio,0) r_rel
 from h0 left join f25 using(pin) left join emv e on e.pin=h0.pin and e.yr=2025 left join score s on s.pin=h0.pin),
y as (select *, case when emv is null or r_rel>1.5 then null else emv*nb_ratio/3 end fair_av from x),
z as (select *, greatest(av_now-fair_av,0) av_over, greatest(av_now-fair_av,0)*rate/100 est_savings from y),
hist as (select pin, string_agg(yr||':P:'||bor||':'||ptab||':'||win, ';' order by yr) hist from ptab group by 1),
ls as (select pin, arg_max(price,d) last_sale, max(d) last_sale_date from sale_h group by 1)
select z.*, null::bigint yrblt, null::double age, hist.hist, ls.last_sale, ls.last_sale_date from z left join hist using(pin) left join ls using(pin)""")
P=['mv_assessor','avsf','bldg_sf','land_sf','bill25','bill_sf','ratio','emv','billg','billg_sf']
c.sql("create or replace table out2 as select * exclude ("+",".join('pc_'+m for m in P if m not in ('ratio','emv'))+"), "+",".join(f"round(100*percent_rank() over (partition by is_condo order by {m}))::utinyint pc_{m}" for m in P)+" from out")
print(c.sql("select count(*), count(emv), median(p_bor), median(ratio), median(est_savings) filter (where est_savings>0), sum((p_bor>=.65 and est_savings>=250)::int), count(hist), count(last_sale) from out2").fetchall())
c.sql("copy out2 to '/home/user/work/homes_site.parquet'")
