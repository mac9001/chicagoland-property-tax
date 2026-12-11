import duckdb, numpy as np, json
P='/mnt/project-files/chicagoland/parcels/'
c=duckdb.connect(); c.sql('load spatial')
Y=2025
c.sql(f"""
create table lot as
with b as (
  select substr(t.pin,1,10) pin10, sum(t.tax_bill_total) tax, count(*) n_pins,
         mode(substr(t.class,1,1)) cls, any_value(p.muni_jur_id) muni
  from '{P}fact.parcel_tax_bill.parquet' t
  left join '{P}spine.parcel.parquet' p on p.pin=t.pin and p.tax_year=t.tax_year
  where t.tax_year={Y} group by 1),
g as (
  select pin10, lon, lat,
    ST_Area(ST_Transform(ST_GeomFromWKB(geom_wkb),'EPSG:4326','EPSG:3435',always_xy:=true)) sqft
  from '{P}spine.parcel_geometry.parquet' where {Y} between start_year and end_year
  qualify row_number() over (partition by pin10 order by start_year desc)=1)
select b.*, g.lon, g.lat, g.sqft from b join g using(pin10)
""")
print(c.sql("select count(*), sum(tax)/1e9, median(sqft), median(tax/nullif(sqft,0)), quantile_cont(tax/nullif(sqft,0),[.05,.5,.95,.99]) from lot").fetchall())
print(c.sql(f"select count(*), sum(tax)/1e9 from (select substr(pin,1,10) p, sum(tax_bill_total) tax from '{P}fact.parcel_tax_bill.parquet' where tax_year={Y} group by 1) where p not in (select pin10 from lot)").fetchall())
c.sql("copy lot to 'lot.parquet'")
