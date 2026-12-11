# Build per PIN-year residential base table (class 2xx), 2015-2026
import duckdb
c=duckdb.connect('/tmp/appeal_chi/work.duckdb'); c.sql("set threads=4; set memory_limit='12GB'")
W='/tmp/w_chi/'
c.sql(f"""
create or replace table home as
with res as (
  select pin, year,
    sum(char_bldg_sf) bldg_sf, max(char_land_sf) land_sf, min(char_yrblt) yrblt,
    sum(char_beds) beds, sum(char_fbath) fbath, sum(char_hbath) hbath, sum(char_rooms) rooms,
    any_value(char_type_resd order by card) type_resd, any_value(char_ext_wall order by card) ext_wall,
    any_value(char_bsmt order by card) bsmt, any_value(char_bsmt_fin order by card) bsmt_fin,
    any_value(char_air order by card) air, any_value(char_gar1_size order by card) garage,
    any_value(char_attic_type order by card) attic, any_value(char_cnst_qlty order by card) qlty,
    any_value(char_apts order by card) apts, max(char_frpl) frpl, count(*) ncards
  from '{W}fact.parcel_res_characteristics.parquet' group by 1,2),
con as (
  select pin, year, nullif(char_unit_sf,0) bldg_sf, char_land_sf land_sf, char_yrblt yrblt, char_bedrooms beds,
    char_full_baths fbath, char_half_baths hbath, char_building_pins bldg_pins, is_parking_space
  from '{W}fact.parcel_condo_characteristics.parquet'),
av as (
  pivot (select pin, tax_year, stage, total_av, land_av from '{W}fact.parcel_assessment.parquet' where stage<>'clerk')
  on stage using first(total_av) as av, first(land_av) as land
  group by pin, tax_year)
select p.pin, p.tax_year yr, p.class, p.township_code twp, p.nbhd_code nbhd, p.lon, p.lat, p.muni_jur_id, p.zip,
  coalesce(r.bldg_sf, k.bldg_sf) bldg_sf, coalesce(r.land_sf, k.land_sf) land_sf, coalesce(r.yrblt,k.yrblt) yrblt,
  coalesce(r.beds,k.beds) beds, coalesce(r.fbath,k.fbath) fbath, coalesce(r.hbath,k.hbath) hbath, r.rooms,
  r.type_resd, r.ext_wall, r.bsmt, r.bsmt_fin, r.air, r.garage, r.attic, r.qlty, r.apts, r.frpl, r.ncards,
  k.bldg_pins, coalesce(k.is_parking_space,false) is_parking,
  av.mailed_av av_mailed, av.assessor_certified_av av_cert, av.bor_certified_av av_bor,
  av.mailed_land land_mailed
from '{W}spine.parcel.parquet' p
left join res r on r.pin=p.pin and r.year=p.tax_year
left join con k on k.pin=p.pin and k.year=p.tax_year
left join av on av.pin=p.pin and av.tax_year=p.tax_year
where p.class like '2%'
""")
print(c.sql("select yr, count(*), avg((bldg_sf is null)::int), avg((av_mailed is null)::int), avg((lat is null)::int) from home group by 1 order by 1"))
