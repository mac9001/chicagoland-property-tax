# Features per PIN-year for the appeal model and the lookup page
import duckdb
c=duckdb.connect('/tmp/appeal_chi/work.duckdb'); c.sql("set threads=4; set memory_limit='10GB'")
W='/tmp/w_chi/'
c.sql(f"""
create or replace table bor as
select pin, tax_year yr, max(assessor_totalvalue) bor_pre_av, min(bor_totalvalue) bor_post_av,
  max((result='Decrease')::int) bor_win, max((attny is not null and attny<>0 or attorney_lastname is not null)::int) bor_atty
from '{W}fact.parcel_bor_appeal.parquet' where class like '2%' and appealtypedescription='Overvaluation' group by 1,2;
create or replace table ccao as
select pin, year yr, max(mailed_tot) ccao_pre_av, min(certified_tot) ccao_post_av,
  max((change='change' and certified_tot<mailed_tot)::int) ccao_win
from '{W}fact.parcel_appeal.parquet' where class like '2%' and status like 'closed%' and change is not null group by 1,2;
create or replace table lastsale as
select h.pin, h.yr, arg_max(s.sale_price, s.sale_date) ls_price, max(s.sale_date) ls_date
from home h join sale s on s.pin=h.pin and year(s.sale_date) between h.yr-2 and h.yr
group by 1,2;
create or replace table feat as
with b as (
  select h.*, e.emv,
    lag(av_bor) over w prev_av_bor, lag(av_mailed) over w prev_av_mailed
  from home h join emv e using(pin,yr)
  window w as (partition by pin order by yr)),
hist as (
  select h.pin, h.yr,
    count(b.yr) n_bor_prior, coalesce(sum(b.bor_win),0) n_bor_win_prior, max(b.yr) last_bor_yr,
    arg_max(b.bor_win,b.yr) last_bor_win
  from home h left join bor b on b.pin=h.pin and b.yr<h.yr group by 1,2),
hist2 as (
  select h.pin, h.yr, count(a.yr) n_ccao_prior, coalesce(sum(a.ccao_win),0) n_ccao_win_prior
  from home h left join ccao a on a.pin=h.pin and a.yr<h.yr group by 1,2)
select b.*, hist.n_bor_prior, hist.n_bor_win_prior, hist.yr-hist.last_bor_yr yrs_since_bor, hist.last_bor_win,
  hist2.n_ccao_prior, hist2.n_ccao_win_prior, ls.ls_price, ls.ls_date
from b join hist using(pin,yr) join hist2 using(pin,yr) left join lastsale ls using(pin,yr);
""")
print(c.sql("select count(*), avg((emv is null)::int) from feat"))
