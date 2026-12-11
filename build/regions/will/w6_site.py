import duckdb,os,subprocess
c=duckdb.connect('/tmp/appeal_will/work.duckdb'); c.sql("set threads=4")
c.sql("""copy (select g.pin pin10, g.ev*r.rate/100 tax,
  case when g.pclass='E' then 0 when g.pclass='R' and (f.pin is not null or substr(g.pin,13,4)<>'0000') then 2 when g.pclass='R' then 1 when g.pclass='C' then 5 else 10 end cls,
  coalesce(m.mname,'Unincorporated') mname, p.lon, p.lat, p.area_sf sqft
 from gis g join parcel1 p using(pin) left join fp f using(pin) left join rdf r using(tc) left join muni_pin m using(pin)
 where g.act='TRUE') to '/tmp/appeal_will/lot.parquet'""") if False else None
