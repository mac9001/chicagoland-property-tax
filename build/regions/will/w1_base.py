import duckdb,json,glob
c=duckdb.connect('/tmp/appeal_will/work.duckdb'); c.sql("load spatial; set threads=4")
X='/home/user/raw/will/x'
prj=open(f'{X}/WillCounty_Tax_Map_Parcels_LY_11202026.prj').read(); print(prj[:120])
# parcels: centroid + area
c.sql(f"""create or replace table parcel as
 select PIN pin, st_area(geom) area_sf, st_transform(st_centroid(geom),'EPSG:3435','EPSG:4326',always_xy:=true) pt, geom
 from st_read('{X}/WillCounty_Tax_Map_Parcels_LY_11202026.shp') where PIN is not null""")
c.sql("create or replace table parcel1 as select pin, sum(area_sf) area_sf, st_x(any_value(pt)) lon, st_y(any_value(pt)) lat from parcel group by 1")
print(c.sql("select count(*), min(lon),max(lon),min(lat),max(lat) from parcel1").fetchall())
c.sql(f"""create or replace table fp as select PIN pin, sum(Shape_STAr) fp_sf, count(*) n_bldg, max(Shape_STAr) fp_max, any_value(Municipali) fp_muni, any_value(TOWNSHIP) fp_twp
 from st_read('{X}/WillCounty_BuildingFootprints_042026.shp') where PIN is not null group by 1""")
A=json.load(open('/home/user/raw/will/gis_attrs.json'))
import pandas as pd
df=pd.DataFrame(A).drop_duplicates('PIN')
c.register('gdf',df)
c.sql("""create or replace table gis as select PIN pin, trim(concat_ws(' ',HOUSENUMBE,ADDR_FRACT,PREFIXDIRE,STREETNAME,SUFFIXTYPE,SUFFIXDIRE)) || coalesce(' '||nullif(trim(ADDR_OTHER),''),'') addr,
  CITY city, ZIP_CODE zip, Tax_Code tc, Property_Class pclass, try_cast(Acres as double) acres, Equalized_Value ev, ACT_INACT act, Tax_Exempt_Code tex from gdf""")
# municipalities + townships spatial join on centroid
c.sql(f"create or replace table muni as select * from st_read('{X}/Municipalities.shp')")
c.sql(f"create or replace table twpg as select * from st_read('{X}/Ref_Townships.shp')")
print(c.sql("describe muni").fetchall()[:12]); print(c.sql("describe twpg").fetchall()[:12])
