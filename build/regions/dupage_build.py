import duckdb
c=duckdb.connect('/tmp/dupage/work.duckdb'); c.sql("set threads=4; install spatial; load spatial")
c.sql("""create or replace table pv as
select *, regexp_extract(filename,'(20\\d\\d)',1)::int yr from read_json('/tmp/dupage/20??.jsonl', format='newline_delimited', filename=true,
 columns={PIN:'VARCHAR',PROPCLASS:'VARCHAR',TAXCODE:'VARCHAR',FCVLAND:'DOUBLE',FCVIMP:'DOUBLE',FCVTOTAL:'DOUBLE',BILLVALUE:'DOUBLE',TAXRATE:'DOUBLE',TAXAMOUNT:'DOUBLE',MUNICIPALITY:'VARCHAR',EXEMPTCODE:'VARCHAR',ACREAGE:'DOUBLE',PROPSTNUM:'VARCHAR',PROPSTDIR:'VARCHAR',PROPSTNAME:'VARCHAR',PROPAPT:'VARCHAR',PROPCITY:'VARCHAR',PROPZIP:'VARCHAR',PARCELSTAT:'VARCHAR',MULTIPIN_PRIMARYPIN:'VARCHAR'})""")
print(c.sql("select yr, count(*), count(distinct PIN), median(FCVTOTAL), sum(TAXAMOUNT)/1e9 bil from pv group by 1 order by 1"))
print(c.sql("select PROPCLASS, count(*) from pv where yr=2025 group by 1 order by 2 desc"))
print(c.sql("select EXEMPTCODE, count(*) from pv where yr=2025 group by 1 order by 2 desc limit 12"))
print(c.sql("select MUNICIPALITY, count(*) from pv where yr=2025 group by 1 order by 2 desc limit 50"))
print(c.sql("select left(PIN,2) twp2, count(*) from pv where yr=2025 group by 1 order by 1"))
