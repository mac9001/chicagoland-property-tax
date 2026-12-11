import duckdb
c=duckdb.connect(); c.sql("set threads=4")
W='/tmp/w_chi/'
T={'70':'Hyde Park','71':'Jefferson','72':'Lake','73':'Lake View','74':'North Chicago','75':'Rogers Park','76':'South Chicago','77':'West Chicago'}
c.sql("create temp table tn(code varchar, name varchar)"); c.executemany("insert into tn values (?,?)", list(T.items()))
c.sql("create temp table ca as select pin, chicago_community_area_num::int ca_num, chicago_community_area_name ca from read_csv('/tmp/city/extra/ca2026.csv', all_varchar=true)")
c.sql(f"""create temp table ex as select pin, string_agg(exemption_type||':'||eav_amount, ',' order by eav_amount desc) exe
  from '{W}fact.parcel_exemption.parquet' where tax_year=2025 and eav_amount>0 group by 1""")
c.sql(f"create temp table tb as select pin, eav eav25 from '{W}fact.parcel_tax_bill.parquet' where tax_year=2025")
c.sql("""create temp table h as select o.* , ex.exe, round(tb.eav25*o.rate/100) billg, tb.eav25*o.rate/100/nullif(o.bldg_sf,0) billg_sf,
  coalesce(ca.ca_num,0)::varchar grp, ca.ca muni_name, tn.name twp_name
  from '/tmp/appeal_chi/homes_2026.parquet' o left join ex using(pin) left join tb using(pin) left join ca using(pin) left join tn on tn.code=o.twp
  where o.class not in ('239','241','290','297')""")
c.sql("""create temp table h2 as select * replace(coalesce(city,'CHICAGO') as city), round(100*percent_rank() over (partition by is_condo order by billg))::utinyint pc_billg,
  round(100*percent_rank() over (partition by is_condo order by billg_sf))::utinyint pc_billg_sf from h""")
print(c.sql("select count(*), count(muni_name), count(distinct grp), count(exe) from h2").fetchall())
c.sql("copy h2 to '/tmp/appeal_chi/homes_site.parquet'")
