# Assemble the 2026 per-home table with fairness metrics, odds, percentiles, history; write Parquet + CSV
import duckdb, json
c=duckdb.connect('/tmp/appeal_chi/work.duckdb'); c.sql("set threads=4; set memory_limit='10GB'")
W='/tmp/w_chi/'
rep=json.load(open('/tmp/appeal_chi/model_report.json'))
c.sql("create or replace temp table crate as select split_part(k,'_',1) twp, 1 is_condo, v::double rate from (select unnest(map_keys(m)) k, unnest(map_values(m)) v from (select ?::MAP(VARCHAR,DOUBLE) m)) where k like '%\\_1' escape '\\'",params=[rep['bor']['twp_rate_2026']])
c.sql(f"""
create or replace table out as
with f as (
  select h.*, e.emv, coalesce(h.av_cert,h.av_mailed) av_now, (h.class='299') is_condo,
    coalesce(h.fbath,0)+coalesce(h.hbath,0)*0.5 baths, 2026-h.yrblt age
  from home h join emv e using(pin,yr) where h.yr=2026 and not h.is_parking),
r as (
  select *, av_now*10/emv ratio, av_now/nullif(bldg_sf,0) avsf from f),
g as (
  select *, median(ratio) over n nb_ratio, median(avsf) over n nb_avsf, count(*) over n nb_n,
   median(emv) over n nb_emv
  from r window n as (partition by nbhd, is_condo)),
bill as (select pin, tax_bill_total bill25, eq_factor eq, tax_code_rate rate, exe_total from '{W}fact.parcel_tax_bill.parquet' where tax_year=2025),
adr as (select pin, prop_address_full addr, prop_address_city_name city, prop_address_zipcode_1 zip5 from '{W}fact.parcel_address.parquet' where year=2026),
hist as (
  select pin, string_agg(s, ';' order by s) hist from (
    select pin, yr||':B:'||coalesce(bor_pre_av,0)||':'||coalesce(bor_post_av,0)||':'||bor_win s from bor
    union all select pin, yr||':A:'||coalesce(ccao_pre_av,0)||':'||coalesce(ccao_post_av,0)||':'||coalesce(ccao_win,0) from ccao) group by 1),
ls as (select pin, arg_max(sale_price,sale_date) last_sale, max(sale_date)::date last_sale_date from sale group by 1)
select g.pin, a.addr, a.city, a.zip5, g.class, g.twp, g.nbhd, g.lon, g.lat, g.muni_jur_id,
  g.bldg_sf, g.land_sf, g.yrblt, g.age, g.beds, g.baths, g.type_resd, g.is_condo,
  g.av_mailed, g.av_cert, g.av_now, g.emv, g.ratio, g.nb_ratio, g.avsf, g.nb_avsf, g.nb_n,
  g.av_now/g.nb_ratio*(g.ratio>0)::int*0 + g.emv*g.nb_ratio/10 fair_av_ratio,
  case when g.avsf is not null then g.nb_avsf*g.bldg_sf end fair_av_sf,
  b.bill25, b.eq, b.rate, b.exe_total,
  coalesce(case when g.is_condo then cr.rate end, sb.p_bor) p_bor, sc.p_ccao,
  hist.hist, ls.last_sale, ls.last_sale_date
from g left join bill b using(pin) left join adr a using(pin)
left join score_bor sb using(pin) left join score_ccao sc using(pin)
left join crate cr on cr.twp=g.twp and g.is_condo
left join hist using(pin) left join ls using(pin);
""")
c.sql("""
create or replace table out2 as
with x as (select *, least(fair_av_ratio, coalesce(fair_av_sf, fair_av_ratio)) fair_av from out),
y as (select *, greatest(av_now-fair_av,0) av_over, greatest(av_now-fair_av,0)*eq*rate/100 est_savings,
  av_now*10 mv_assessor, bill25/nullif(bldg_sf,0) bill_sf from x)
select *,
""" + ",\n".join(
  f"round(100*percent_rank() over (partition by nbhd, is_condo order by {m}))::utinyint pn_{m}, round(100*percent_rank() over (partition by is_condo order by {m}))::utinyint pc_{m}"
  for m in ['mv_assessor','avsf','bldg_sf','land_sf','beds','baths','age','bill25','bill_sf','ratio','emv']) +
" from y")
c.sql("copy out2 to '/tmp/appeal_chi/homes_2026.parquet' (compression zstd)")
print(c.sql("select count(*), count(addr), median(p_bor), median(p_ccao), sum((p_bor>=.75)::int) hi_bor, median(est_savings), sum((ratio/nb_ratio>1.15 and avsf/nb_avsf>1.1)::int) flagged from out2"))
print(c.sql("select pin, addr, city, class, bldg_sf, av_now, round(emv), round(ratio,3), round(nb_ratio,3), round(fair_av), round(est_savings), round(p_bor,2), round(p_ccao,2), hist from out2 where p_bor>0.8 and est_savings>500 using sample 5"))
